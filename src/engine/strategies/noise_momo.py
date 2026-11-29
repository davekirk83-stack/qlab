"""Zarattini, Aziz & Barbon (2024) "Beat the Market: An Effective Intraday Momentum Strategy for S&P500 ETF (SPY)".
Noise area: sigma(t, HH:MM) = mean over the last 14 days of |Close(HH:MM)/Open(09:30) - 1|.
  UB = max(Open_t, Close_t-1) x (1 + VM*sigma);  LB = min(Open_t, Close_t-1) x (1 - VM*sigma)
Decisions only at HH:00 / HH:30 from 10:00 (last 15:30): long if price > UB, short if < LB; reverse on the opposite side.
Stop (refined version): long exits if price < max(UB, VWAP); short exits if price > min(LB, VWAP) - checked at the same
semi-hourly times. Flat at the 16:00 close.
Size: shares = equity x min(4, 2% / sigma_daily_14) / Open (dynamic) - or equity x 1 / Open (base, 100%).
Published (May 2007 - Apr 2024): base 6.2%/yr Sharpe 0.61; band+VWAP 100% 9.7%/yr Sharpe 1.24 MDD 12%; dynamic 19.6%/yr Sharpe 1.33 MDD 25%.
Fills: decision on the HH:MM bar's close -> market order at the next 1-minute bar's open (engine rule)."""
import math, numpy as np, pandas as pd
from core import Order

def precompute(x):
    """x: 1-min bars (UTC) with open/high/low/close/vol. Returns per-day tables used by the strategy."""
    import exchange_calendars as xc
    sch = xc.get_calendar("XNYS").schedule.loc[str(x.index[0].date()):str(x.index[-1].date())]
    ts = x.index.values.astype("datetime64[ns]"); so = sch.open.values.astype("datetime64[ns]"); sc = sch.close.values.astype("datetime64[ns]")
    k = np.searchsorted(so, ts, side="right") - 1; kk = np.clip(k, 0, len(so) - 1)
    inside = (k >= 0) & (ts >= so[kk]) & (ts < sc[kk])                  # checker 29 Nov: half days end at 13:00, not 16:00
    ny = x.tz_convert("America/New_York"); r = ny[inside].copy()
    r["d"] = r.index.normalize().tz_localize(None); r["m"] = r.index.hour * 60 + r.index.minute - 570
    C = r.pivot_table(index="d", columns="m", values="close", aggfunc="last").reindex(columns=range(390)).ffill(axis=1)
    O = r.groupby("d").open.first(); Cl = r.groupby("d").close.last()          # last in-session print (half days: 12:59 bar)
    mov = (C.div(O, axis=0) - 1).abs(); sig = mov.rolling(14, min_periods=14).mean().shift(1)
    dret = Cl.pct_change(); dvol = dret.rolling(14, min_periods=14).std().shift(1)
    big = (Cl.pct_change().abs() > 0.03).shift(1).fillna(False)            # doc 290: yesterday's close-to-close move was over 3%
    return dict(sig=sig, prev_close=Cl.shift(1), dvol=dvol, big_move_yday=big)

class NoiseMomo:
    def __init__(self, P, vm=1.0, stop="vwap", sizing="dynamic", target_vol=0.02, max_lev=4.0, brake=False):
        self.P, self.vm, self.stopm, self.sizing, self.tv, self.ml, self.brake = P, vm, stop, sizing, target_vol, max_lev, brake
    def on_session_start(self, c):
        d = c.t.tz_convert("America/New_York").normalize().tz_localize(None)
        self.ok = d in self.P["sig"].index and not np.isnan(self.P["sig"].loc[d].iloc[30]) and not np.isnan(self.P["prev_close"].loc[d])
        if self.ok:
            self.sig = self.P["sig"].loc[d].values; self.pc = self.P["prev_close"].loc[d]; dv = self.P["dvol"].loc[d]
            self.lev = 1.0 if self.sizing == "base" else (min(self.ml, self.tv / dv) if dv and dv == dv and dv > 0 else 1.0)
        if self.ok and self.brake and bool(self.P["big_move_yday"].get(d, False)): self.ok = False   # doc 290 brake: sit out the day after a 3%+ move
        self.o = None; self.pv = 0.0; self.v = 0.0; self.want = 0
    def on_bar(self, c):
        o, h, l, cl = c.bar(); tny = c.t.tz_convert("America/New_York")
        m = tny.hour * 60 + tny.minute - 570 + c.e.bm - 1      # minute-of-day of this bar's CLOSE (works for 1-min and 5-min bars; checker fix)
        if self.o is None: self.o = o
        vol = c.e.b["vol"].values[c.i] if "vol" in c.e.b else 1.0
        self.pv += (h + l + cl) / 3 * vol; self.v += vol
        if not self.ok or m < 29 or (m + 1) % 30 != 0 or m >= 389 or c.last_bar_of_session: return     # decide on the bar ending at HH:00/HH:30 (10:00 .. 15:30)
        s = self.sig[m]; ub = max(self.o, self.pc) * (1 + self.vm * s); lb = min(self.o, self.pc) * (1 - self.vm * s)
        vwap = self.pv / self.v if self.v > 0 else cl
        p = c.position; cur = p.side if p is not None else 0
        sig = 1 if cl > ub else -1 if cl < lb else 0
        # exits for an open position
        stopped = 0
        if cur > 0:
            stop_lvl = max(ub, vwap) if self.stopm == "vwap" else lb
            if cl < stop_lvl: c.flatten("stop"); stopped, cur = 1, 0
        elif cur < 0:
            stop_lvl = min(lb, vwap) if self.stopm == "vwap" else ub
            if cl > stop_lvl: c.flatten("stop"); stopped, cur = -1, 0
        if sig != 0 and sig != cur and sig != stopped:                 # checker fix: no stop-and-rebuy on the same side
            if cur != 0: c.flatten("reverse")
            size = c.equity * self.lev / self.o
            c.cancel_all(); c.place(Order(sig, "market", size=size, tag="NM"))
