"""Doc 399 follow-up (22 Dec): the 4-hour range rule on AUD/CAD and NZD/CAD re-costed with IG's rollover spread AS MEASURED on 21 Dec 2026
(scan, quotes every 2-4 minutes 21:09-00:14 UTC). Rule, data and everything else unchanged from quiet_cross_recost.py; only the spread profile differs.
MEASURED (points): AUD/CAD normal 1.5; 4.0 from 16:40 New York; 9-18.5 from 16:50 to 18:00 (18.5 used throughout); 6.2 then 4.0 from 18:00 to 18:45; 1.5 after.
                   NZD/CAD normal 3.5; 7.1-12.0 from 16:50 to 18:00 (12.0 used); 6.0 from 18:00 to 18:10; 3.5 after.
One night's reading, so a second version doubles every rollover figure. PASS as doc 399: net positive, majority of years positive."""
import sys, glob, numpy as np, pandas as pd
sys.path.insert(0, "src/research"); import quiet_cross as Q, quiet_cross_recost as R
PROF = {"AUDCAD": [(16 * 60 + 40, 16 * 60 + 50, 4.0), (16 * 60 + 50, 18 * 60, 18.5), (18 * 60, 18 * 60 + 45, 5.0)], "NZDCAD": [(16 * 60 + 50, 18 * 60, 12.0), (18 * 60, 18 * 60 + 10, 6.0)]}
def load(p, k):
    d = R.load(p, 1, 1.0); ny = d.index.tz_convert("America/New_York"); mins = ny.hour * 60 + ny.minute; sp = np.full(len(d), R.SP[p])
    for a, b, v in PROF[p]: sp = np.where((mins >= a) & (mins < b), R.SP[p] + k * (v - R.SP[p]), sp)
    half = sp * 0.0001 / 2
    for f in "ohlc": d["b" + f] = d["m" + f] - half; d["a" + f] = d["m" + f] + half
    return d
if __name__ != "__main__": sys.exit if False else None
out = []
for k in ((1.0, 2.0) if __name__ == "__main__" else ()):
    Q.FINM = Q.FIN; rows = []
    for p in PROF:
        q = Q.bars(load(p, k))
        for name, f in (("D1", False), ("D1F", True)): rows += [(name, p, t, r, w, nn) for t, r, w, nn in Q.sim(q, f)]
    T = pd.DataFrame(rows, columns=["test", "pair", "t", "r", "why", "nights"])
    for name in ("D1", "D1F"):
        for p in PROF:
            x = T[(T.test == name) & (T.pair == p)]; xm = x.groupby(x.t.dt.to_period("M")).r.sum(); xe = x.sort_values("t").r.cumsum(); yr = x.groupby(x.t.dt.year).r.sum()
            out.append(f"rollover as measured x{k:.0f} | {name} {p}: n {len(x)} total {100*x.r.sum():+.1f}% mean {1e4*x.r.mean():+.1f}bp t {xm.mean()/xm.std()*np.sqrt(len(xm)):+.2f} worst stretch {100*(xe-xe.cummax()).min():+.1f}% years + {int((yr>0).sum())}/{len(yr)} | exits {x.why.value_counts().to_dict()}")
if __name__ == "__main__": print("\n".join(out)); open("runs/research/quiet_cross_recost_measured.txt", "w").write("\n".join(out))
