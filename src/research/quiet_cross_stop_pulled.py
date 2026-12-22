"""Doc 399 follow-up 2 (22 Dec): does pulling the resting stop through IG's rollover recover what the rollover costs?
Same rule/data as quiet_cross_recost_measured.py. VARIANT: the stop (and limit) are not resting from 16:40 to 18:00 New York (taken off at 16:35, put back
at 18:00), so the widened spread in that window cannot trigger them; a real move through the stop in that window is taken at the first price after 18:00
(approximated by judging the window on IG's normal spread - slightly generous if price gaps while the stop is off). 18:00-18:45 keeps the measured wider
spread, so the 18:15 entries and any stop in that stretch still pay it. Compare with 'as measured' (stop resting throughout): AUD/CAD quiet-state +24.6%,
plain +20.6%; NZD/CAD +5.1% / +10.7%. BETTER = higher total on both versions of AUD/CAD without a deeper worst stretch."""
import sys, numpy as np, pandas as pd
sys.path.insert(0, "src/research"); import quiet_cross as Q, quiet_cross_recost as R, quiet_cross_recost_measured as M
M.PROF = {"AUDCAD": [(18 * 60, 18 * 60 + 45, 5.0)], "NZDCAD": [(18 * 60, 18 * 60 + 10, 6.0)]}
out = []; Q.FINM = Q.FIN
for p in M.PROF:
    q = Q.bars(M.load(p, 1.0))
    for name, f in (("D1", False), ("D1F", True)):
        x = pd.DataFrame(Q.sim(q, f), columns=["t", "r", "why", "nights"]); xm = x.groupby(x.t.dt.to_period("M")).r.sum(); xe = x.sort_values("t").r.cumsum(); yr = x.groupby(x.t.dt.year).r.sum()
        out.append(f"stop pulled through rollover | {name} {p}: n {len(x)} total {100*x.r.sum():+.1f}% mean {1e4*x.r.mean():+.1f}bp t {xm.mean()/xm.std()*np.sqrt(len(xm)):+.2f} worst stretch {100*(xe-xe.cummax()).min():+.1f}% years + {int((yr>0).sum())}/{len(yr)} | exits {x.why.value_counts().to_dict()}")
print("\n".join(out)); open("runs/research/quiet_cross_stop_pulled.txt", "w").write("\n".join(out))
