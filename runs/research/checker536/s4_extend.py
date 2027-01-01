"""Part 2c/2d: every variant that was positive after cost in both halves on QQQ (at 0.87bp a side), taken UNCHANGED to SPY and the Dukascopy indices (local cash opens),
refit-day sensitivity, overlap with a noise-momentum proxy, and the detail for the three best lines."""
import sys; sys.dont_write_bytecode = True
import numpy as np, pandas as pd
from wf import *
C = 0.87e-4
CAND = [("ORB", "PF", 63, False), ("ORB", "TOT", 252, False), ("ORB", "PLAT", 252, False), ("ORB", "SWITCH", 252, False), ("ENG", "PF", 63, False), ("ENG", "PF", 126, False),
        ("ENG", "PF", 252, False), ("ENG", "T", 252, False), ("ENG", "PLAT", 252, False), ("ENG", "TOTw", 126, True)]
MK = ["QQQ", "SPY", "USATECHIDXUSD", "USA500IDXUSD", "USA30IDXUSD", "DEUIDXEUR", "GBRIDXGBP"]
D = {(mk, fam): load(mk, fam, C) for mk in MK for fam in ("ORB", "ENG")}
print("A. CANDIDATES UNCHANGED ON OTHER MARKETS (bp a trade after 0.87bp a side; t; halves). Dukascopy series start 2020, out-of-sample 2021-26.")
pooled = {}
for fam, rule, win, wk in CAND:
    print(f" {fam} {rule} w{win}")
    for mk in MK:
        days, M, S, aux = D[(mk, fam)]; T = walk(days, M, S, fam, rule, win, weekday=wk); s = stat(T, days); print(f"    {mk:14s} {fmt(s)}")
        if mk not in ("QQQ", "USATECHIDXUSD"): pooled.setdefault((fam, rule, win), []).append(T.assign(mk=mk))
        if mk == "QQQ":
            T2 = T[T.day >= "2021-01-01"]; x = T2.r * 1e4; print(f"    {'QQQ 2021-26':14s} n {len(x)} {x.mean():+.2f}bp t {x.mean()/(x.std()/len(x)**.5):+.2f}   (same years as the Dukascopy rows)")
    P = pd.concat(pooled[(fam, rule, win)]); dm = P.groupby("day").r.mean() * 1e4
    print(f"    five other markets pooled, one number a day: n days {len(dm)} {dm.mean():+.2f}bp t {dm.mean()/(dm.std()/len(dm)**.5):+.2f}; markets positive {sum(g.r.mean()>0 for _, g in P.groupby('mk'))}/5")
print("\nB. REFIT-DAY SENSITIVITY ON QQQ (10 possible refit days, same out-of-sample days) and a 504-session window (added AFTER seeing that longer windows did better: not pre-fixed)")
for fam, rule, win, wk in CAND:
    days, M, S, aux = D[("QQQ", fam)]; v = []; h = []
    for ph in range(10):
        T = walk(days, M, S, fam, rule, win, weekday=wk, phase=ph, oos0=252); T = T[T.day >= days[262]]; s = stat(T, days); v.append(s["bp"]); h.append(s["h1"] > 0 and s["h2"] > 0)
    print(f" {fam} {rule:6s} w{win}: mean {np.mean(v):+.2f}bp, lowest {min(v):+.2f}, highest {max(v):+.2f}, both halves positive {sum(h)}/10")
for mk in ("QQQ", "SPY"):
    for fam, rule in (("ORB", "TOT"), ("ORB", "SWITCH"), ("ORB", "GRIDSW"), ("ENG", "T"), ("ENG", "PF")):
        days, M, S, aux = D[(mk, fam)]
        for win in (252, 504):
            T = walk(days, M, S, fam, rule, win, oos0=504); x = T.r * 1e4; mid = days[504 + (len(days) - 504) // 2]; hh = T.day < mid
            print(f" {mk} {fam} {rule:6s} w{win} from session 504 ({days[504].date()}): n {len(x)} {x.mean():+.2f}bp t {x.mean()/(x.std()/len(x)**.5):+.2f} halves {x[hh].mean():+.2f} / {x[~hh].mean():+.2f}")
# ---- noise momentum proxy on QQQ
days, M, S, aux = D[("QQQ", "ORB")]; mv = aux[:, 1] / aux[:, 0] - 1; am = pd.Series(np.abs(mv)).rolling(14).mean().shift(1).values
nms = np.where(np.abs(mv) > am, np.sign(mv), 0); nmr = nms * (aux[:, 2] / aux[:, 1] - 1) - 2 * C * (nms != 0); NM = pd.DataFrame(dict(day=days, ns=nms, nr=nmr)).iloc[OOS0:]
x = NM.nr[NM.ns != 0] * 1e4; print(f"\nC. NOISE-MOMENTUM PROXY on QQQ (10:00 move beyond its 14-day average size, hold to close): n {len(x)} ({len(x)/9.9:.0f}/yr) {x.mean():+.2f}bp t {x.mean()/(x.std()/len(x)**.5):+.2f}")
z = np.load(HERE + "cells_QQQ.npz"); wORB, wENG = z["wORB"], z["wENG"]
BEST = [("ORB", "TOT", 252), ("ORB", "SWITCH", 252), ("ENG", "T", 252)]
for fam, rule, win in BEST:
    days, M, S, aux = D[("QQQ", fam)]; T = walk(days, M, S, fam, rule, win); J = T.merge(NM, on="day"); x = J.r * 1e4
    same = (J.ns != 0) & (J.ns == J.side); opp = (J.ns != 0) & (J.ns == -J.side); no = J.ns == 0
    print(f"\n {fam} {rule} w{win} on QQQ: {fmt(stat(T, days))}")
    print(f"   noise momentum also trades on {np.mean(J.ns != 0):.0%} of its days; same direction {same.mean():.0%}, opposite {opp.mean():.0%}, no noise-momentum trade {no.mean():.0%}")
    print(f"   its result when noise momentum is in the same direction: {x[same].mean():+.2f}bp (n {same.sum()}); opposite: {x[opp].mean():+.2f}bp (n {opp.sum()}); NO noise-momentum trade: {x[no].mean():+.2f}bp (n {no.sum()}, t {x[no].mean()/(x[no].std()/no.sum()**.5):+.2f})")
    a = NM.set_index("day").nr * 1e4; b = T.set_index("day").r.reindex(a.index).fillna(0) * 1e4; sh = lambda q: q.mean() / q.std() * 252 ** .5
    print(f"   daily correlation with noise momentum {np.corrcoef(a, b)[0,1]:+.2f}; daily Sharpe: noise momentum {sh(a):.2f}, this line {sh(b):.2f}, both added {sh(a+b):.2f}")
    s = stat(T, days); print("   by year: " + " | ".join(f"{y} {v:+.1f}" for y, v in s["yr"].items()))
    print(f"   long trades n {np.sum(T.side==1)} {T.r[T.side==1].mean()*1e4:+.2f}bp | short trades n {np.sum(T.side==-1)} {T.r[T.side==-1].mean()*1e4:+.2f}bp")
    # stop distance of the chosen cells
    idx = np.searchsorted(days.values, T.day.values); sh4 = SHAPE[fam]; u = np.array([np.unravel_index(j, sh4) for j in T.cell])
    if fam == "ORB": w = wORB[idx, u[:, 0]]; slm = np.array([.25, .5, .75, 1, 1.5, 2])[u[:, 3]]
    else: w = wENG[idx, u[:, 0], u[:, 1]]; slm = np.array([.5, 1, 1.5, 2])[u[:, 3]]
    sd = w * slm * 1e4; print(f"   stop distance of the trades taken: median {np.nanmedian(sd):.0f}bp of price, mean {np.nanmean(sd):.0f}bp, 90th pct {np.nanpercentile(sd, 90):.0f}bp; worst single trade {T.r.min()*1e4:+.0f}bp; worst year total {pd.Series(T.r.values*1e4).groupby(T.day.dt.year.values).sum().min():+.0f}bp")
    lev = 25000; pts = s["bp"] * s["py"] * lev / 1e4; st = 8 / (np.nanmedian(sd) / 1e4 * lev)
    print(f"   pounds: {s['bp']:+.2f}bp x {s['py']:.0f} trades = {s['bp']*s['py']:+.0f}bp a year = {pts:+.0f} index points at 25,000; at 0.01 a point = GBP {pts*.01:+.2f} a year; 2% of GBP 400 = GBP 8 over a median stop of {np.nanmedian(sd)/1e4*lev:.0f} points = {st:.3f} a point -> {'GBP %.2f a year at %.2f a point' % (pts*max(round(st - .005, 2), 0), max(round(st - .005, 2), 0)) if st >= .01 else 'below the 0.01 minimum'}")
    cells = pd.Series([str(tuple(int(q) for q in r)) for r in u]).value_counts(); print(f"   distinct cells used {len(cells)}; most used {cells.index[0]} on {cells.iloc[0]/len(u):.0%} of trades; last cell in use {tuple(int(q) for q in u[-1])}")
    T.to_csv(HERE + f"trades_QQQ_{fam}_{rule}_w{win}.csv", index=False)
