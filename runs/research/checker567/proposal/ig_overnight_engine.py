"""
OVERNIGHT NASDAQ on IG US Tech 100 (doc 300). Backtest (QQQ 2016-Nov 2026, official open/close, IG 0.87bp + 1.9bp/night): +7.0%/yr,
Sharpe 1.03 (train 1.05 / hold-out 0.99), 98% of 12-month windows positive, max DD -11.7%; independent checker 30 Nov: confirmed.

Rule: on the 5-min bar ending 15:55 New York (5 min before the cash close; on half days 5 min before 13:00):
  BUY if flat, the price is above the 200-day mean of daily closes, and the next NYSE session is the next calendar day (no weekend,
  no pre-holiday night). SELL on the first bar of the next session (bar ending 09:35 NY). Size: 100% of book equity in notional
  (minimum stake at a small pot). A disaster stop 3% away sits on IG. Trades go in during IG's core hours (New York time), never out of hours.
Live: only once "overnight" is in config/live_pot.json intraday engines and not paused. State: <OUT>/overnight_state.json.
"""
import os, json, csv, datetime as dt, traceback
import numpy as np, pandas as pd
from ig_mode import OUT, LIVE

STATE = f"{OUT}/overnight_state.json"; TRADES = f"{OUT}/overnight_trades.csv"
TZ = "America/New_York"; DISASTER = 0.03


def utcnow(): return dt.datetime.now(dt.timezone.utc)
def log(*a): print(utcnow().strftime("%H:%M:%S"), "[overnight]", *a, flush=True)


def session_info(day):
    """(close minute NY or None if not a session, next session date)."""
    import exchange_calendars as xc
    c = xc.get_calendar("XNYS"); d = pd.Timestamp(day)
    if not c.is_session(d): return None, None
    t = c.schedule.loc[d, "close"].tz_convert(TZ)
    return t.hour * 60 + t.minute, c.next_session(d).date()


class OvernightEngine:
    def __init__(self, ig, ccy, dry, range_engine, book, notional_fn, daily_fn, name="NQ"):
        if LIVE:
            import live_limits as L
            if "overnight" not in [e.lower() for e in L.engines("intraday")]: raise SystemExit("overnight engine: not in the live intraday engines (config/live_pot.json)")
            pz, why = L.paused("overnight")
            if pz: raise SystemExit(f"overnight engine paused on live: {why}")
        self.ig, self.ccy, self.dry, self.eng, self.beq, self.notional_fn, self.daily_fn, self.name = ig, ccy, dry, range_engine, book, notional_fn, daily_fn, name
        self.st = json.load(open(STATE)) if os.path.exists(STATE) else {}
        self.st.setdefault("pos", None)
        self.ok = name in range_engine.mkt and name not in range_engine.disabled
        log("on" if self.ok else "idle (no bars)", name, "- buy 15:55 NY above the 200-day on weeknights, sell at the next open")

    def ma200(self):
        # 2 Dec: primary source = Yahoo ^NDX daily closes (US Tech 100 cash tracks the index level; the backtest used official closes).
        # IG daily history is the fallback - the demo account's weekly history allowance is often spent by the 5-min runner.
        try:
            import yfinance as yf
            y = yf.download("^NDX", period="2y", interval="1d", auto_adjust=False, progress=False)
            if isinstance(y.columns, pd.MultiIndex): y.columns = y.columns.get_level_values(0)
            c = y["Close"].dropna(); today = pd.Timestamp(utcnow()).tz_convert(TZ).date()
            c = c[[d.date() < today for d in pd.to_datetime(c.index)]]
            if len(c) >= 200: m = float(c.tail(200).mean()); log(f"200-day from Yahoo ^NDX: {m:.1f} (last close {c.index[-1].date()})"); return m
        except Exception as ex: log("Yahoo ^NDX daily:", str(ex)[:120])
        try:
            d = self.daily_fn(); c = d.close.astype(float)
            gap = pd.Series(c.index).diff().median()
            if not gap >= pd.Timedelta("20h"): log(f"daily history is not daily (median gap {gap}) - refusing to trade on it"); return None   # 1 Dec: 'DAY' fetched 1-min bars
            c = c[c.index.tz_convert(TZ).date < pd.Timestamp(utcnow()).tz_convert(TZ).date()]   # completed days only
            return float(c.tail(200).mean()) if len(c) >= 150 else None
        except Exception: log("daily history:", traceback.format_exc()); return None

    def on_bar5(self, epic, c):
        if self.eng.epic2name.get(epic) != self.name: return                               # checker 566 F1: self.ok gates ENTRIES only (below) - an open position must still be closed
        ts = pd.Timestamp(c["ts"]); ts = ts.tz_localize("UTC") if ts.tzinfo is None else ts
        ny = (ts + pd.Timedelta(minutes=5)).tz_convert(TZ); m = ny.hour * 60 + ny.minute; day = ny.date()
        if ny.weekday() >= 5: return
        cm, nxt = session_info(day)
        if cm is None: return
        p = self.st.get("pos")
        if p and p["day"] != str(day) and m >= 575: self.close("next open"); return          # first bar of a later session
        if self.ok and m == cm - 5 and not p:
            if (pd.Timestamp(nxt) - pd.Timestamp(day)).days != 1: log("no hold tonight: next session is not tomorrow (weekend/holiday)"); return
            px = float(c["close"]); ma = self.ma200()
            if ma is None: log("no hold tonight: no 200-day history"); return
            if px <= ma: log(f"no hold tonight: {px:.1f} is below the 200-day {ma:.1f}"); return
            if self.beq and not self.beq.day_ok(): log("skipped, book day stop"); return
            self.open(px, day, ma)

    def open(self, px, day, ma):
        mk = self.eng.mkt[self.name]; eq = self.beq.eq if self.beq else 500.0
        size = max(mk["min"], int(eq / px * 100) / 100)
        if self.beq: size = self.beq.cap(size, px, self.notional_fn() if self.notional_fn else 0.0, mk["min"])
        if size <= 0: log("skipped, 5x exposure cap"); return
        stop = px * (1 - DISASTER)
        if self.dry: self.st["pos"] = dict(deal_id="dry", px=px, sz=size, day=str(day), t=utcnow().isoformat(timespec="seconds"))
        else:
            r = self.ig.create_open_position(currency_code=self.ccy, direction="BUY", epic=mk["epic"], expiry=mk["expiry"], force_open=True, guaranteed_stop=False,
                                             level=None, limit_distance=None, limit_level=None, order_type="MARKET", quote_id=None, size=size, stop_distance=None,
                                             stop_level=round(stop, 1), trailing_stop=False, trailing_stop_increment=None)
            if r.get("dealStatus") != "ACCEPTED": log("order rejected:", r.get("reason")); return
            self.st["pos"] = dict(deal_id=r["dealId"], px=float(r["level"]), sz=size, day=str(day), t=utcnow().isoformat(timespec="seconds"))
        log(f"OPEN BUY {size}/pt at ~{self.st['pos']['px']} (200-day {ma:.1f}, disaster stop {stop:.1f})"); self.save()

    def close(self, how):
        p = self.st.get("pos"); px = np.nan
        if not p: return
        if self.dry or p["deal_id"] == "dry":
            try: px = float(self.eng.bars5[self.name].close.iloc[-1])
            except Exception: pass
        else:
            try:
                ids = {x["position"]["dealId"] for x in self.ig.fetch_open_positions()["positions"]}
                if p["deal_id"] not in ids:
                    lv = self.eng.exit_levels(self.name, [dict(deal_id=p["deal_id"], px=p["px"], sz=p["sz"])]); px = lv.get(p["deal_id"], np.nan); how = "IG disaster stop"
                else:
                    r = self.ig.close_open_position(deal_id=p["deal_id"], direction="SELL", epic=None, expiry=None, level=None, order_type="MARKET", quote_id=None, size=p["sz"])
                    if r.get("dealStatus") != "ACCEPTED": log("close not accepted by IG - position kept, trying again on the next bar:", r.get("reason")); return   # checker 566 F2
                    px = float(r.get("level") or np.nan)
            except Exception as ex: log("close:", ex); return
        self.st["pos"] = None; pts = px - p["px"] if np.isfinite(px) else np.nan; gbp = pts * p["sz"] if np.isfinite(pts) else np.nan
        hdr = not os.path.exists(TRADES)
        with open(TRADES, "a", newline="") as f:
            w = csv.writer(f)
            if hdr: w.writerow(["opened", "closed", "entry", "exit", "size", "pts", "gbp", "how"])
            w.writerow([p["t"], utcnow().isoformat(timespec="seconds"), p["px"], px, p["sz"], f"{pts:.1f}", f"{gbp:.2f}", how])
        if self.beq and np.isfinite(gbp): self.beq.add(gbp, "overnight")
        log(f"CLOSED ({how}) {pts:+.1f} pts, {gbp:+.2f} {self.ccy}"); self.save()

    def save(self): json.dump(self.st, open(STATE, "w"), indent=1)
