"""Doc 524 - FIRST MAP for options (DK 29 Dec 17:36 Barbados: "Consider options trading also"). A MODEL study, labelled as such: no option price history
is held and none will be bought. Prices are Black-Scholes at the VIX (30-day implied volatility of the S&P 500), zero rates, on US 500 daily closes
2010-2026. It answers "where would options have paid", not "what IG would have paid us".
WHAT IG CHARGES (measured, runs/ig_options): a flat spread of about 0.4-0.5 index points on EVERY US 500 option whatever its price (deep out-of-the-money
0.05 / 0.55; near the money 2.52 / 2.92). So small-premium structures (the demo put spread: two legs, 0.8 of spread against about 1.3 of model credit) are
the worst possible use of IG's options, and large-premium options (at the money, a week or a month out: 60-150 points) pay almost nothing in spread.
MEASURED HERE, per trade, in % of the index, held to expiry, IG spread 0.5 point a leg:
  SELL an at-the-money straddle (collects the gap between implied and realised movement) - 5-day and 21-day
  SELL an at-the-money put;  BUY an at-the-money call (defined-risk way to be long)
CONDITIONS known at the close of the entry day: all days; VIX level; VIX against its 12-month average; after a fall of 1.5%+ on the day; days one of the
live dip books ENTERED on US 500 (ledger of doc 466) - i.e. do our own signals pick the days when calls are cheap or puts are rich?
Non-overlapping samples for the t-values (every 5th / 21st day); signal days use all signals, t by month cluster."""
import numpy as np, pandas as pd, math, warnings; warnings.filterwarnings("ignore")
from math import erf, sqrt, log
N = lambda x: 0.5 * (1 + erf(x / sqrt(2)))
def bs(S, K, T, s, call=True):
    d1 = (log(S / K) + 0.5 * s * s * T) / (s * sqrt(T)); d2 = d1 - s * sqrt(T); c = S * N(d1) - K * N(d2); return c if call else c - S + K
import glob
f = [x for x in glob.glob("data_daily/*.csv") if any(k in x.upper() for k in ("SPX", "US500", "GSPC", "SP500"))][0]; d = pd.read_csv(f, index_col=0, parse_dates=True); d.index = pd.to_datetime(d.index, utc=True).tz_localize(None).normalize(); px = d[[c for c in d.columns if c.lower() in ("close", "c", "adj close")][0]].astype(float).dropna()
v = pd.to_numeric(pd.read_csv("data_macro/VIXCLS.csv", index_col=0, parse_dates=True).iloc[:, 0], errors="coerce").dropna() / 100; D = pd.DataFrame(dict(S=px, iv=v)).dropna().loc["2010":]; D["ret"] = D.S.pct_change(); D["vavg"] = D.iv.rolling(252).mean().shift(1)
L = pd.read_csv("runs/research/daily_books_ledger_2010_2026.csv", parse_dates=["entered"]); sig = set(L[L.market == "US500"].entered.dt.normalize()); D["dip"] = D.index.isin(sig); SPR = 0.5
rows = []
for h in (5, 21):
    T = h / 252; ST = D.S.shift(-h)
    for t, r in D.iterrows():
        s1 = ST.get(t)
        if not (s1 == s1): continue
        S, iv = r.S, r.iv; c = bs(S, S, T, iv); p = bs(S, S, T, iv, False); rows.append(dict(t=t, h=h, straddle=(c + p - 2 * SPR - abs(s1 - S)) / S * 100, shortput=(p - SPR - max(S - s1, 0)) / S * 100, longcall=(max(s1 - S, 0) - c - SPR) / S * 100, hold=(s1 / S - 1) * 100, prem=(c + p) / S * 100))
R = pd.DataFrame(rows).set_index("t").join(D[["iv", "vavg", "ret", "dip"]])
def ln(g, h, col, every):
    if len(g) < 25: return f"{len(g):5d} (few)"
    m = g[col].groupby(g.index.to_period("M")).mean(); t = m.mean() / m.std() * len(m) ** .5; x = g[col]
    return f"{len(g):5d} | {x.mean():+.3f}% each | won {(x > 0).mean():3.0%} | worst {x.min():+6.1f}% | month-cluster t {t:+.1f} | 2010-18 {x[:'2018'].mean():+.3f} 2019-26 {x['2019':].mean():+.3f}"
for h in (5, 21):
    G = R[R.h == h]; print(f"\n=== {h}-day options (premium of the straddle averages {G.prem.mean():.2f}% of the index; IG spread 2 legs = {2 * SPR / D.S.mean() * 100:.3f}%)")
    conds = [("all days", G.iv > 0), ("VIX under 14", G.iv < 0.14), ("VIX 14-20", (G.iv >= 0.14) & (G.iv < 0.20)), ("VIX 20-28", (G.iv >= 0.20) & (G.iv < 0.28)), ("VIX over 28", G.iv >= 0.28), ("VIX above its 12-month average", G.iv > G.vavg), ("VIX below its 12-month average", G.iv <= G.vavg), ("after a fall of 1.5%+ that day", G.ret <= -0.015), ("a dip book entered US 500 that day", G.dip), ("dip book entered AND VIX over 20", G.dip & (G.iv >= 0.20)), ("no dip-book entry", ~G.dip)]
    for col, lab in (("straddle", "SELL the at-the-money straddle"), ("shortput", "SELL the at-the-money put"), ("longcall", "BUY the at-the-money call"), ("hold", "(for comparison) just hold the index")):
        print(f"  {lab}"); [print(f"    {c:34s} {ln(G[m], h, col, h)}") for c, m in conds]
