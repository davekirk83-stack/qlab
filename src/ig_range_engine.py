"""
RANGE ENGINE for the IG demo runner — Range v3 (doc 91) on IG index spread bets, DEMO ONLY (CAP-021 as amended 20 Oct 2026).
Registered as paper book 8 "Range v3-IDX" (doc 116): Wall Street and Germany 40 all hours, US Tech 100 in NY hours (13-20 UTC),
15-minute bars, the paperbook6 ladder (4 rungs below the lower Keltner band / above the upper), every lot exits at the mid EMA,
break exit beyond band + 1.5 ATR, 48-bar cap, 6-hour cooldown, two-sided.

How the ladder is placed on IG (per instrument, per side, at each 15-minute bar close):
  - a rung the bar has not reached: a LIMIT working order at the rung price (BUY below market / SELL above), size per rung;
  - a rung the close is already beyond: a MARKET order now (the paper book's "touched -> filled at rung + 0.05 ATR");
  - every lot carries limit_level = mid EMA (the target) and stop_level = the break level (band +/- 1.5 ATR), both re-set each bar,
    so the two price-based exits also work while no job is running (the demo jobs cover 13:10-21:00 UTC only);
  - regime switch and 48-bar cap close the side's lots at MARKET during a job; working orders are cancelled at job end.
Governors are shared with Ignition through the runner's state (8 trades/day, -200 £/day). State: runs/ig_demo/range_state.json.
"""
from zoneinfo import ZoneInfo
import os, json, time, datetime as dt, traceback
import numpy as np, pandas as pd
import paperbook6 as P6
from event_blackout import in_blackout

def _nyh(ts):
    t = pd.Timestamp(ts); t = t.tz_localize("UTC") if t.tzinfo is None else t
    return t.tz_convert("America/New_York").hour

def _in_hours(ts, hours):
    """hours: None (all), (h0, h1) in New York hours, or (tz, h0, h1) with fractional local hours (doc 175: the FTSE trades London hours)."""
    if not hours: return True
    if len(hours) == 2: return hours[0] <= _nyh(ts) < hours[1]
    t = pd.Timestamp(ts); t = t.tz_localize("UTC") if t.tzinfo is None else t; t = t.tz_convert(hours[0])
    return hours[1] <= t.hour + t.minute / 60 < hours[2]

ROOT = os.environ.get("QLAB_ROOT", "/home/claude/qlab")
from ig_mode import OUT
STATE = f"{OUT}/range_state.json"; TRADES = f"{OUT}/range_trades.csv"
RANGE_SIZE = float(os.environ.get("IG_RANGE_SIZE", "1.0"))     # full-ladder £/pt; each rung = max(min size, frac x this)
INSTR = {  # name: candidate epics, search text, 5-min cache, UTC hours for NEW episodes (None = all hours)
    "NQ":     dict(epics=["IX.D.NASDAQ.CASH.IP"], search="US Tech 100", cache=f"{ROOT}/data_nq_cache/nq_5m.csv", hours=(9, 16)),   # New York local hours (= 13-20 UTC in summer)
    "WALLST": dict(epics=["IX.D.DOW.DAILY.IP", "IX.D.DOW.CASH.IP"], search="Wall Street", cache=f"{ROOT}/data_ig_cache/USA30IDXUSD_5m.csv", hours=None),
    "DAX":    dict(epics=["IX.D.DAX.DAILY.IP", "IX.D.DAX.CASH.IP"], search="Germany 40", cache=f"{ROOT}/data_ig_cache/DEUIDXEUR_5m.csv", hours=None),
    # doc 175 (DK 1 Nov "Excellent"): the ladder in each market's own cash session — US 500 in New York hours, FTSE 100 in London hours
    "US500":  dict(epics=["IX.D.SPTRD.DAILY.IP", "IX.D.SPTRD.CASH.IP"], search="US 500", cache=f"{ROOT}/data_ig_cache/USA500IDXUSD_5m.csv", hours=("America/New_York", 9.5, 16)),
    "FTSE":   dict(epics=["IX.D.FTSE.DAILY.IP", "IX.D.FTSE.CASH.IP"], search="FTSE 100", cache=f"{ROOT}/data_ig_cache/GBRIDXGBP_5m.csv", hours=("Europe/London", 8, 16.5)),
    # doc 175 part 3 / doc 186 (DK 4 Nov 17:56 "Yes why not"): FX ladders on the DEMO. IG spread-bet FX is quoted in pips (GBP/USD 13473.5,
    # USD/JPY 15400.5), so the caches are Dukascopy x10000 / x100. FX margin 3.33%. unit = £ notional per £1/pt (GBP/USD: £10,000; USD/JPY ~ price).
    "GBPUSD": dict(epics=["CS.D.GBPUSD.TODAY.IP"], search="GBP/USD", cache=f"{ROOT}/data_ig_cache/GBPUSD_IG_5m.csv", hours=("Europe/London", 7, 17), margin=0.0333, unit=lambda p: 10000.0),
    # 16 Nov (doc 235/238): spot gold for the Williams breakout only (k 0.3, London hours) — bars, NO ladder rungs (ladder=False)
    "GOLD":   dict(epics=["CS.D.USCGC.TODAY.IP"], search="Spot Gold", cache=f"{ROOT}/data_ig_cache/XAUUSD_5m.csv", hours=("Europe/London", 8, 16.5), ladder=False),
    "USDJPY": dict(epics=["CS.D.USDJPY.TODAY.IP"], search="USD/JPY", cache=f"{ROOT}/data_ig_cache/USDJPY_IG_5m.csv", hours=("Europe/London", 0, 17), margin=0.0333, unit=lambda p: p),
}
MAXT, LOSSCAP = 8, 200.0
# doc 189 (DK 5 Nov "1 and 3 yes"): the shared daily loss figure mixed Ignition POINTS with ladder POUNDS. With IG_GOV_SPLIT=1 the
# ladders keep their own £ figure ("dpl_rng", cap £200/day) and Ignition's "dpl" stays in points (cap 200 pts, as on paper). Demo first.
SPLIT = os.environ.get("IG_GOV_SPLIT", "0") == "1"
DPL = "dpl_rng" if SPLIT else "dpl"
def NTR(name): return f"ntr_{name}" if SPLIT else "ntr"
# doc 190 S1 / doc 191 (DK 8 Nov "run the demos"): SHOCK PAUSE — no new rungs AGAINST an abnormal 15-min bar (range >= 3x the mean of the
# previous 96 bars) for 2 hours (the shock bar + 8). Improved US Tech 100 and FTSE 100 in both halves; on US 500 it cut the worst episode but
# also the total, so it is not listed there by default. Demo only unless set in the live workflow.
NO_ORDERS = os.environ.get("IG_RANGE_ORDERS", "1") == "0"   # doc 194 (DK 9 Nov): ladder off — bars kept for the spike engine, no new rungs
SHOCK = {x.strip() for x in os.environ.get("IG_SHOCK_PAUSE", "").split(",") if x.strip()}
def shock_block(d, i):
    """-> (block_longs, block_shorts) at bar i of the 15-min frame d"""
    rng = (d.high - d.low).values; ref = pd.Series(rng).rolling(96).mean().shift(1).values; O, C = d.open.values, d.close.values
    bl = bs = False
    for j in range(max(0, i - 8), i + 1):
        if np.isfinite(ref[j]) and ref[j] > 0 and rng[j] >= 3 * ref[j]:
            if C[j] < O[j]: bl = True
            elif C[j] > O[j]: bs = True
    return bl, bs   # doc 189 fix 2 (DK 5 Nov "8 per book?"): each ladder market its own 8/day, Ignition keeps "ntr"
# Small-account plan (doc 137): run only the instruments named here. US Tech 100 returns ~4-7x more per margin-hour than the
# Wall Street / Germany 40 ladders, which lock margin for 2-3 h per episode and add overnight funding.
_ONLY = [x.strip() for x in os.environ.get("IG_RANGE_INSTR", "").split(",") if x.strip()]
# doc 252: markets loaded for their bars only (other engines read them, e.g. the EMA contraction engine on Wall Street / Germany 40) — no ladder.
DATA_ONLY = [x.strip() for x in os.environ.get("IG_RANGE_DATA_ONLY", "").split(",") if x.strip()]
if _ONLY: INSTR = {k: v for k, v in INSTR.items() if k in _ONLY or k in DATA_ONLY}


def utcnow(): return dt.datetime.now(dt.timezone.utc)
def log(*a): print(utcnow().strftime("%H:%M:%S"), "[range]", *a, flush=True)


def retry(fn, what, tries=4, wait=15):
    """IG throttles bursts of non-trading requests (ApiExceededException); back off and retry."""
    for k in range(tries):
        try: return fn()
        except Exception as ex:
            name = type(ex).__name__
            if "Exceeded" not in name or k == tries - 1: raise
            log(what, "throttled — waiting", wait, "s"); time.sleep(wait)


def to15(b5):
    b = pd.DataFrame({"open": b5.open.resample("15min").first(), "high": b5.high.resample("15min").max(),
                      "low": b5.low.resample("15min").min(), "close": b5.close.resample("15min").last()}).dropna()
    return b


class RangeEngine:
    def __init__(self, ig, ccy, dry, gov, rest_history, primary=None, book=None, notional_fn=None):
        """ig: IGService on the spread-bet demo; gov: the runner's daily state dict (ntr, dpl); rest_history(epic, res, n) -> 5-min DataFrame;
        primary: (epic, DataFrame) of 5-min bars the runner already holds, so that epic needs no second history call."""
        self.ig, self.ccy, self.dry, self.gov, self.rest, self.primary = ig, ccy, dry, gov, rest_history, primary or (None, None)
        self.disabled = set()   # instruments with no IG history this session: no new episodes (doc 189)
        self.beq = book   # ig_book.BookEquity (renamed 4 Nov: 'self.book' shadowed the book() method -> every close crashed) (doc 171): ladder sized from the £500 book's current equity
        self.notional_fn = notional_fn   # open £ exposure on the epic, for the 5x cap (DK 1 Nov)
        self.st = json.load(open(STATE)) if os.path.exists(STATE) else {}
        self.mkt, self.bars5, self.bars15 = {}, {}, {}
        for name, m in INSTR.items():
            epic, info = self.resolve(m)
            if not epic: log(name, "no epic found — instrument skipped"); continue
            self.mkt[name] = info
            self.st.setdefault(name, {"since": None, "pos": {"L": None, "S": None}, "cool": {}, "orders": {}})
            self.seed(name, epic, m)
        self.epic2name = {v["epic"]: k for k, v in self.mkt.items()}
        log("instruments:", {k: f"{v['epic']} min {v['min']} {self.ccy}/pt" for k, v in self.mkt.items()})

    # ------------------------------------------------------------------ setup
    def resolve(self, m):
        def search():
            out = []
            try:
                res = retry(lambda: self.ig.search_markets(m["search"]), "search"); ms = res.get("markets", []) if isinstance(res, dict) else []
                log("search", m["search"], "->", [(x.get("epic"), x.get("instrumentName")) for x in ms][:8])
                for r in ms:
                    e = r.get("epic", "")
                    if (e.startswith("IX.") and (e.endswith(".DAILY.IP") or e.endswith(".CASH.IP"))) or (e.startswith("CS.D.") and e.endswith(".TODAY.IP")): out.append(e)
            except Exception as ex: log("search", m["search"], f"{type(ex).__name__}: {ex!r}"[:200])
            return out
        cands = list(m["epics"]); searched = False
        while cands:
            e = cands.pop(0); time.sleep(1.5)
            try:
                mk = retry(lambda: self.ig.fetch_market_by_epic(e), f"market {e}"); ins, rules = mk["instrument"], mk["dealingRules"]
                if ins.get("type") not in (None, "INDICES", "CURRENCIES"): continue
                cc = [c["code"] for c in ins.get("currencies", [])]
                if cc and self.ccy not in cc: continue
                return e, dict(epic=e, name=ins["name"], expiry=ins["expiry"], min=float(rules["minDealSize"]["value"]),
                               minstop=float(rules.get("minNormalStopOrLimitDistance", {}).get("value", 0) or 0), status=mk["snapshot"]["marketStatus"])
            except Exception as ex: log("epic", e, "->", f"{type(ex).__name__}: {ex!r}"[:200])
            if not cands and not searched: searched = True; cands = [x for x in search() if x not in m["epics"]]
        return None, None

    def seed(self, name, epic, m):
        """15-min history: the 5-min cache (Dukascopy, offset to IG's level at the join) plus the last 300 IG 5-min bars by REST."""
        try: c = pd.read_csv(m["cache"], index_col=0, parse_dates=True); c.index = pd.to_datetime(c.index, utc=True); c = c[["open", "high", "low", "close"]]
        except Exception as ex: log(name, "cache", ex); c = pd.DataFrame()
        try:
            if epic == self.primary[0] and self.primary[1] is not None and len(self.primary[1]): r = self.primary[1][["open", "high", "low", "close"]].copy(); log(f"{name}: using the runner's own {len(r)} IG bars")
            else: time.sleep(2); r = retry(lambda: self.rest(epic, "5Min", 300, name=name), f"{name} history")[["open", "high", "low", "close"]]
        except Exception as ex: log(name, "rest history", f"{type(ex).__name__}: {ex!r}"[:200]); r = pd.DataFrame()
        f = f"{OUT}/bars_{name}_{utcnow():%Y-%m-%d}.csv"
        if not len(r) and os.path.exists(f):   # doc 189: IG's history allowance ran out on 5 Nov 14:03 — fall back to today's own logged IG bars
            t = pd.read_csv(f, header=None, names="ts,open,high,low,close,vol,delta,spread".split(",")); t.index = pd.to_datetime(t.ts, utc=True)
            r = t[["open", "high", "low", "close"]]; log(f"{name}: no REST history — using {len(r)} of today's own IG bars to align the cache")
        if not len(r):
            # without IG's own prices the cache cannot be aligned to IG's level (offsets ran +38 to +100 pips on 5 Nov), and a ladder on the
            # wrong level fills at market off-band (USD/JPY 5 Nov 14:15). Sit this instrument out for the session.
            self.disabled.add(name); log(f"{name}: no IG history to align to — DISABLED for this session (no orders)")
        if len(c) and len(r):
            j = c.index.searchsorted(r.index[0]); k = min(max(j - 1, 0), len(c) - 1)
            off = float(r.close.iloc[0] - c.close.iloc[k]); c = c + off; c = c[c.index < r.index[0]]
            log(f"{name}: cache {len(c)} bars offset {off:+.1f} to IG level, REST {len(r)} bars to {r.index[-1]}")
        b5 = pd.concat([c, r]).sort_index(); b5 = b5[~b5.index.duplicated(keep="last")]
        # today's own 5-min bars logged by an earlier job
        if os.path.exists(f):
            t = pd.read_csv(f, header=None, names="ts,open,high,low,close,vol,delta,spread".split(",")); t.index = pd.to_datetime(t.ts, utc=True)
            b5 = pd.concat([b5, t[["open", "high", "low", "close"]]]); b5 = b5[~b5.index.duplicated(keep="last")].sort_index()
        # 3 Dec: fill holes in the cache (Dukascopy gaps, e.g. NQ 17/19 Nov 14:30-15:00 NY -> noise momentum 'too few history points')
        # from our own logged IG 5-min bars of the last 30 days. Only missing stamps are filled; existing rows are kept.
        try:
            import glob as _g
            pats = [f"{OUT}/bars_{name}_20*.csv"] + ([f"{OUT}/bars_20*.csv"] if epic == self.primary[0] else [])
            fs = sorted(x for p in pats for x in _g.glob(p))[-30:]
            if fs and len(b5):
                o = pd.concat([pd.read_csv(x, header=None, usecols=range(5), names=["ts", "open", "high", "low", "close"]) for x in fs])
                o = o[o.ts.astype(str).str.startswith("20")]; o.index = pd.to_datetime(o.ts, utc=True, format="ISO8601")
                o = o[["open", "high", "low", "close"]].apply(pd.to_numeric, errors="coerce").dropna()
                o = o[(o.index >= b5.index[-1] - pd.Timedelta(days=30)) & ~o.index.isin(b5.index)]
                if len(o): b5 = pd.concat([b5, o]).sort_index(); log(f"{name}: filled {len(o)} missing 5-min bars from own logged IG bars")
        except Exception as ex: log(name, "own-bar fill", str(ex)[:150])
        from ig_hist import clean_and_check
        b5, probs = clean_and_check(name, b5, 5, 15, log=lambda *a: log(*a))
        if probs: self.disabled.add(name); log(f"{name}: inputs failed the check - DISABLED for this session (no orders)")
        self.bars5[name] = b5.tail(6000); self.bars15[name] = to15(self.bars5[name]).tail(1500)
        # containment median from the full cache (the registered switch threshold, doc 91)
        try:
            full = to15(c if len(c) else b5); ema, lo, hi, a, _ = P6.indicators(full)
            C = full.close.values; inside = ((C <= hi) & (C >= lo)).astype(float); cont = pd.Series(inside).rolling(50).mean().dropna()
            P6._MED[name] = {"median": float(cont.median())}; log(f"{name}: containment median {cont.median():.3f} over {len(full)} 15-min bars")
        except Exception as ex: log(name, "median", ex)

    # ------------------------------------------------------------------ bars
    def on_bar5(self, epic, c):
        name = self.epic2name.get(epic)
        if not name: return
        row = pd.DataFrame([dict(open=c["open"], high=c["high"], low=c["low"], close=c["close"])], index=[pd.Timestamp(c["ts"])])
        self.bars5[name] = pd.concat([self.bars5[name], row]); self.bars5[name] = self.bars5[name][~self.bars5[name].index.duplicated(keep="last")].tail(6000)
        with open(f"{OUT}/bars_{name}_{c['ts']:%Y-%m-%d}.csv", "a") as f:
            f.write(f"{c['ts'].isoformat()},{c['open']:.2f},{c['high']:.2f},{c['low']:.2f},{c['close']:.2f},{c['vol']},{c['delta']},{c['spread_sum']/max(c['vol'],1):.2f}\n")
        if c["ts"].minute % 15 == 10:
            self.bars15[name] = to15(self.bars5[name]).tail(1500)
            try: self.step(name)
            except Exception: log(name, "step error:", traceback.format_exc())

    # ------------------------------------------------------------------ the book, one 15-min bar
    def step(self, name):
        if name in DATA_ONLY: return                       # doc 252: bars only, no ladder
        d = self.bars15[name]; st = self.st[name]; mk = self.mkt[name]; hours = INSTR[name]["hours"]
        if len(d) < 300: log(name, "not enough bars", len(d)); return
        ema, lo_b, hi_b, a, allow = P6.indicators(d, name); i = len(d) - 1; ts = d.index[i]
        C, H, L = d.close.values, d.high.values, d.low.values
        ok = bool(allow[i]) if np.isfinite(allow[i]) else False
        if st["since"] is None:
            st["since"] = str(ts); self.save(); log(f"{name}: first bar {ts:%H:%M} — watermark adopted, no trade (paperbook6 rule)"); return
        if not np.isfinite(a[i]) or a[i] <= 0: return
        self.sync(name)
        log(f"{name} {ts:%H:%M} c {C[i]:.1f} ema {ema[i]:.1f} band {lo_b[i]:.1f}-{hi_b[i]:.1f} atr {a[i]:.1f} regime {'ON' if ok else 'off'} "
            f"L {len((st['pos']['L'] or {}).get('lots', []))} S {len((st['pos']['S'] or {}).get('lots', []))} orders {len(st['orders'])}")
        for side in ("L", "S"):
            p = st["pos"].get(side)
            if not p: continue
            s = 1 if side == "L" else -1
            broke = (C[i] < lo_b[i] - 1.5*a[i]) or (C[i] > hi_b[i] + 1.5*a[i]); age = int((ts - pd.Timestamp(p["open"])) / pd.Timedelta(minutes=15))
            if broke or age >= P6.CAP_BARS or not ok:
                how = "break" if broke else ("cap" if age >= P6.CAP_BARS else "regime")
                self.close_side(name, side, how); continue
            tgt = round(float(ema[i]), 1); brk = round(float(lo_b[i] - 1.5*a[i]) if side == "L" else float(hi_b[i] + 1.5*a[i]), 1)
            for lot in p["lots"]:
                if abs(lot.get("tgt", 0) - tgt) >= 0.5 or abs(lot.get("brk", 0) - brk) >= 0.5:
                    if not self.dry:
                        try:
                            r = self.ig.update_open_position(limit_level=tgt, stop_level=brk, deal_id=lot["deal_id"])
                            if r.get("dealStatus", "ACCEPTED") != "ACCEPTED": log(name, "update lot:", r.get("reason")); continue
                        except Exception as ex: log(name, "update lot:", ex); continue
                    lot["tgt"], lot["brk"] = tgt, brk
        # entries — doc 171: ladder size from book equity (15% of equity as margin), and only the TWO nearest rungs on the side price is
        # approaching rest as working orders (IG reserves margin against every working order; doc 137)
        approach = "L" if (C[i] - lo_b[i]) <= (hi_b[i] - C[i]) else "S"
        m_ = INSTR[name]; u_ = m_.get("unit", lambda p: p)(float(C[i]))
        full = (self.beq.range_full(u_) * 0.05 / m_.get("margin", 0.05)) if self.beq else RANGE_SIZE   # FX: same 15% of equity as margin, at 3.33%
        day_ok = self.beq.day_ok() if self.beq else True
        onot = (self.notional_fn() if self.notional_fn else 0.0) + sum(o["size"] * o["price"] for o in st["orders"].values())   # resting orders count: they can fill
        blk = shock_block(d, i) if name in SHOCK else (False, False)
        for side in ("L", "S"):
            if NO_ORDERS or not INSTR[name].get("ladder", True): self.cancel_orders(name, side); continue
            if not _in_hours(ts, hours): continue
            if blk[0 if side == "L" else 1]:
                if st["orders"] or not st["pos"].get(side): log(f"{name}: shock pause — no {'long' if side == 'L' else 'short'} rungs against an abnormal bar (doc 190 S1)")
                self.cancel_orders(name, side); continue
            if not ok or (P6.LONGS_OFF and side == "L") or in_blackout(utcnow(), pd.Timedelta(minutes=20)):
                if in_blackout(utcnow(), pd.Timedelta(minutes=20)) and st["orders"]: log(name, "FOMC blackout — entry orders cancelled (doc 154)")
                self.cancel_orders(name, side); continue
            if not day_ok:
                if st["orders"]: log(name, "book daily stop (-4%) reached — entry orders cancelled")
                self.cancel_orders(name, side); continue
            ct = st["cool"].get(side)
            if ct and ts < pd.Timestamp(ct) + pd.Timedelta(hours=P6.COOLDOWN_H): continue
            p = st["pos"].get(side)
            if p is None and (name in self.disabled or self.gov.get(NTR(name), 0) >= MAXT or self.gov.get(DPL, 0.0) <= -LOSSCAP): continue
            tried = set(p["tried"]) if p else set(); limits = []
            for k, (frac, off) in enumerate(P6.BID):
                if k in tried: continue
                price = round(float(lo_b[i] + off*a[i]) if side == "L" else float(hi_b[i] - off*a[i]), 1)
                size = max(mk["min"], round(frac*full, 2)); key = f"{side}{k}"
                if self.beq:
                    have = st["orders"].get(key); base = onot - (have["size"] * have["price"] if have else 0.0)
                    size = self.beq.cap(size, price, base, mk["min"])
                    if size <= 0: self.cancel_orders(name, side, k); continue
                beyond = (C[i] <= price) if side == "L" else (C[i] >= price)
                if beyond: self.cancel_orders(name, side, k); self.fill_market(name, side, k, size, price, ts)
                else: limits.append((abs(C[i] - price), k, size, price, key))
            keep = {x[1] for x in sorted(limits)[:2]} if side == approach else set()
            for _, k, size, price, key in limits:
                if k in keep: self.place_limit(name, side, k, size, price, key); onot += size * price
                else: self.cancel_orders(name, side, k)
        self.save()

    # ------------------------------------------------------------------ orders and fills
    def ref(self, name, side, k): return f"RG{name}{side}{k}{utcnow():%d%H%M}"[:30]

    def place_limit(self, name, side, k, size, price, key):
        st = self.st[name]; mk = self.mkt[name]; o = st["orders"].get(key)
        if o and abs(o["price"] - price) < 1.0: return
        if o: self.cancel_orders(name, side, k)
        if self.dry: log(f"{name} dry: would place {'BUY' if side=='L' else 'SELL'} LIMIT rung {k} {size}/pt at {price}"); st["orders"][key] = {"deal_id": None, "ref": "dry", "price": price, "size": size}; return
        try:
            r = self.ig.create_working_order(currency_code=self.ccy, direction="BUY" if side == "L" else "SELL", epic=mk["epic"], expiry=mk["expiry"], guaranteed_stop=False,
                                             level=price, size=size, time_in_force="GOOD_TILL_CANCELLED", order_type="LIMIT", deal_reference=self.ref(name, side, k), force_open=True)
            if r.get("dealStatus") != "ACCEPTED": log(name, "working order rejected:", r.get("reason")); return
            st["orders"][key] = {"deal_id": r.get("dealId"), "ref": r.get("dealReference"), "price": price, "size": size}
            log(f"{name} LIMIT {'BUY' if side=='L' else 'SELL'} rung {k} {size}/pt at {price} placed ({r.get('dealId')})")
        except Exception as ex: log(name, "working order:", ex)

    def cancel_orders(self, name, side, k=None):
        st = self.st[name]
        for key in [x for x in list(st["orders"]) if x[0] == side and (k is None or x == f"{side}{k}")]:
            o = st["orders"].pop(key)
            if self.dry or not o.get("deal_id"): continue
            try: self.ig.delete_working_order(o["deal_id"])
            except Exception as ex: log(name, "cancel", key, ex)

    def fill_market(self, name, side, k, size, price, ts):
        mk = self.mkt[name]; st = self.st[name]
        if self.dry: log(f"{name} dry: would MARKET {'BUY' if side=='L' else 'SELL'} rung {k} {size}/pt (close beyond {price})"); self.add_lot(name, side, k, price, size, "dry", ts); return
        try:
            r = self.ig.create_open_position(currency_code=self.ccy, direction="BUY" if side == "L" else "SELL", epic=mk["epic"], expiry=mk["expiry"], force_open=True, guaranteed_stop=False,
                                             level=None, limit_distance=None, limit_level=None, order_type="MARKET", quote_id=None, size=size, stop_distance=None, stop_level=None,
                                             trailing_stop=False, trailing_stop_increment=None)
            if r.get("dealStatus") != "ACCEPTED": log(name, "market order rejected:", r.get("reason")); return
            self.add_lot(name, side, k, float(r["level"]), size, r["dealId"], ts); log(f"{name} FILLED MARKET {'BUY' if side=='L' else 'SELL'} rung {k} {size}/pt at {r['level']}")
        except Exception as ex: log(name, "market order:", ex)

    def add_lot(self, name, side, k, px, size, deal_id, ts):
        st = self.st[name]; p = st["pos"].get(side)
        if p is None:
            p = {"open": str(ts), "lots": [], "tried": [], "closed": []}; st["pos"][side] = p; self.gov[NTR(name)] = self.gov.get(NTR(name), 0) + 1
        p["tried"].append(k); p["lots"].append({"deal_id": deal_id, "px": float(px), "sz": float(size), "k": k, "tgt": 0, "brk": 0})

    def sync(self, name):
        """Working orders that filled become lots; lots IG closed (limit at the mid, stop at the break) are booked."""
        if self.dry: return
        st = self.st[name]; mk = self.mkt[name]
        try:
            opn = [x for x in self.ig.fetch_open_positions()["positions"] if x["market"]["epic"] == mk["epic"]]
            wo = {x["workingOrderData"]["dealId"] for x in self.ig.fetch_working_orders().get("workingOrders", [])}
        except Exception as ex: log(name, "sync:", ex); return
        byref = {x["position"].get("dealReference"): x["position"] for x in opn}; ids = {x["position"]["dealId"] for x in opn}
        for key, o in list(st["orders"].items()):
            if o.get("deal_id") in wo: continue
            pos = byref.get(o.get("ref"))
            st["orders"].pop(key)
            if pos:
                side, k = key[0], int(key[1:]); ts = self.bars15[name].index[-1]
                self.add_lot(name, side, k, float(pos["level"]), float(pos["size"]), pos["dealId"], ts); log(f"{name} LIMIT rung {k} filled at {pos['level']}")
        now = utcnow()
        for side in ("L", "S"):
            p = st["pos"].get(side)
            if not p: continue
            gone = [l for l in p["lots"] if l["deal_id"] not in ids]
            if gone:
                lv = self.exit_levels(name, gone)
                for l in gone:
                    px = lv.get(l["deal_id"], np.nan); s = 1 if side == "L" else -1
                    pts = s*(px - l["px"]) if np.isfinite(px) else np.nan
                    p["closed"].append({"k": l["k"], "px": l["px"], "exit": px, "sz": l["sz"], "pts": pts, "how": "ig_limit_or_stop"})
                p["lots"] = [l for l in p["lots"] if l["deal_id"] in ids]
                if not p["lots"]: self.book(name, side, "sold_or_stop")

    def exit_levels(self, name, lots):
        """IG's transaction 'reference' is not the position dealId (26 Oct: both lots booked NaN). Match closed lots by instrument,
        open level (±0.5) and size instead; each transaction is used once."""
        out = {}; mk = self.mkt[name]
        try:
            now = utcnow(); tx = self.ig.fetch_transaction_history(trans_type="ALL", from_date=(now - dt.timedelta(hours=24)).strftime("%Y-%m-%dT%H:%M:%S"), to_date=now.strftime("%Y-%m-%dT%H:%M:%S"), page_size=100)
            rows = [t for t in (tx.get("transactions", tx) if isinstance(tx, dict) else tx) if str(t.get("transactionType", "")).upper() == "DEAL"]
            used = set()
            for l in lots:
                for k, t in enumerate(rows):
                    if k in used: continue
                    try: ol, cl, sz = float(t.get("openLevel")), float(t.get("closeLevel")), abs(float(str(t.get("size")).replace("+", "")))
                    except Exception: continue
                    sc = next((f for f in (1, 10, 100, 1000, 10000) if abs(ol * f - l["px"]) <= 0.5), None)   # 14 Nov: FX/US 500 history quotes a different scale (NaN exits)
                    if sc and abs(sz - l["sz"]) < 1e-6:
                        out[l["deal_id"]] = cl * sc; used.add(k); break
        except Exception as ex: log(name, "exit levels:", ex)
        return out

    def close_side(self, name, side, how):
        st = self.st[name]; mk = self.mkt[name]; p = st["pos"].get(side)
        self.cancel_orders(name, side)
        for l in list(p["lots"]):
            px = np.nan
            if self.dry: px = float(self.bars15[name].close.iloc[-1])
            else:
                try:
                    r = self.ig.close_open_position(deal_id=l["deal_id"], direction="SELL" if side == "L" else "BUY", epic=None, expiry=None, level=None, order_type="MARKET", quote_id=None, size=l["sz"])
                    px = float(r.get("level") or np.nan)
                except Exception as ex: log(name, "close lot:", ex); continue
            s = 1 if side == "L" else -1
            p["closed"].append({"k": l["k"], "px": l["px"], "exit": px, "sz": l["sz"], "pts": s*(px - l["px"]) if np.isfinite(px) else np.nan, "how": how}); p["lots"].remove(l)
        if not p["lots"]: self.book(name, side, how)

    def book(self, name, side, how):
        st = self.st[name]; p = st["pos"][side]; ts = self.bars15[name].index[-1]
        gbp = float(np.nansum([c["pts"]*c["sz"] for c in p["closed"]])); n = len(p["closed"])
        import csv as _csv
        hdr = not os.path.exists(TRADES)
        with open(TRADES, "a", newline="") as f:
            w = _csv.writer(f)
            if hdr: w.writerow(["instr", "side", "opened", "closed", "lots", "gbp", "how", "detail"])
            w.writerow([name, side, p["open"], ts.isoformat(), n, f"{gbp:.2f}", how, json.dumps(p["closed"])])
        self.gov[DPL] = self.gov.get(DPL, 0.0) + gbp; st["pos"][side] = None; st["cool"][side] = str(ts)
        if self.beq: self.beq.add(gbp, "range")
        log(f"{name} EPISODE {side} closed ({how}): {n} lots, {gbp:+.2f} {self.ccy} (ladders today {self.gov.get(DPL, 0.0):+.2f} {self.ccy})")

    def end_of_job(self):
        ny = utcnow().astimezone(ZoneInfo("America/New_York"))
        weekend = ny.weekday() == 4 and ny.hour >= 15   # doc 189 (DK 6 Nov "Yes"): no ladder positions held over the weekend (gap risk)
        for name in self.mkt:
            for side in ("L", "S"):
                self.cancel_orders(name, side)
                if weekend and (self.st.get(name, {}).get("pos") or {}).get(side):
                    log(f"{name} {side}: Friday close — flattening before the weekend"); self.close_side(name, side, "weekend")
        self.save(); log("working orders cancelled; " + ("all ladder positions closed for the weekend" if weekend else "positions left to IG's limit (mid) and stop (break) until the next job"))

    def save(self): json.dump(self.st, open(STATE, "w"), indent=1)
