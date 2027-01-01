"""Part 1 extras: exact replica of the proposer's WF-C / WF-A, refit-day (phase) sensitivity, cost sensitivity, sides of the chosen cells."""
import sys; sys.dont_write_bytecode = True
import numpy as np, pandas as pd
from wf import *
for mk in ("QQQ", "SPY"):
    days, M, S, aux = load(mk, "ORB", 0.87e-4)
    T = walk(days, M, S, "ORB", "TOT", 126, minn=40, oos0=126); x = T.r * 1e4; y = T.day.dt.year
    print(f"{mk} replica of proposer WF-C (start session 126, min 40 trades): n {len(x)} {x.mean():+.2f}bp t {x.mean()/(x.std()/len(x)**.5):+.2f} years up {(x.groupby(y).sum()>0).sum()}/{y.nunique()}")
    T, ins = walk(days, M, S, "ORB", "TOTw", 126, weekday=True, detail=True, oos0=126); x = T.r * 1e4
    print(f"{mk} replica of proposer WF-A (per weekday): n {len(x)} {x.mean():+.2f}bp t {x.mean()/(x.std()/len(x)**.5):+.2f}; in-window {ins.mean()*1e4:+.1f}bp pf {pfac(ins):.2f} -> next pf {pfac(T.r):.2f}")
    for rule, win, wk in (("TOT", 126, False), ("TOTw", 126, True), ("TOT", 252, False), ("SWITCH", 252, False), ("PLAT", 252, False), ("GRIDSW", 126, False)):
        v = []; h = []
        for ph in range(10):
            T = walk(days, M, S, "ORB", rule, win, weekday=wk, phase=ph, oos0=262 - 10); T = T[T.day >= days[262]]; s = stat(T, days); v.append(s["bp"]); h.append((s["h1"] > 0) and (s["h2"] > 0))
        print(f"   {mk} ORB {rule:6s} w{win}: the 10 possible refit days (same out-of-sample days from session 262): mean {np.mean(v):+.2f}bp, lowest {min(v):+.2f}, highest {max(v):+.2f}; both halves positive in {sum(h)}/10")
    # sides
    T = walk(days, M, S, "ORB", "TOT", 252); x = T.r * 1e4
    sidecell = np.array([np.unravel_index(j, SHAPE["ORB"])[1] for j in T.cell]); rng = np.array([np.unravel_index(j, SHAPE["ORB"])[0] for j in T.cell])
    print(f"   {mk} ORB TOT w252 chosen cell type: long-only {np.mean(sidecell==0):.0%} of trades ({x[sidecell==0].mean():+.2f}bp), short-only {np.mean(sidecell==1):.0%} ({x[sidecell==1].mean() if (sidecell==1).any() else float('nan'):+.2f}bp), first-break {np.mean(sidecell==2):.0%} ({x[sidecell==2].mean():+.2f}bp)")
    print(f"      by trade direction: long n {np.sum(T.side==1)} {x[T.side==1].mean():+.2f}bp | short n {np.sum(T.side==-1)} {x[T.side==-1].mean():+.2f}bp; range 15/30/60m share {np.mean(rng==0):.0%}/{np.mean(rng==1):.0%}/{np.mean(rng==2):.0%}")
    # drift benchmark: long-only 30m ORB no target stop 2 (nearly buy the break and hold) and the plain open-to-close drift from 10:00
    dr = (aux[OOS0:, 2] / aux[OOS0:, 1] - 1) * 1e4; print(f"      drift: buy 10:00 sell the close every day {dr.mean():+.2f}bp before cost (t {dr.mean()/(dr.std()/len(dr)**.5):+.2f})")
    for si, nm in ((0, "long-only"), (1, "short-only"), (2, "first-break")):
        sub = M[OOS0:].reshape((-1,) + SHAPE["ORB"])[:, :, si]; print(f"      all {nm} cells, fixed: mean {np.nanmean(np.nanmean(sub.reshape(len(sub), -1), 0))*1e4:+.2f}bp a trade")
