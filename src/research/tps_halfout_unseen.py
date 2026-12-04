"""Doc 324 - TPS with a staggered exit AND the ladder continuing (the checker's finding in doc 323), tested on markets nobody has looked at.
The six live markets were already seen by the checker, so they cannot give a fair verdict. UNSEEN markets (never used for this question): CAC 40, Euro Stoxx 50,
ASX 200, Hang Seng, IBEX 35, SMI, AEX, TSX, KOSPI (Yahoo daily, pulled 4 Dec) + Russell 2000 and Nikkei 225 (data_daily, never used here). 2001-Dec 2026.
Simulator: src/research/dipsim_clean.py (the independent checker's clean one). Rules as live TPS: close > 200-day, RSI(2) < 25 two closes running -> rung 1/10;
rungs 2/10, 3/10, 4/10 on lower final closes; out at RSI(2) > 70, 30 days, or 15% under the average entry; no new ladder while the US 500 is under its 200-day;
decisions on the final close, trades at the next open; 0.5bp per unit per fill, funding 1.9bp/night.
  A = as traded.   L = half of what is held is sold at the next open after the first up close; the ladder keeps building on later lower closes.
PASS (fixed now), on the equal-weight portfolio of the 11 unseen markets, whole period: Sharpe L >= A + 0.05 AND L's worst drawdown not deeper than A's AND
L scaled to A's volatility earns more per year AND L's Sharpe is higher on >= 7 of 11 markets. Else FAIL. (Also shown: the frozen-ladder version C, for reference.)"""
import sys, numpy as np, pandas as pd
sys.path.insert(0, "src/research"); import dipsim_clean as m
U = ["CAC", "STOXX50", "ASX", "HSI", "IBEX", "SMI", "AEX", "TSX", "KOSPI", "RUT", "N225"]
spx = m.load("SPX"); su = spx.close > spx.ma; P = {}
for mode in "ACL":
    P[mode] = pd.DataFrame({u: m.sim(d := m.load(u), "TPS", mode, su.reindex(d.index, method="ffill").fillna(False).values) for u in U}).fillna(0.0)
    P[mode] = P[mode][P[mode].index >= "2001-01-01"]
better = 0
for u in U:
    a, l = m.st(P["A"][u])[2], m.st(P["L"][u])[2]; better += l > a; print(f"  {u:8s} Sharpe A {a:5.2f}  L {l:5.2f}  (C {m.st(P['C'][u])[2]:5.2f})")
R = {k: m.st(P[k].mean(axis=1)) for k in "ACL"}
for k in "ACL": print(f"{k} portfolio 2001-26: CAGR {R[k][0]*100:5.2f}%  maxDD {R[k][1]*100:6.2f}%  Sharpe {R[k][2]:4.2f}")
A, L = P["A"].mean(axis=1), P["L"].mean(axis=1); k = A.std() / L.std(); lv = m.st(L * k)
print(f"L at A's volatility (x{k:.2f}): CAGR {lv[0]*100:.2f}% maxDD {lv[1]*100:.2f}%   A: {R['A'][0]*100:.2f}% / {R['A'][1]*100:.2f}%")
for lab, f in (("2001-15", lambda s: s[s.index < "2016-01-01"]), ("2016-26", lambda s: s[s.index >= "2016-01-01"])):
    print(f"  {lab}: Sharpe A {m.st(f(A))[2]:.2f}  L {m.st(f(L))[2]:.2f}")
dd = (L * k - A); t = dd.mean() / dd.std() * np.sqrt(len(dd)); print(f"vol-matched L minus A: {dd.mean()*252*100:+.2f}%/yr, t {t:.2f}")
ok = (R["L"][2] >= R["A"][2] + 0.05) and (R["L"][1] >= R["A"][1]) and (lv[0] > R["A"][0]) and better >= 7
print(f"markets better under L: {better}/11  ->  PRE-REGISTERED VERDICT:", "PASS" if ok else "FAIL")
