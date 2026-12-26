"""Part 1: reproduce the headline numbers with my own simulator."""
from sim import *
B = Book("/tmp/c465_long.npz"); G = Book("/tmp/c465_ig.npz")
def line(lab, d, bk="long"):
    x = d[d.filled == 1]
    if bk == "long":
        st = stats(d, PER); I = x[x.t < np.datetime64("2026")]
        return f"{lab:34s} " + " | ".join(f"{k}: n {v[0]:4d} tot {v[1]:+6.0f}" for k, v in st.items()) + f" | worst month {worst_month(d):+5.0f} | t(20-25) {tstat(I.pts):+.2f} | filled {100*len(x)/d.attrs['nsig']:.0f}%"
    return f"{lab:34s} IG bars: n {len(x):4d} tot {x.pts.sum():+6.0f} | filled {100*len(x)/max(1,d.attrs['nsig']):.0f}%"
V = {"E0 live market": {}, "P1 pullback 0.25 ATR 30m": dict(pull=.25), "P2 pullback 0.5 ATR 30m": dict(pull=.5), "P3 pullback 1.0 ATR 30m": dict(pull=1.0), "P4 pullback 0.5 ATR 60m": dict(pull=.5, win=12),
     "D1 market 15 min later": dict(delay=3), "D2 market 30 min later": dict(delay=6)}
print("LONG HISTORY (Dukascopy bid bars)")
for k, kw in V.items(): print(line(k, B.run(**kw)), flush=True)
print("IG BARS")
for k, kw in V.items(): print(line(k, G.run(**kw), "ig"), flush=True)
print("SAME, target filled at the target price even when the bar opens beyond it (what the original's run() does)")
B.tgt_gap = False; G.tgt_gap = False
for k in ("E0 live market", "P1 pullback 0.25 ATR 30m", "P4 pullback 0.5 ATR 60m"): print(line(k, B.run(**V[k])), flush=True)
IG0 = np.datetime64("2026-11-18")
for k in ("E0 live market", "P1 pullback 0.25 ATR 30m"):
    d = G.run(**V[k]); d = d[d.t >= IG0]; print(f"{k:34s} IG bars 18Nov-24Dec: n {int(d.filled.sum())} tot {d[d.filled==1].pts.sum():+.0f}")
