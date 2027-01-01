import sys; sys.dont_write_bytecode = True
import numpy as np, pandas as pd, pickle
from wf import *
cost = float(sys.argv[1]) * 1e-4; mks = sys.argv[2].split(","); tag = sys.argv[3]; ALL = {}
for mk in mks:
    for fam in ("ORB", "RET", "ENG"):
        days, M, S, aux = load(mk, fam, cost); a = np.nanmean(M[OOS0:], 0) * 1e4; tt = np.nansum(M[OOS0:], 0)
        print(f"\n===== {mk} {fam}: {len(days)} sessions, {M.shape[1]} cells, out-of-sample from {days[OOS0].date()}, cost {cost*1e4:.2f}bp a side")
        print(f"  fixed cells over the out-of-sample period: mean {np.nanmean(a):+.2f}bp, positive {np.mean(tt>0):.0%}, best in hindsight {a[np.argmax(tt)]:+.2f}bp, worst {a[np.argmin(tt)]:+.2f}bp")
        for rule in ("PLAIN", "GRID"):
            T = walk(days, M, S, fam, rule, 126); ALL[(mk, fam, rule, 0)] = T; print(f"  {rule:8s}       {fmt(stat(T, days))}")
        for win in (63, 126, 252):
            for rule in ("TOT", "PF", "T", "PLAT", "SHR", "SWITCH", "TOP10", "GRIDSW"):
                T = walk(days, M, S, fam, rule, win); ALL[(mk, fam, rule, win)] = T; s = stat(T, days)
                flag = "  <-- both halves +" if s["n"] >= 30 and s["h1"] > 0 and s["h2"] > 0 else ""
                print(f"  {rule:8s} w{win:3d}  {fmt(s)}{flag}")
        for rule in ("TOTw", "PFw"):
            T, ins = walk(days, M, S, fam, rule, 126, weekday=True, detail=True); ALL[(mk, fam, rule, 126)] = T
            print(f"  {rule:8s} w126  {fmt(stat(T, days))}   in-window: {ins.mean()*1e4:+.1f}bp pf {pfac(ins):.2f} won {np.mean(ins>0):.0%} -> next 10 sessions pf {pfac(T.r):.2f}")
        T, ins = walk(days, M, S, fam, "TOT", 126, detail=True); print(f"  TOT w126 in-window: {ins.mean()*1e4:+.1f}bp pf {pfac(ins):.2f} won {np.mean(ins>0):.0%} -> next 10 sessions {T.r.mean()*1e4:+.2f}bp pf {pfac(T.r):.2f}")
        T = ALL[(mk, fam, "TOT", 126)]; print("  TOT w126 by year: " + " | ".join(f"{y} {v:+.1f}" for y, v in stat(T, days)["yr"].items()))
pickle.dump(ALL, open(HERE + f"wf_{tag}.pkl", "wb"))
