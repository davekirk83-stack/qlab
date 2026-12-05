"""
AUCLAIRSDAD "COIL IGNITION" BOOK on IG US Tech 100 - DEMO ONLY (docs 350-352a; DK 5 Dec 08:38 "Crack on", 09:14 "Keep going").
His own Sierra Chart study (docs/auclairsdad/CoilIgnition_part1/2.cpp.txt) with the inputs HE ran it with (his post of 29 Jul 2026), minus the
order-flow condition, which IG cannot supply. Backtest (doc 352, checker 352a; IG cost 1.2 cash hours / 2.2 outside): Apr-Nov 2026 +854 to +1,019 pts,
2024 +3,090 to +3,646, 2025 -420 to -795; about 4 trades a weekday, 54-56% won, winner ~+47, loser ~-50. NOT PROVEN: the pre-registered pass mark was
narrowly missed (2025 lost), and the checker showed the result turns negative if the high is assumed to come before the low inside every fast minute -
the 27.5-point trail is inside one-minute noise and one-minute data cannot settle it. THIS ENGINE EXISTS TO SETTLE THAT WITH REAL FILLS.
Promotion rule: 2 weeks and 20+ trades; DK decides; nothing goes live on backtests.

Rule (each completed 5-minute bar i of US Tech 100, all sessions):
  ATR = Wilder ATR(20). Coil = highest high / lowest low of bars i-5..i-1; coiled if (coil high - coil low) / ATR[i-1] <= 4.0.
  Ignited if true range[i] / ATR[i-1] >= 1.25. LONG if close[i] > coil high and close in the upper half of the bar; SHORT mirror.
  Trend gate: close beyond EMA36 and EMA72 with EMA36 beyond EMA72 on the trade's side. Range-expansion gate: (high - low) >= 1.3 x mean true range of the 5 coil bars.
  Entry: market, as soon as the bar completes; one position; IG minimum size.
  Exit: hard stop 50 pts resting on IG. Once the mid price is 47 pts in favour the stop is moved to 27.5 pts behind the best mid price and ratcheted on
  ticks (IG holds the stop, so it fills in real time on IG's own quote). No target, no time stop. Closed at market at 15:55 New York.
  No entries from bars starting 15:50-18:05 NY, Fri from 15:50, Sat, Sun before 18:05. At most 5 trades a trading day (day starts 18:00 NY); 5-bar cooloff after an exit.
Logs: <OUT>/coil_signals.csv (EVERY core setup with each gate's pass/fail and what was done - his logger method), <OUT>/coil_trades.csv
(fills, slippage vs the signal close, spread, best excursion, whether the trail armed, exit). State: <OUT>/coil_state.json.
"""
import os, json, csv, time, datetime as dt, traceback
import numpy as np, pandas as pd
from ig_mode import OUT, LIVE

STATE = f"{OUT}/coil_state.json"; TRADES = f"{OUT}/coil_trades.csv"; SIGS = f"{OUT}/coil_signals.csv"
TZ = "America/New_York"; ATRN = 20; COIL = 5; MAXC = 4.0; MINEXP = 1.25; CPOS = 0.5; F1 = 36; F2 = 72; REXP = 1.3
STOP = 50.0; ACT = 47.0; OFF = 27.5; MAXD = 5; COOL = 5; MAXB = 1500; MINBARS = 120
COLS = ["open", "high", "low", "close", "vol", "delta", "spread"]


def utcnow(): return dt.datetime.now(dt.timezone.utc)
def log(*a): print(utcnow().strftime("%H:%M:%S"), "[coil]", *a, flush=True)


def wilder_atr(h, l, c, n):
    pc = np.r_[c[0], c[:-1]]; tr = np.maximum(h - l, np.maximum(np.abs(h - pc), np.abs(l - pc))); tr[0] = h[0] - l[0]; a = np.empty(len(tr)); a[0] = tr[0]
    for i in range(1, len(tr)):
        if i < n: a[i] = (a[i - 1] * i + tr[i]) / (i + 1)
        elif i == n: a[i] = tr[i - n + 1:i + 1].mean()
        else: a[i] = (a[i - 1] * (n - 1) + tr[i]) / n
    return tr, a


def setup(b):
    """Reading for the LAST bar of b: dict(side, atr, contract, expa, cpos, htf, rexp_ok, rexp) - side 0 if no core setup. Same formulas as the tests."""
    o, h, l, c = (b[k].values.astype(float) for k in ("open", "high", "low", "close")); n = len(c); i = n - 1
    tr, atr = wilder_atr(h, l, c, ATRN); ra = atr[i - 1]; ch = h[i - COIL:i].max(); cl = l[i - COIL:i].min()
    contract = (ch - cl) / ra if ra > 0 else np.inf; expa = tr[i] / ra if ra > 0 else 0.0; rng = h[i] - l[i]; cpos = (c[i] - l[i]) / rng if rng > 0 else 0.5
    S = pd.Series(c); ef = S.ewm(span=F1, adjust=False).mean().values[i]; es = S.ewm(span=F2, adjust=False).mean().values[i]
    side = 0
    if contract <= MAXC and expa >= MINEXP:
        if c[i] > ch and cpos >= CPOS: side = 1
        elif c[i] < cl and cpos <= 1 - CPOS: side = -1
    htf = bool((c[i] > ef and c[i] > es and ef > es) if side == 1 else (c[i] < ef and c[i] < es and ef < es) if side == -1 else False)
    mtr = tr[i - COIL:i].mean(); rexp = rng / mtr if mtr > 0 else 0.0
    return dict(side=side, atr=float(atr[i]), contract=float(contract), expa=float(expa), cpos=float(cpos), htf=htf, rexp=float(rexp), rexp_ok=bool(rexp >= REXP))


def closed_for_entry(ts):
    ny = ts.tz_convert(TZ); m = ny.hour * 60 + ny.minute; d = ny.weekday()
    return (950 <= m < 1085) or d == 5 or (d == 6 and m < 1085) or (d == 4 and m >= 950)


def trading_day(ts): return str((ts.tz_convert(TZ) + pd.Timedelta(hours=6)).date())


class CoilEngine:
    def __init__(self, ig, ccy, dry, range_engine, book, notional_fn, name="NQ", buf=None):
        if LIVE: raise SystemExit("coil engine: DEMO ONLY (docs 350-352a; the promotion rule applies)")
        self.ig, self.ccy, self.dry, self.eng, self.beq, self.notional_fn, self.name = ig, ccy, dry, range_engine, book, notional_fn, name
        self.st = json.load(open(STATE)) if os.path.exists(STATE) else {}; self.st.setdefault("pos", None); self.st.setdefault("days", {}); self.st.setdefault("last_exit", None)
        self.ok = name in range_engine.mkt and name not in range_engine.disabled; self.last_upd = 0.0
        if buf is None:
            from ig_score_engine import load_logged
            buf = load_logged()
        self.buf = buf.tail(MAXB)
        log(("on" if self.ok else "idle (no bars)"), name, f"- {len(self.buf)} own logged bars loaded" + (f" to {self.buf.index[-1]}" if len(self.buf) else ""), f"| stop {STOP:.0f}, trail arms +{ACT:.0f}, trails {OFF}")

    # ------------------------------------------------------------------ bars
    def on_bar5(self, epic, c):
        if not self.ok or self.eng.epic2name.get(epic) != self.name: return
        try:
            ts = pd.Timestamp(c["ts"]); ts = ts.tz_localize("UTC") if ts.tzinfo is None else ts
            row = pd.DataFrame([dict(open=c["open"], high=c["high"], low=c["low"], close=c["close"], vol=float(c["vol"]), delta=float(c["delta"]),
                                     spread=c["spread_sum"] / max(c["vol"], 1))], index=[ts])
            self.buf = pd.concat([self.buf, row]); self.buf = self.buf[~self.buf.index.duplicated(keep="last")].sort_index().tail(MAXB)
            self.step(ts)
        except Exception: log("step error:", traceback.format_exc())

    def step(self, ts):
        nxt = ts + pd.Timedelta(minutes=5); ny = nxt.tz_convert(TZ); m = ny.hour * 60 + ny.minute
        if self.st.get("pos"):
            self.sync()
            p = self.st.get("pos")
            if p and (self.dry or p["deal_id"] == "dry"): self.dry_bar(p)
            if self.st.get("pos") and 955 <= m < 1085: self.close("day end 15:55 NY")
        if self.st.get("pos") or len(self.buf) < MINBARS: return
        tail = self.buf.index[-(COIL + 2):]
        if (tail[-1] - tail[0]) > pd.Timedelta(minutes=5 * (COIL + 1) + 1): return          # the coil bars must be consecutive (a job gap sits inside them otherwise)
        r = setup(self.buf)
        if r["side"] == 0: return
        day = trading_day(nxt); why = "taken"
        if closed_for_entry(ts): why = "skipped: closed window"
        elif not r["htf"]: why = "rejected: trend gate"
        elif not r["rexp_ok"]: why = "rejected: range expansion"
        elif self.st["days"].get(day, 0) >= MAXD: why = "skipped: 5 trades today"
        elif self.st.get("last_exit") and (ts - pd.Timestamp(self.st["last_exit"])) < pd.Timedelta(minutes=5 * COOL): why = "skipped: cooloff"
        elif self.beq and not self.beq.day_ok(): why = "skipped: book day stop"
        if why == "taken": why = self.open(r, ts, day)
        self.sig_log(ts, r, why)

    def sig_log(self, ts, r, why):
        new = not os.path.exists(SIGS)
        with open(SIGS, "a") as f:
            if new: f.write("bar,side,close,atr,contract,expa,cpos,trend_ok,rexp,rexp_ok,spread,what,logged\n")
            f.write(f"{ts.isoformat()},{r['side']},{float(self.buf.close.iloc[-1]):.1f},{r['atr']:.2f},{r['contract']:.2f},{r['expa']:.2f},{r['cpos']:.2f},{int(r['htf'])},{r['rexp']:.2f},{int(r['rexp_ok'])},"
                    f"{self.buf.spread.iloc[-1]:.2f},{why},{utcnow().isoformat(timespec='seconds')}\n")

    # ------------------------------------------------------------------ orders
    def open(self, r, ts, day):
        mk = self.eng.mkt[self.name]; side = r["side"]; close = float(self.buf.close.iloc[-1]); spr = float(self.buf.spread.iloc[-1]); size = mk["min"]
        if self.beq: size = self.beq.cap(size, close, self.notional_fn() if self.notional_fn else 0.0, mk["min"])
        if size <= 0: log("refused, 5x exposure cap"); return "refused: 5x exposure cap"
        if self.dry: px = close; deal = "dry"
        else:
            try:
                res = self.ig.create_open_position(currency_code=self.ccy, direction="BUY" if side == 1 else "SELL", epic=mk["epic"], expiry=mk["expiry"], force_open=True,
                                                   guaranteed_stop=False, level=None, limit_distance=None, limit_level=None, order_type="MARKET", quote_id=None, size=size,
                                                   stop_distance=None, stop_level=round(close - side * STOP, 1), trailing_stop=False, trailing_stop_increment=None)
            except Exception as ex: log("order error:", ex); return "refused: order error"
            if res.get("dealStatus") != "ACCEPTED": log("order rejected:", res.get("reason")); return f"refused: {res.get('reason')}"
            px = float(res["level"]); deal = res["dealId"]
        stop = px - side * STOP
        self.st["pos"] = dict(deal_id=deal, side=side, px=px, sz=size, sig_ts=ts.isoformat(), sig_close=close, atr=r["atr"], spread=spr, best=px, armed=False, stop=stop,
                              ig_stop=round(close - side * STOP, 1), t=utcnow().isoformat(timespec="seconds"))
        self.st["days"][day] = self.st["days"].get(day, 0) + 1; self.st["days"] = dict(sorted(self.st["days"].items())[-10:])
        if not (self.dry or deal == "dry") and abs(stop - self.st["pos"]["ig_stop"]) >= 0.5: self.move_stop(stop, force=True)      # stop measured from the fill, as his is
        log(f"OPEN {'BUY' if side == 1 else 'SELL'} {size}/pt at {px} (signal close {close}, slip {side * (px - close):+.1f}) stop {stop:.1f}; trail arms at {px + side * ACT:.1f}"); self.save()
        return "taken"

    def move_stop(self, new, force=False):
        p = self.st["pos"]
        if self.dry or p["deal_id"] == "dry": p["stop"] = new; p["ig_stop"] = new; return True
        if not force and time.time() - self.last_upd < 2.0: return False
        self.last_upd = time.time()
        try:
            r = self.ig.update_open_position(limit_level=None, stop_level=round(new, 1), deal_id=p["deal_id"])
            if r.get("dealStatus", "ACCEPTED") == "ACCEPTED": p["stop"] = new; p["ig_stop"] = round(new, 1); return True
            log("stop update rejected:", r.get("reason"))
        except Exception as ex: log("update stop:", ex)
        return False

    def on_tick(self, bid, ofr):
        """Called on every US Tech 100 quote. Arms the trail at +47 on the mid price and ratchets IG's stop 27.5 behind the best mid."""
        p = self.st.get("pos")
        if not p: return
        try:
            mid = (bid + ofr) / 2; s = p["side"]
            if (mid - p["best"]) * s > 0: p["best"] = mid
            if not p["armed"] and s * (p["best"] - p["px"]) >= ACT: p["armed"] = True; log(f"trail ARMED at {p['best']:.1f} (+{s * (p['best'] - p['px']):.1f})")
            if p["armed"]:
                new = p["best"] - s * OFF
                if (new - p["stop"]) * s >= 1.0:
                    if self.move_stop(new): log(f"stop -> {new:.1f} (best {p['best']:.1f})"); self.save()
            if self.dry or p["deal_id"] == "dry":
                px = bid if s == 1 else ofr
                if (s == 1 and px <= p["stop"]) or (s == -1 and px >= p["stop"]): self.book(p["stop"], "trail (dry)" if p["armed"] else "stop (dry)")
        except Exception: log("tick error:", traceback.format_exc())

    def dry_bar(self, p):
        """Dry/replay without ticks: the bar's adverse extreme first, then the favourable one."""
        bar = self.buf.iloc[-1]; s = p["side"]; adv = float(bar.low) if s == 1 else float(bar.high); fav = float(bar.high) if s == 1 else float(bar.low)
        if (s == 1 and adv <= p["stop"]) or (s == -1 and adv >= p["stop"]): self.book(p["stop"], "trail (dry)" if p["armed"] else "stop (dry)"); return
        if (fav - p["best"]) * s > 0: p["best"] = fav
        if s * (p["best"] - p["px"]) >= ACT: p["armed"] = True; p["stop"] = max(p["stop"], p["best"] - OFF) if s == 1 else min(p["stop"], p["best"] + OFF)

    def sync(self):
        p = self.st["pos"]
        if self.dry or p["deal_id"] == "dry": return
        try: ids = {x["position"]["dealId"] for x in self.ig.fetch_open_positions()["positions"]}
        except Exception as ex: log("sync:", ex); return
        if p["deal_id"] in ids: return
        lv = self.eng.exit_levels(self.name, [dict(deal_id=p["deal_id"], px=p["px"], sz=p["sz"])])
        self.book(lv.get(p["deal_id"], np.nan), "IG trail stop" if p["armed"] else "IG stop")

    def close(self, how):
        p = self.st.get("pos")
        if not p: return
        px = np.nan
        if self.dry or p["deal_id"] == "dry": px = float(self.buf.close.iloc[-1])
        else:
            try:
                r = self.ig.close_open_position(deal_id=p["deal_id"], direction="SELL" if p["side"] == 1 else "BUY", epic=None, expiry=None, level=None, order_type="MARKET", quote_id=None, size=p["sz"])
                px = float(r.get("level") or np.nan)
            except Exception as ex: log("close:", ex); self.sync(); return
        self.book(px, how)

    def book(self, px, how):
        p = self.st["pos"]; self.st["pos"] = None; self.st["last_exit"] = (self.buf.index[-1] if len(self.buf) else pd.Timestamp(utcnow())).isoformat()
        pts = p["side"] * (px - p["px"]) if np.isfinite(px) else np.nan; gbp = pts * p["sz"] if np.isfinite(pts) else np.nan
        hdr = not os.path.exists(TRADES)
        with open(TRADES, "a", newline="") as f:
            w = csv.writer(f)
            if hdr: w.writerow(["opened", "closed", "side", "signal_bar", "signal_close", "entry", "entry_slip", "spread", "atr", "best_excursion", "armed", "last_stop", "exit", "exit_vs_stop", "size", "pts", "gbp", "how"])
            w.writerow([p["t"], utcnow().isoformat(timespec="seconds"), p["side"], p["sig_ts"], f"{p['sig_close']:.1f}", p["px"], f"{p['side'] * (p['px'] - p['sig_close']):+.1f}", f"{p['spread']:.2f}", f"{p['atr']:.1f}",
                        f"{p['side'] * (p['best'] - p['px']):+.1f}", int(p["armed"]), f"{p['stop']:.1f}", px, f"{p['side'] * (px - p['stop']):+.1f}" if np.isfinite(px) else "", p["sz"], f"{pts:.1f}", f"{gbp:.2f}", how])
        if self.beq and np.isfinite(gbp): self.beq.add(gbp, "coil")
        log(f"CLOSED ({how}) {pts:+.1f} pts, {gbp:+.2f} {self.ccy}; best {p['side'] * (p['best'] - p['px']):+.1f}, armed {p['armed']}"); self.save()

    def end_of_job(self):
        if self.st.get("pos"): log("job ending - position kept (the stop sits on IG; the trail is ratcheted again by the next job)")
        self.save()

    def save(self): json.dump(self.st, open(STATE, "w"), indent=1)
