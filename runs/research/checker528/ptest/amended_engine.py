"""
AUCLAIRSDAD SCORE BOOK on IG US Tech 100 - DEMO ONLY (docs 307-311; DK 3 Dec 17:08 "Yes", "keep grappling with this one").
Backtest (stage 5c, cash hours, Dukascopy NQ 5-min, 2020-25, data spread, NO slippage): +1.61 pts/trade, t 2.97, n 6,671, 61.6% win;
Aug-Nov 2026 (in no test) +6.63. NOT validated: it FAILED the pre-registered pass mark (median t 1.55 < 2.0), the edge is gone at about
+1.6 pts extra cost (doc 308; live slippage measured ~1.3), and the method did NOT transfer to QQQ (doc 309). This engine exists to measure what
the backtests cannot: real IG demo fills and slippage. Promotion rule: 2 weeks and 20+ trades; the demo result decides, nothing goes live on backtests.

Rule (identical to src/research/ad_scores.py, set0 trg60, panel exit):
  on each completed 5-min bar i of US Tech 100 that STARTS 09:30..15:50 New York (entry then lands inside cash hours):
    side = sign(close - open); trade only if sign(delta) == side AND EMA20/50 trend (shifted) == side AND TRIGGER score >= 60
    TRIGGER score = mean of the past-only 2,000-bar percentile ranks of: volume surge, |delta share|, range expansion, close location in the move direction.
    (the SETUP score is computed and logged but not used at set0)
  entry: market order as soon as the bar completes (the backtest assumes the next bar's open); one position at a time.
  exit (panel): stop max(45, 1.5 ATR) away on IG; IG limit at +9 ATR; at +25 pts the stop moves to entry + the entry spread; after that it trails 1 ATR behind the best
    price (checked on completed bars); closed at market after 36 bars (3 h).
Inputs: the live stream's tick-rule delta and tick-count volume (same construction as the tests, IG feed has ~1.7x the ticks; the ranks are scale-free). The history for the
ranks is this account's own logged bars (runs/ig_live and runs/ig_demo bars_*.csv), which carry the same delta/volume.
Logs: <OUT>/score_signals.csv (every candidate bar and what happened), <OUT>/score_trades.csv (fills, slippage vs the signal-bar close, spread, exit). State: <OUT>/score_state.json.
"""
import os, json, csv, glob, datetime as dt, traceback
import numpy as np, pandas as pd
_sn = os.environ.get("IG_SCORE_SKIP_NY", "")   # "600-630" = no fills 10:00-10:29 New York (minutes after midnight)
SKIPNY = tuple(int(x) for x in _sn.split("-")) if _sn.count("-") == 1 and all(x.strip().isdigit() for x in _sn.split("-")) else None
# (these two lines stay above the scoring function: the independent checker executes the engine text from that function down to the engine class)
from ig_mode import OUT, LIVE

STATE = f"{OUT}/score_state.json"; TRADES = f"{OUT}/score_trades.csv"; SIGS = f"{OUT}/score_signals.csv"
TZ = "America/New_York"; W = 2000; MAXB = 6000; TRG_MIN = 60.0; CAP = 36; BE_PTS = 25.0; STOP_MIN = 45.0; STOP_ATR = 1.5; TGT_ATR = 9.0
COLS = ["open", "high", "low", "close", "vol", "delta", "spread"]
SCORE_LOTS_MAX = 2   # checker528: ceiling on config score_lots; raising it needs a new independent check


def utcnow(): return dt.datetime.now(dt.timezone.utc)
def log(*a): print(utcnow().strftime("%H:%M:%S"), "[score]", *a, flush=True)


def load_logged(root=None, last=40):
    """Own logged 5-min bars (ts,open,high,low,close,vol,delta,spread; no header) from the live and demo folders, de-duplicated."""
    root = root or os.environ.get("QLAB_ROOT", os.getcwd()); fs = []
    for d in ("runs/ig_live", "runs/ig_demo"): fs += sorted(glob.glob(f"{root}/{d}/bars_20*.csv"))[-last:]
    parts = []
    for f in fs:
        try:
            x = pd.read_csv(f, header=None, names=["ts"] + COLS); x = x[x.ts != "ts"]; parts.append(x)
        except Exception: pass
    if not parts: return pd.DataFrame(columns=COLS)
    x = pd.concat(parts); x.index = pd.to_datetime(x.ts, utc=True, format="ISO8601"); x = x[COLS].astype(float)
    return x[~x.index.duplicated(keep="last")].sort_index()


def scores(b):
    """Return a frame with atr, htf, side, agree, setup, trigger for every bar of b (identical formulas to src/research/ad_scores.py)."""
    import paperbook7 as P7
    F = P7.features(b); a = F.atr; v = F.vol.astype(float); dl = F.delta.astype(float); c = F.close; h = F.high; l = F.low; o = F.open
    rk = lambda x: x.rolling(W, min_periods=500).rank(pct=True) * 100; p = lambda x: x.shift(1)
    rng_ = h - l; loc = ((c - l) / rng_.replace(0, np.nan)).fillna(0.5); side = np.sign(c - o)
    setup = [100 - rk(p((h.rolling(20).max() - l.rolling(20).min()) / a)), 100 - rk(p(c.rolling(20).std() / a)),
             100 - rk(p(v.rolling(5).mean() / v.rolling(20).mean())), 100 - rk(p(dl.rolling(10).sum().abs() / v.rolling(10).sum().replace(0, np.nan)))]
    trig = [rk(v / p(v.rolling(20).mean())), rk((dl / v.replace(0, np.nan)).abs()), rk(rng_ / p(rng_.rolling(20).mean())), rk(np.where(side > 0, loc, 1 - loc) * 1.0 + 0 * c)]
    out = pd.DataFrame({"atr": a, "htf": F.htf, "side": side, "setup": pd.concat(setup, axis=1).mean(axis=1, skipna=False),
                        "trigger": pd.concat(trig, axis=1).mean(axis=1, skipna=False)}, index=b.index)
    out["agree"] = (np.sign(dl) == side) & (F.htf == side) & (side != 0)
    return out


class ScoreEngine:
    def __init__(self, ig, ccy, dry, range_engine, book, notional_fn, name="NQ"):
        self.loss_limit = 0.0
        if LIVE:   # doc 377 (DK 15 Dec 15:28 "Also put Score into action. 6 out of 8 is a good start and we can monitor from there."): live only while "score" is in config/live_pot.json intraday engines and not paused
            import live_limits as L
            if "score" not in [e.lower() for e in L.engines("intraday")]: raise SystemExit("score engine: not in the live intraday engines (config/live_pot.json)")
            pz, why = L.paused("score")
            if pz: raise SystemExit(f"score engine paused on live: {why}")
            self.loss_limit = float(L.C.get("book_loss_limits_gbp", {}).get("score", 0) or 0)
        self.ig, self.ccy, self.dry, self.eng, self.beq, self.notional_fn, self.name = ig, ccy, dry, range_engine, book, notional_fn, name
        self.st = json.load(open(STATE)) if os.path.exists(STATE) else {}; self.st.setdefault("pos", None)
        self.ok = name in range_engine.mkt and name not in range_engine.disabled
        self.buf = load_logged().tail(MAXB)
        log(("on" if self.ok else "idle (no bars)"), name, f"- {len(self.buf)} own logged bars loaded" + (f" to {self.buf.index[-1]}" if len(self.buf) else ""), "| trigger >= 60, cash hours, panel exit")

    def on_bar5(self, epic, c):
        if not self.ok or self.eng.epic2name.get(epic) != self.name: return
        try:
            ts = pd.Timestamp(c["ts"]); ts = ts.tz_localize("UTC") if ts.tzinfo is None else ts
            row = pd.DataFrame([dict(open=c["open"], high=c["high"], low=c["low"], close=c["close"], vol=float(c["vol"]), delta=float(c["delta"]),
                                     spread=c["spread_sum"] / max(c["vol"], 1))], index=[ts])
            self.buf = pd.concat([self.buf, row]); self.buf = self.buf[~self.buf.index.duplicated(keep="last")].sort_index().tail(MAXB)
            self.step(ts)
        except Exception: log("step error:", traceback.format_exc())

    # ------------------------------------------------------------------ decisions
    def step(self, ts):
        if self.st.get("pos"): self.manage(ts)
        if self.st.get("pos"): return
        if len(self.buf) < 800: return
        ny = ts.tz_convert(TZ); m = ny.hour * 60 + ny.minute
        if ny.weekday() >= 5 or not (570 <= m < 955): return
        if SKIPNY and SKIPNY[0] <= m + 5 < SKIPNY[1]: return   # docs 460-461: no fills in this New York window (fill = bar start + 5 min). Env set on the DEMO workflow only; unset (live) = no change
        S = scores(self.buf); r = S.iloc[-1]
        if not (np.isfinite(r.trigger) and np.isfinite(r.atr) and r.side != 0): return
        if not (bool(r.agree) and r.trigger >= TRG_MIN): return
        why = "taken"
        if self.beq and not self.beq.day_ok(): why = "skipped: book day stop"
        elif self.live_lost() <= -self.loss_limit < 0: why = "skipped: score live loss limit reached (DK restarts it)"
        self.sig_log(ts, int(r.side), r, why)
        if why == "taken": self.open(int(r.side), r, ts)

    def live_lost(self):
        """Live only: this book's own closed result in pounds (from the live book log). 0 on demo or when no limit is set."""
        if not self.loss_limit or not self.beq: return 0.0
        try:
            if os.path.exists(TRADES):   # checker528: the book's own complete trade file - the shared book log keeps only its last 500 entries, so old trades would drop out of the sum
                with open(TRADES) as f: return float(sum(float(x["gbp"]) for x in csv.DictReader(f) if str(x.get("gbp", "nan")).strip().lower() not in ("", "nan", "none")))
            return float(sum(float(x[2]) for x in self.beq.s.get("log", []) if str(x[1]).lower() == "score"))
        except Exception: return 0.0

    def find_new(self, before, side, size):
        """A position on our market, our direction and size, that was not open before the order: (deal_id, level) or None. Raises if IG cannot be read."""
        mk = self.eng.mkt[self.name]
        for x in self.ig.fetch_open_positions()["positions"]:
            pp = x["position"]
            if pp["dealId"] in before or x["market"]["epic"] != mk["epic"]: continue
            if (1 if pp["direction"] == "BUY" else -1) == side and abs(float(pp.get("size", pp.get("dealSize", 0))) - size) < 1e-9: return pp["dealId"], float(pp["level"])
        return None

    def sig_log(self, ts, side, r, why):
        new = not os.path.exists(SIGS)
        with open(SIGS, "a") as f:
            if new: f.write("bar,side,trigger,setup,atr,spread,what,logged\n")
            f.write(f"{ts.isoformat()},{side},{r.trigger:.1f},{r.setup:.1f},{r.atr:.2f},{self.buf.spread.iloc[-1]:.2f},{why},{utcnow().isoformat(timespec='seconds')}\n")

    def open(self, side, r, ts):
        mk = self.eng.mkt[self.name]; close = float(self.buf.close.iloc[-1]); spr = float(self.buf.spread.iloc[-1]); atr = float(r.atr)
        stopd = max(STOP_MIN, STOP_ATR * atr); tgtd = TGT_ATR * atr
        size = mk["min"]; lots = 1   # doc 528 + checker528: config "score_lots" = whole multiples of IG's minimum stake, LIVE only; absent = 1 = exactly as before
        try:
            if LIVE and self.loss_limit and self.beq:
                import live_limits as _L
                lots = max(1, min(SCORE_LOTS_MAX, int(_L.C.get("score_lots", 1)))); fl = _L.C.get("score_lots_floor_gbp")
                pot = self.beq.pot.pot if self.beq.pot is not None and "acc" in self.beq.pot.s else self.beq.eq
                # above one lot ONLY while this book's closed live result is at or above the floor in pounds (no floor set = one lot), and only if the stop loss fits the 2% rule
                if lots > 1 and (fl is None or self.live_lost() < float(fl) or stopd * mk["min"] * lots > _L.intraday_risk(pot) * pot): lots = 1
        except Exception: lots = 1
        if lots > 1: size = round(mk["min"] * lots, 2)
        if self.beq: size = self.beq.cap(size, close, self.notional_fn() if self.notional_fn else 0.0, mk["min"])
        if size <= 0: log("skipped, 5x exposure cap"); return
        if self.dry: px = close; deal = "dry"
        else:
            stop_l = round(close - side * stopd, 1); lim_l = round(close + side * tgtd, 1)
            # doc 377 (15 Dec, before live): an order call that times out may still have been filled - resolve it against IG instead of losing track of it
            try: before = {x["position"]["dealId"] for x in self.ig.fetch_open_positions()["positions"]}
            except Exception as ex: log("cannot read open positions before the order - no trade:", ex); return
            res = None
            try:
                res = self.ig.create_open_position(currency_code=self.ccy, direction="BUY" if side == 1 else "SELL", epic=mk["epic"], expiry=mk["expiry"], force_open=True,
                                                   guaranteed_stop=False, level=None, limit_distance=None, limit_level=lim_l, order_type="MARKET", quote_id=None, size=size,
                                                   stop_distance=None, stop_level=stop_l, trailing_stop=False, trailing_stop_increment=None)
            except Exception as ex: log("order call raised - resolving against IG:", ex)
            if isinstance(res, dict) and res.get("dealStatus") == "ACCEPTED" and res.get("level"): px = float(res["level"]); deal = res["dealId"]
            elif isinstance(res, dict) and res.get("dealStatus") == "REJECTED": log("order rejected:", res.get("reason")); return
            else:
                import time as _t
                found = None
                for _ in range(3):
                    _t.sleep(2)
                    try:
                        found = self.find_new(before, side, size)
                        if found: break
                    except Exception as ex: log("resolve:", ex)
                if not found: log("ORDER UNCONFIRMED and no new position found at IG - no trade recorded (if one appears it carries its IG stop and target)"); return
                deal, px = found; log(f"order adopted from IG after an unconfirmed call: {deal} at {px}")
        self.st["pos"] = dict(deal_id=deal, side=side, px=px, sz=size, sig_ts=ts.isoformat(), sig_close=close, atr=atr, spread=spr, best=px, be=False,
                              stop=px - side * stopd, tgt=px + side * tgtd, trigger=float(r.trigger), t=utcnow().isoformat(timespec="seconds"))
        log(f"OPEN {'BUY' if side == 1 else 'SELL'} {size}/pt at {px} (signal close {close}, slip {side * (px - close):+.1f}) stop {self.st['pos']['stop']:.1f} target {self.st['pos']['tgt']:.1f} trigger {r.trigger:.0f}"); self.save()

    def manage(self, ts):
        p = self.st["pos"]; s = p["side"]; self.sync()
        p = self.st.get("pos")
        if not p: return
        k = int(round((ts - pd.Timestamp(p["sig_ts"])).total_seconds() / 300))
        if k < 1: return
        bar = self.buf.iloc[-1]; lo, hi = float(bar.low), float(bar.high)
        if self.dry or p["deal_id"] == "dry":                                           # dry/replay: the stop and target are simulated on the bar (stop first)
            if (s == 1 and lo <= p["stop"]) or (s == -1 and hi >= p["stop"]): self.book(p["stop"], "stop (dry)"); return
            if (s == 1 and hi >= p["tgt"]) or (s == -1 and lo <= p["tgt"]): self.book(p["tgt"], "target (dry)"); return
        fav = hi if s == 1 else lo
        p["best"] = max(p["best"], fav) if s == 1 else min(p["best"], fav)
        new = p["stop"]
        if not p["be"] and s * (p["best"] - p["px"]) >= BE_PTS: p["be"] = True; new = p["px"] + s * p["spread"]
        if p["be"]:
            t = p["best"] - s * p["atr"]
            if (s == 1 and t > new) or (s == -1 and t < new): new = t
        if k >= CAP: self.close("cap (3h)"); return
        if abs(new - p["stop"]) >= 0.5 and (new - p["stop"]) * s > 0:
            if self.dry or p["deal_id"] == "dry": p["stop"] = new
            else:
                try:
                    r = self.ig.update_open_position(limit_level=round(p["tgt"], 1), stop_level=round(new, 1), deal_id=p["deal_id"])
                    if r.get("dealStatus", "ACCEPTED") == "ACCEPTED": p["stop"] = new; log(f"stop -> {new:.1f} ({'BE/trail' if p['be'] else 'init'})")
                except Exception as ex: log("update stop:", ex)
        self.save()

    def sync(self):
        p = self.st["pos"]
        if self.dry or p["deal_id"] == "dry": return
        try: ids = {x["position"]["dealId"] for x in self.ig.fetch_open_positions()["positions"]}
        except Exception as ex: log("sync:", ex); return
        if p["deal_id"] in ids: return
        lv = self.eng.exit_levels(self.name, [dict(deal_id=p["deal_id"], px=p["px"], sz=p["sz"])])
        px = lv.get(p["deal_id"], np.nan); how = "IG stop/target"
        if np.isfinite(px): how = "IG target" if p["side"] * (px - p["px"]) > 0 and abs(px - p["tgt"]) < abs(px - p["stop"]) else "IG stop"
        self.book(px, how)

    def close(self, how):
        p = self.st.get("pos")
        if not p: return
        px = np.nan
        if self.dry or p["deal_id"] == "dry": px = float(self.buf.close.iloc[-1])
        else:
            try:
                r = self.ig.close_open_position(deal_id=p["deal_id"], direction="SELL" if p["side"] == 1 else "BUY", epic=None, expiry=None, level=None, order_type="MARKET", quote_id=None, size=p["sz"])
                if r.get("dealStatus", "ACCEPTED") != "ACCEPTED": log("close not accepted - position kept, retried on the next bar:", r.get("reason")); self.sync(); return
                px = float(r.get("level") or np.nan)
            except Exception as ex: log("close:", ex); self.sync(); return
        self.book(px, how)

    def book(self, px, how):
        p = self.st["pos"]; self.st["pos"] = None
        pts = p["side"] * (px - p["px"]) if np.isfinite(px) else np.nan; gbp = pts * p["sz"] if np.isfinite(pts) else np.nan
        slip = p["side"] * (p["px"] - p["sig_close"])
        hdr = not os.path.exists(TRADES)
        with open(TRADES, "a", newline="") as f:
            w = csv.writer(f)
            if hdr: w.writerow(["opened", "closed", "side", "signal_close", "entry", "entry_slip", "spread", "trigger", "exit", "size", "pts", "gbp", "how"])
            w.writerow([p["t"], utcnow().isoformat(timespec="seconds"), p["side"], f"{p['sig_close']:.1f}", p["px"], f"{slip:+.1f}", f"{p['spread']:.2f}", f"{p['trigger']:.0f}", px, p["sz"], f"{pts:.1f}", f"{gbp:.2f}", how])
        if self.beq and np.isfinite(gbp): self.beq.add(gbp, "score")
        log(f"CLOSED ({how}) {pts:+.1f} pts, {gbp:+.2f} {self.ccy}"); self.save()

    def end_of_job(self):
        if self.st.get("pos"): log("job ending - position kept (stop and limit sit on IG; managed again by the next job)")
        self.save()

    def save(self): json.dump(self.st, open(STATE, "w"), indent=1)
