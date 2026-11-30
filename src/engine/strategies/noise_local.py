"""Doc 298: noise momentum in each market's OWN cash session (the paper's mechanism is tied to the session open/close), generalised from
noise_momo.py: minute index counted from the local session open; decisions every 30 min from open+30 to close-30; flat at the close."""
import numpy as np, pandas as pd, exchange_calendars as xc
from noise_momo import NoiseMomo
def precompute_local(x, cal):
    sch = xc.get_calendar(cal).schedule.loc[str(x.index[0].date()):str(x.index[-1].date())]
    ts = x.index.values.astype("datetime64[ns]"); so = sch.open.values.astype("datetime64[ns]"); sc = sch.close.values.astype("datetime64[ns]")
    k = np.searchsorted(so, ts, side="right") - 1; kk = np.clip(k, 0, len(so) - 1); inside = (k >= 0) & (ts >= so[kk]) & (ts < sc[kk])
    L = int(((sch.close - sch.open).dt.total_seconds() // 60).max())
    r = x[inside].copy(); r["d"] = pd.DatetimeIndex(sch.index.values[kk[inside]]); r["m"] = ((ts[inside] - so[kk[inside]]) / np.timedelta64(1, "m")).astype(int)
    C = r.pivot_table(index="d", columns="m", values="close", aggfunc="last").reindex(columns=range(L)).ffill(axis=1)
    O = r.groupby("d").open.first(); Cl = r.groupby("d").close.last()
    sig = (C.div(O, axis=0) - 1).abs().rolling(14, min_periods=14).mean().shift(1)
    big = (Cl.pct_change().abs() > 0.03).shift(1).fillna(False)
    opens = pd.Series(sch.open.values, index=sch.index)
    return dict(sig=sig, prev_close=Cl.shift(1), dvol=Cl.pct_change().rolling(14).std().shift(1), big_move_yday=big, opens=opens, L=L)
class NoiseLocal(NoiseMomo):
    def on_session_start(self, c):
        d = pd.Timestamp(c.t.date()) if c.t.tzinfo is None else None
        so = self.P["opens"]; i = so.index.searchsorted(pd.Timestamp(c.t.tz_convert("UTC").tz_localize(None)).normalize(), side="right") - 1
        d = so.index[max(i, 0)]
        if pd.Timestamp(so.iloc[max(i, 0)]).tz_localize("UTC") if pd.Timestamp(so.iloc[max(i, 0)]).tzinfo is None else False: pass
        self.d0 = d; self.t0 = pd.Timestamp(so.loc[d]); self.t0 = self.t0.tz_localize("UTC") if self.t0.tzinfo is None else self.t0
        self.ok = d in self.P["sig"].index and not np.isnan(self.P["sig"].loc[d].iloc[30]) and not np.isnan(self.P["prev_close"].loc[d])
        if self.ok: self.sig = self.P["sig"].loc[d].values; self.pc = self.P["prev_close"].loc[d]; self.lev = 1.0
        if self.ok and self.brake and bool(self.P["big_move_yday"].get(d, False)): self.ok = False
        self.o = None; self.pv = 0.0; self.v = 0.0
    def on_bar(self, c):
        o, h, l, cl = c.bar(); m = int((c.t - self.t0).total_seconds() // 60) + c.e.bm - 1
        if self.o is None: self.o = o
        self.pv += (h + l + cl) / 3; self.v += 1
        if not self.ok or m < 29 or (m + 1) % 30 != 0 or m >= len(self.sig) - 1 or c.last_bar_of_session: return
        s = self.sig[m]
        if np.isnan(s): return
        ub = max(self.o, self.pc) * (1 + self.vm * s); lb = min(self.o, self.pc) * (1 - self.vm * s); vwap = self.pv / self.v
        p = c.position; cur = p.side if p is not None else 0; sig = 1 if cl > ub else -1 if cl < lb else 0; stopped = 0
        if cur > 0 and cl < max(ub, vwap): c.flatten("stop"); stopped, cur = 1, 0
        elif cur < 0 and cl > min(lb, vwap): c.flatten("stop"); stopped, cur = -1, 0
        if sig != 0 and sig != cur and sig != stopped:
            if cur != 0: c.flatten("reverse")
            from core import Order
            c.cancel_all(); c.place(Order(sig, "market", size=c.equity / self.o, tag="NML"))
