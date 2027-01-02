"""
NOISE-AREA INTRADAY MOMENTUM on IG US Tech 100 - DEMO ONLY (docs 287/288; Zarattini, Aziz & Barbon 2024 "Beat the Market").
Backtest (src/engine, QQQ 1-min 2016-Nov 2026 as the US Tech 100 proxy, IG spread 2.5 pts, this exact 5-min / time-weighted
version): 11.0%/yr at 100% notional, Sharpe 1.26, max drawdown -9.9%, monthly t 4.9, 11/11 years positive; after publication
(May 2024 on) Sharpe 1.14. Independent checker 29 Nov: confirmed (own implementation 10.7%, Sharpe 1.21).

Rules (identical to src/engine/strategies/noise_momo.py; decide() below is shared by the backtest replay test):
  noise sigma(M) = mean over the last 14 cash sessions of |close at minute M / 09:30 open - 1|
  UB = max(today's 09:30 open, yesterday's 16:00 close) x (1 + sigma);  LB = min(...) x (1 - sigma)
  only at 10:00, 10:30 ... 15:30 New York (on the close of the 5-min bar ending then):
     flat  -> BUY if close > UB, SELL if close < LB
     long  -> exit if close < max(UB, TWAP); reverse if close < LB      (TWAP = time-weighted average of today's typical prices)
     short -> exit if close > min(LB, TWAP); reverse if close > UB
     no stop-and-rebuy on the same side at the same decision
  flat at the 16:00 close (the bar ending 16:00). Size: 100% of book equity in notional (GBP/pt = equity / index level).
  A disaster stop 1.5% away sits on IG in case the runner dies (the backtest never needs it: normal exits are checked every 30 min).
State: <OUT>/noise_state.json; trades: <OUT>/noise_trades.csv. Its position survives a runner hand-over before 16:00 NY.
"""
import os, json, csv, datetime as dt, traceback
import numpy as np, pandas as pd
from ig_mode import OUT, LIVE

STATE = f"{OUT}/noise_state.json"; TRADES = f"{OUT}/noise_trades.csv"
TZ = "America/New_York"; DECIDE = [600 + 30 * k for k in range(12)]   # 10:00 .. 15:30 as minutes after midnight NY
DISASTER = 0.015
BRAKE = os.environ.get("IG_NOISE_BRAKE", "1") == "1"   # doc 290: no trading the day after a 3%+ close-to-close move (2016-26: Sharpe 1.25 -> 1.61, both halves)
try: EARLY = 0 if LIVE else int(os.environ.get("IG_NOISE_CLOSE_EARLY", "0") or 0)   # register S7 (1 Jan 2027): DEMO ONLY - close the end-of-day position this many minutes before the cash close (5 = on the bar ending 15:55 NY); ignored on live
except Exception: EARLY = 0
if EARLY not in (0, 5, 10): EARLY = 0
try: WAIT = 0 if LIVE else int(os.environ.get("IG_NOISE_EXIT_WAIT", "0") or 0)   # register 018 (2 Jan 2027): DEMO ONLY - when the band/TWAP stop triggers at a check, wait up to this many minutes for one 5-minute bar in the position's favour before closing (Zarattini & Pagani 2026); ignored on live
except Exception: WAIT = 0
if WAIT not in (0, 5, 10, 15): WAIT = 0


def utcnow(): return dt.datetime.now(dt.timezone.utc)


def close_minute(day):
    """NYSE close for that day in minutes after midnight NY: 960 normally, 780 on half days (shadow replay 29 Nov found 3 Jul 2025)."""
    try:
        import exchange_calendars as xc
        c = xc.get_calendar("XNYS"); d = pd.Timestamp(day)
        if not c.is_session(d): return None
        t = c.schedule.loc[d, "close"].tz_convert(TZ); return t.hour * 60 + t.minute
    except Exception: return 960
def log(*a): print(utcnow().strftime("%H:%M:%S"), "[noise]", *a, flush=True)


def cash_table(d5):
    """5-min bars (UTC index = bar START) -> per-session table of closes by end-minute, opens, last close."""
    lt = d5.index.tz_convert(TZ); start = lt.hour * 60 + lt.minute; end = start + 5
    days = np.array(lt.date); cm = {d: (close_minute(d) or 960) for d in set(days)}
    cash = (start >= 570) & (end <= np.array([cm[d] for d in days]))
    x = d5[cash].copy(); x["day"] = np.array(lt[cash].date); x["end"] = end[cash]
    C = x.pivot_table(index="day", columns="end", values="close", aggfunc="last")
    O = x[x.end == 575].groupby("day").open.first()
    last = x.groupby("day").close.last()
    return C, O, last, x


def decide(d5, end_minute, day, cur_side):
    """Pure decision at a decision time. d5: 5-min bars up to and including the bar ending at end_minute today.
    Returns (action, info) with action in {None, 'BUY', 'SELL', 'EXIT', 'REV_BUY', 'REV_SELL'}."""
    C, O, last, x = cash_table(d5)
    if day not in O.index: return None, "no 09:30 open today"
    prior = [dd for dd in C.index if dd < day]
    if len(prior) < 15: return None, f"only {len(prior)} prior sessions"
    hist = prior[-14:]
    if end_minute not in C.columns: return None, "no bar at this minute"
    mv = (C.loc[hist, end_minute] / O.reindex(hist) - 1).abs().dropna()
    if len(mv) < 10: return None, "too few history points"
    sig = float(mv.mean()); pc = float(last.loc[prior[-1]]); op = float(O.loc[day])
    try:                                                                    # checker 29 Nov: only compare consecutive NYSE sessions
        import exchange_calendars as xc
        consec = xc.get_calendar("XNYS").previous_session(pd.Timestamp(prior[-1])).date() == prior[-2]
    except Exception: consec = True
    if BRAKE and consec and abs(pc / float(last.loc[prior[-2]]) - 1) > 0.03: return None, "brake: yesterday's move was over 3% - sitting out today (doc 290)"
    today = x[x.day == day]; today = today[today.end <= end_minute]
    if not len(today) or today.end.iloc[-1] != end_minute: return None, "decision bar missing"
    cl = float(today.close.iloc[-1]); twap = float(((today.high + today.low + today.close) / 3).mean())
    ub = max(op, pc) * (1 + sig); lb = min(op, pc) * (1 - sig)
    s = 1 if cl > ub else -1 if cl < lb else 0
    info = dict(close=cl, ub=round(ub, 1), lb=round(lb, 1), twap=round(twap, 1), sigma=round(sig, 5))
    stopped = 0
    if cur_side > 0 and cl < max(ub, twap): stopped = 1
    if cur_side < 0 and cl > min(lb, twap): stopped = -1
    if stopped and s == -cur_side: return ("REV_SELL" if s < 0 else "REV_BUY"), info
    if stopped: return "EXIT", info
    if cur_side == 0 and s != 0: return ("BUY" if s > 0 else "SELL"), info
    return None, info


class NoiseEngine:
    def __init__(self, ig, ccy, dry, gov, range_engine, book, notional_fn, name="NQ"):
        if LIVE:   # doc 297 (DK 30 Nov 16:58 "Yes okay then"): live only once "noise" is in config/live_pot.json intraday engines and not paused
            import live_limits as L
            if "noise" not in [e.lower() for e in L.engines("intraday")]: raise SystemExit("noise engine: not in the live intraday engines (config/live_pot.json)")
            pz, why = L.paused("noise")
            if pz: raise SystemExit(f"noise engine paused on live: {why}")
        self.ig, self.ccy, self.dry, self.gov, self.eng, self.beq, self.notional_fn, self.name = ig, ccy, dry, gov, range_engine, book, notional_fn, name
        self.st = json.load(open(STATE)) if os.path.exists(STATE) else {}
        self.st.setdefault("pos", None)
        if name not in range_engine.mkt or name in range_engine.disabled: log("no", name, "bars from the range engine - engine idle"); self.ok = False
        else: self.ok = True; log("on", name, "- decisions 10:00..15:30 NY every 30 min, flat at 16:00")
        self.stale_check()

    def stale_check(self):
        p = self.st.get("pos")
        if not p: return
        now = utcnow().astimezone(dt.timezone.utc); ny = pd.Timestamp(now).tz_convert(TZ)
        if str(ny.date()) != p["day"] or ny.hour * 60 + ny.minute >= 960:
            log("position from", p["day"], "is past its 16:00 close - closing now"); self.close("stale (past cash close)")

    def on_bar5(self, epic, c):
        if not self.ok or self.eng.epic2name.get(epic) != self.name: return
        try:
            ts = pd.Timestamp(c["ts"]); ts = ts.tz_localize("UTC") if ts.tzinfo is None else ts
            ny = (ts + pd.Timedelta(minutes=5)).tz_convert(TZ); m = ny.hour * 60 + ny.minute; day = ny.date()
            if ny.weekday() >= 5: return
            cm = close_minute(day)
            if cm is None: return
            if EARLY and m == cm - EARLY and self.st.get("pos"): self.close(f"early close {EARLY} min before the cash close (demo test S7)"); return
            if m == cm and self.st.get("pos"): self.close("cash close"); return
            w = self.st.get("exit_wait")
            if w and (not WAIT or not self.st.get("pos") or m in DECIDE or w.get("day") != str(day)):   # stale wait: drop it (a decision minute re-decides from scratch)
                self.st.pop("exit_wait", None); self.save(); w = None
            if w:
                self.sync(); p = self.st.get("pos")
                if not p: self.st.pop("exit_wait", None); self.save(); return
                d5 = self.eng.bars5[self.name]; fav = len(d5) >= 2 and (float(d5.close.iloc[-1]) - float(d5.close.iloc[-2])) * p["side"] > 0
                w["left"] = int(w.get("left", 0)) - 1
                if fav or w["left"] <= 0 or m - int(w.get("m", m)) >= WAIT:   # checker 557: the wait also ends by the CLOCK (bars missed over a runner hand-over do not stretch it)
                    self.close("stop (band/TWAP) after exit wait" if fav else "stop (band/TWAP) exit wait expired")
                    if self.st.get("pos"): w["left"] = 0                      # checker 557: IG refused the close - keep the wait so the close is tried again on the next 5-minute bar
                    else: self.st.pop("exit_wait", None)
                self.save()
                return
            if m in DECIDE and m < cm: self.step(m, day)
        except Exception: log("step error:", traceback.format_exc())

    def step(self, m, day):
        p = self.st.get("pos"); cur = p["side"] if p else 0
        if p: self.sync()
        p = self.st.get("pos"); cur = p["side"] if p else 0
        act, info = decide(self.eng.bars5[self.name], m, day, cur)
        log(f"{m//60:02d}:{m%60:02d} NY", "pos", cur, "->", act, info)
        if act == "EXIT" and WAIT and p:   # demo test 018: hold the stopped position for one favourable 5-minute bar (at most WAIT minutes)
            self.st["exit_wait"] = {"left": WAIT // 5, "day": str(day), "m": m}; self.save(); log("stop triggered - exit wait", WAIT, "min (demo test 018)"); return
        if act in ("EXIT", "REV_BUY", "REV_SELL"): self.close("stop (band/TWAP)" if act == "EXIT" else "reverse")
        if act in ("BUY", "SELL", "REV_BUY", "REV_SELL"):
            if self.beq and not self.beq.day_ok(): log("skipped, book day stop"); return
            self.open(1 if act.endswith("BUY") else -1, info, day)

    def open(self, side, info, day):
        mk = self.eng.mkt[self.name]; px = info["close"]
        eq = self.beq.eq if self.beq else 500.0
        size = max(mk["min"], int(eq / px * 100) / 100)
        if self.beq: size = self.beq.cap(size, px, self.notional_fn() if self.notional_fn else 0.0, mk["min"])
        if size <= 0: log("skipped, 5x exposure cap"); return
        stop = px * (1 - side * DISASTER)
        if self.dry:
            self.st["pos"] = dict(deal_id="dry", side=side, px=px, sz=size, day=str(day), t=utcnow().isoformat(timespec="seconds"))
        else:
            r = self.ig.create_open_position(currency_code=self.ccy, direction="BUY" if side == 1 else "SELL", epic=mk["epic"], expiry=mk["expiry"],
                                             force_open=True, guaranteed_stop=False, level=None, limit_distance=None, limit_level=None,
                                             order_type="MARKET", quote_id=None, size=size, stop_distance=None, stop_level=round(stop, 1),
                                             trailing_stop=False, trailing_stop_increment=None)
            if r.get("dealStatus") != "ACCEPTED": log("order rejected:", r.get("reason")); return
            self.st["pos"] = dict(deal_id=r["dealId"], side=side, px=float(r["level"]), sz=size, day=str(day), t=utcnow().isoformat(timespec="seconds"))
        log(f"OPEN {'BUY' if side == 1 else 'SELL'} {size}/pt at ~{self.st['pos']['px']} (disaster stop {stop:.1f})"); self.save()

    def sync(self):
        p = self.st["pos"]
        if self.dry or p["deal_id"] == "dry": return
        try: ids = {x["position"]["dealId"] for x in self.ig.fetch_open_positions()["positions"]}
        except Exception as ex: log("sync:", ex); return
        if p["deal_id"] in ids: return
        lv = self.eng.exit_levels(self.name, [dict(deal_id=p["deal_id"], px=p["px"], sz=p["sz"])])
        self.book(lv.get(p["deal_id"], np.nan), "IG disaster stop")

    def close(self, how):
        p = self.st.get("pos")
        if not p: return
        px = np.nan
        if self.dry or p["deal_id"] == "dry":
            try: px = float(self.eng.bars5[self.name].close.iloc[-1])
            except Exception: pass
        else:
            try:
                r = self.ig.close_open_position(deal_id=p["deal_id"], direction="SELL" if p["side"] == 1 else "BUY", epic=None, expiry=None, level=None,
                                                order_type="MARKET", quote_id=None, size=p["sz"])
                px = float(r.get("level") or np.nan)
            except Exception as ex:
                log("close:", ex); self.sync(); return
        self.book(px, how)

    def book(self, px, how):
        p = self.st["pos"]; self.st["pos"] = None
        pts = p["side"] * (px - p["px"]) if np.isfinite(px) else np.nan; gbp = pts * p["sz"] if np.isfinite(pts) else np.nan
        hdr = not os.path.exists(TRADES)
        with open(TRADES, "a", newline="") as f:
            w = csv.writer(f)
            if hdr: w.writerow(["opened", "closed", "side", "entry", "exit", "size", "pts", "gbp", "how"])
            w.writerow([p["t"], utcnow().isoformat(timespec="seconds"), p["side"], p["px"], px, p["sz"], f"{pts:.1f}", f"{gbp:.2f}", how])
        if self.beq and np.isfinite(gbp): self.beq.add(gbp, "noise")
        log(f"CLOSED ({how}) {pts:+.1f} pts, {gbp:+.2f} {self.ccy}"); self.save()

    def end_of_job(self):
        p = self.st.get("pos")
        if p:
            ny = pd.Timestamp(utcnow()).tz_convert(TZ)
            if ny.hour * 60 + ny.minute >= 955: self.close("job end at the cash close")
            else: log("job ending before 16:00 NY - position kept for the next session (disaster stop on IG)")
        self.save()

    def save(self): json.dump(self.st, open(STATE, "w"), indent=1)
