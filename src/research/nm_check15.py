"""Register 023: noise momentum decision frequency (rules: runs/research/nm_check15/RULES.md)."""
import sys, os, math, numpy as np, pandas as pd, warnings; warnings.filterwarnings("ignore")
root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); sys.path[:0] = [os.path.join(root, "src", "engine"), os.path.join(root, "src", "engine", "strategies")]; os.chdir(root)
from core import Engine, Instrument, Order
from noise_momo import NoiseMomo, precompute
import retest_intraday as RI
class NMFreq(NoiseMomo):
    def __init__(self, P, E=30, S=30, **kw):
        super().__init__(P, stop="vwap", sizing="base", brake=True, **kw); self.E, self.S = E, S
    def on_bar(self, c):
        o, h, l, cl = c.bar(); tny = c.t.tz_convert("America/New_York"); m = tny.hour * 60 + tny.minute - 570 + c.e.bm - 1
        if self.o is None: self.o = o
        self.pv += (h + l + cl) / 3; self.v += 1.0
        if not self.ok or m < 29 or m >= 389 or m > 359 or c.last_bar_of_session: return
        ce = (m + 1) % self.E == 0; cs = (m + 1) % self.S == 0
        if not (ce or cs): return
        s = self.sig[m]; ub = max(self.o, self.pc) * (1 + self.vm * s); lb = min(self.o, self.pc) * (1 - self.vm * s)
        vwap = self.pv / self.v if self.v > 0 else cl; p = c.position; cur = p.side if p is not None else 0
        sig = (1 if cl > ub else -1 if cl < lb else 0) if ce else 0; stopped = 0
        if cur != 0 and cs:
            lvl = max(ub, vwap) if cur > 0 else min(lb, vwap)
            if (cur > 0 and cl < lvl) or (cur < 0 and cl > lvl): c.flatten("stop"); stopped, cur = cur, 0
        if sig != 0 and sig != cur and sig != stopped:
            if cur != 0: c.flatten("reverse")
            c.cancel_all(); c.place(Order(sig, "market", size=c.equity * self.lev / self.o, tag="NM"))
def main():
    x = pd.read_csv("data_alpaca/QQQ_1m.csv.gz", index_col=0); x.index = pd.to_datetime(x.index, utc=True, format="ISO8601"); P = precompute(x)
    x5 = x.resample("5min", label="left", closed="left").agg({"open": "first", "high": "max", "low": "min", "close": "last"}).dropna().assign(vol=1.0); rows = []
    for sp in (0.87, 1.74):
        inst = Instrument("QQQ", "XNYS", spread_bp=sp)
        for lab, E, S in (("B0 E30/S30 live", 30, 30), ("A E15/S15", 15, 15), ("B E15/S30", 15, 30), ("C E30/S15", 30, 15), ("D E10/S10", 10, 10), ("E E60/S60", 60, 60)):
            R = Engine(x5, inst, NMFreq(P, E=E, S=S), 100000, 4.0).run(); r = RI.daily_ret(R); T = R["trades"].copy(); T["ret"] = T.pnl / (T.entry * T["size"])
            mo = r.groupby(r.index.to_period("M")).sum(); e = (1 + r).cumprod(); dd = e / e.cummax() - 1
            def per(a, b):
                rr = r[(r.index >= a) & (r.index < b)]; return f"{rr.mean()*252*100:.2f}/{rr.mean()/rr.std()*math.sqrt(252):.2f}"
            rows.append(dict(spread=sp, variant=lab, trades=len(T), bp=round(T.ret.mean() * 1e4, 2), annual=round(r.mean() * 252 * 100, 2), sharpe=round(r.mean() / r.std() * math.sqrt(252), 2), worst_month=round(mo.min() * 100, 2),
                             maxdd=round(dd.min() * 100, 2), h1=per("2016-01-01", "2021-01-01"), h2=per("2021-01-01", "2027-01-01"), hold=per("2024-05-01", "2027-01-01"))); print(rows[-1], flush=True)
    pd.DataFrame(rows).to_csv("runs/research/nm_check15/results.csv", index=False)
if __name__ == "__main__": main()
