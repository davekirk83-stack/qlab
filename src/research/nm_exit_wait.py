"""Register 018 / doc 556: noise momentum EXIT WAIT through the engine (rules: runs/research/nm_exit_wait/RULES.md)."""
import sys, os, math, numpy as np, pandas as pd, warnings; warnings.filterwarnings("ignore")
root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); sys.path[:0] = [os.path.join(root, "src", "engine"), os.path.join(root, "src", "engine", "strategies")]; os.chdir(root)
from core import Engine, Instrument, Order
from noise_momo import NoiseMomo, precompute
import retest_intraday as RI
class NMWait(NoiseMomo):
    def __init__(self, P, cap=0, **kw):
        super().__init__(P, stop="vwap", sizing="base", brake=True, **kw); self.cap = cap
    def on_session_start(self, c):
        super().on_session_start(c); self.wait = 0; self.prev_cl = None
    def on_bar(self, c):
        o, h, l, cl = c.bar(); tny = c.t.tz_convert("America/New_York"); m = tny.hour * 60 + tny.minute - 570 + c.e.bm - 1
        if self.o is None: self.o = o
        self.pv += (h + l + cl) / 3; self.v += 1.0
        p = c.position; cur = p.side if p is not None else 0; pc_ = self.prev_cl; self.prev_cl = cl
        if cur == 0: self.wait = 0
        elif self.wait > 0:
            self.wait -= 1
            if (pc_ is not None and (cl - pc_) * cur > 0) or self.wait == 0: c.flatten("stop"); self.wait = 0; cur = 0
        if not self.ok or m < 29 or (m + 1) % 30 != 0 or m >= 389 or c.last_bar_of_session: return
        s = self.sig[m]; ub = max(self.o, self.pc) * (1 + self.vm * s); lb = min(self.o, self.pc) * (1 - self.vm * s)
        vwap = self.pv / self.v if self.v > 0 else cl; sig = 1 if cl > ub else -1 if cl < lb else 0; stopped = 0
        if cur != 0:
            lvl = max(ub, vwap) if cur > 0 else min(lb, vwap)
            if (cur > 0 and cl < lvl) or (cur < 0 and cl > lvl):
                if self.cap and sig != -cur: self.wait = self.cap // 5; return          # wait for a bar in the position's favour
                c.flatten("stop"); stopped, cur = cur, 0
        if sig != 0 and sig != cur and sig != stopped:
            if cur != 0: c.flatten("reverse")
            c.cancel_all(); c.place(Order(sig, "market", size=c.equity * self.lev / self.o, tag="NM"))
def main():
    x = pd.read_csv("data_alpaca/QQQ_1m.csv.gz", index_col=0); x.index = pd.to_datetime(x.index, utc=True, format="ISO8601"); P = precompute(x)
    x5 = x.resample("5min", label="left", closed="left").agg({"open": "first", "high": "max", "low": "min", "close": "last"}).dropna().assign(vol=1.0)
    inst = Instrument("QQQ", "XNYS", spread_bp=0.87); rows = []; rets = {}
    for cap, lab in ((0, "B0 live rule"), (5, "W5"), (10, "W10"), (15, "W15")):
        R = Engine(x5, inst, NMWait(P, cap=cap), 100000, 4.0).run(); r = RI.daily_ret(R); T = R["trades"].copy(); rets[lab] = r
        T["ret"] = T.pnl / (T.entry * T["size"]); T["t"] = pd.to_datetime(T.exit_t).dt.tz_convert(None); mo = r.groupby(r.index.to_period("M")).sum(); e = (1 + r).cumprod(); dd = e / e.cummax() - 1
        def per(a, b):
            rr = r[(r.index >= a) & (r.index < b)]; return round(rr.mean() * 252 * 100, 2), round(rr.mean() / rr.std() * math.sqrt(252), 2)
        rows.append(dict(variant=lab, trades=len(T), win=round((T.ret > 0).mean(), 3), bp=round(T.ret.mean() * 1e4, 2), annual=round(r.mean() * 252 * 100, 2), sharpe=round(r.mean() / r.std() * math.sqrt(252), 2),
                         worst_month=round(mo.min() * 100, 2), maxdd=round(dd.min() * 100, 2), dd_end=str(dd.idxmin().date()), worst_day=round(r.min() * 100, 2), h1=per("2016-01-01", "2021-01-01"), h2=per("2021-01-01", "2027-01-01"), hold=per("2024-05-01", "2027-01-01")))
        print(rows[-1], flush=True)
    pd.DataFrame(rows).to_csv("runs/research/nm_exit_wait/results.csv", index=False)
    b = rets["B0 live rule"]
    for k in ("W5", "W10", "W15"):
        d = (rets[k] - b.reindex(rets[k].index).fillna(0)); yr = d.groupby(d.index.year).sum() * 100
        print(k, "minus live, by year %:", " ".join(f"{y}:{v:+.1f}" for y, v in yr.items()), "| years better", int((yr > 0).sum()), "of", len(yr), "| t of daily difference", round(d.mean() / d.std() * math.sqrt(len(d)), 2))
if __name__ == "__main__": main()
