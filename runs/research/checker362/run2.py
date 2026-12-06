import pickle, numpy as np, pandas as pd, time, math
from sim import *
pd.set_option("display.width", 250)
def row(lab, T, r):
    f = full(T, r); a = f["all"]; return dict(run=lab, trades=a["trades"], win=a["win"], bp=a["bp"], ann=a["ann"], sharpe=a["sharpe"], worst_mo=a["worst_mo"], maxdd=a["maxdd"],
        h1=f["2016-20"]["ann"], h1_sh=f["2016-20"]["sharpe"], h2=f["2021-26"]["ann"], h2_sh=f["2021-26"]["sharpe"], ho=f["May24+"]["ann"], ho_sh=f["May24+"]["sharpe"], ho_dd=f["May24+"]["maxdd"])
E = dict(path="5m", engine_lag=True)   # engine emulation (the claimed test)
M = dict(path="1m", order="olhc")      # 1-minute real-time path
print("=== ITEM 3: trades that differ between orderings (1m)")
Ts = {od: pickle.load(open(OUT + f"own_T_A1_{od}.pkl", "rb")) for od in ("adv", "fav", "olhc")}; Ts["eng5"] = pickle.load(open(OUT + "own_T_A1_5m.pkl", "rb"))
def keyset(T): return set(zip(T.day, T.side, T.entry.round(6), T.exit.round(6)))
for a, b in (("adv", "fav"), ("adv", "olhc"), ("fav", "olhc")):
    ka, kb = keyset(Ts[a]), keyset(Ts[b]); da = set(d for d, *_ in ka - kb) | set(d for d, *_ in kb - ka)
    print(a, "vs", b, ": trades only in", a, len(ka - kb), "| only in", b, len(kb - ka), "| days affected", len(da))
print("=== ITEM 4: costs")
rows = []
for sp in (0.87, 1.74):
    T, r = sim("live", spread_bp=sp); rows.append(row(f"B0 spread {sp}", T, r))
    for lab, kw in (("A1 eng5", E), ("A1 1m-olhc", M), ("A1 1m-adv", dict(path="1m", order="adv")), ("A1 1m-fav", dict(path="1m", order="fav"))):
        for sl in (0.0, 1.0):
            T, r = sim("ad", spread_bp=sp, stop_slip_bp=sl, **kw); rows.append(row(f"{lab} spread {sp} stopslip {sl}", T, r))
print(pd.DataFrame(rows).to_string(index=False))
print("=== ITEM 5: robustness grid")
for nm, kw in (("eng5", E), ("1m-olhc", M)):
    rows = []
    for Rm in (2.0, 2.5, 2.9, 3.5, 4.0): T, r = sim("ad", R=Rm, **kw); rows.append(row(f"{nm} stop {Rm} arm .94 trail .55", T, r))
    for am in (0.6, 0.94, 1.3):
        for tm in (0.35, 0.55, 0.75): T, r = sim("ad", R=2.9, arm=am, trail=tm, **kw); rows.append(row(f"{nm} stop 2.9 arm {am} trail {tm}", T, r))
    for Rm in (1.0, 1.5, 5.0, 8.0): T, r = sim("ad", R=Rm, **kw); rows.append(row(f"{nm} EXTRA stop {Rm}", T, r))
    T, r = sim("ad", R=2.9, arm=1e9, **kw); rows.append(row(f"{nm} EXTRA hard stop only, no trail", T, r))
    T, r = sim("ad", R=1e6, **kw); rows.append(row(f"{nm} EXTRA no stop at all (time-only V1)", T, r))
    print(pd.DataFrame(rows).to_string(index=False))
