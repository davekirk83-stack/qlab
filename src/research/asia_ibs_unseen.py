"""Doc 479 - follow-up, FIXED BEFORE THE RUN. commod_trend_carry.py part B: IBS in high volatility was positive on all three Asian indices in 2010-26
(Japan 225 +0.18% a trade, Hong Kong +0.12, Korea +0.26) and negative on continental Europe. Three of three is a pattern seen after the fact, so it is tested
on years that table did not use: 2001-2009 (data_daily N225, HSI, KOSPI go back to 2000).
RULE (unchanged): IBS base (close in the bottom 20% of the day's range -> buy the close; out at the first close above the previous day's high or after 5 days;
stop 5 ATR), taken only when ATR(20)/close is above its own median of the previous 252 days. Also shown: the bottom-10% version in high volatility, and low volatility.
Cost 0.04% + 0.025% a night.
CONFIRMED if, pooled over the three markets, the high-volatility trades are net positive in 2001-2009 AND in each of 2010-18 and 2019-26, with at least two of the
three markets positive in 2001-09. Then it is a demo candidate (a new job at the Asian closes would be needed). Otherwise it is dropped as a chance pattern.
Also shown for the record, not judged: RSI4 (above the 200-day, RSI(4) below 25, next open) on the non-US indices with real opens, by period."""
import numpy as np, pandas as pd
src = open("src/research/russell_improve.py").read(); exec(src[src.index("import glob"):src.index("D = {m: prep")])
out = []
def P(*a):
    s = " ".join(str(x) for x in a); print(s); out.append(s)
PER = (("2001-09", "2001-01-01", "2010-01-01"), ("2010-18", "2010-01-01", "2019-01-01"), ("2019-26", "2019-01-01", "2027-01-01")); f = lambda g: f"n {len(g):4d} {g.net.mean():+.3f}" if len(g) else "n    0       "
R = {}
for m in ("N225", "HSI", "KOSPI"):
    d = prep(raw(m)); st = d.atr / d.close; hi = st > st.rolling(252).median().shift(1); P(f"{m}: data from {d.index[0].date()}; opens equal to the previous close on {100 * (d.open == d.close.shift()).mean():.0f}% of days")
    for v in ("I0", "I1"):
        T = run(d, "IBS", v); T = T[T.leg == 0].copy(); T["hi"] = hi.reindex(pd.DatetimeIndex(T.t)).values; T["m"] = m; R[(m, v)] = T[T.t >= "2001-01-01"]
for lab, v, state in (("IBS base, HIGH volatility", "I0", True), ("IBS base, LOW volatility", "I0", False), ("IBS bottom 10%, HIGH volatility", "I1", True)):
    X = pd.concat([R[(m, v)] for m in ("N225", "HSI", "KOSPI")]); X = X[X.hi == state]; P(f"\n{lab}")
    for m in ("N225", "HSI", "KOSPI", "POOLED"):
        g = X if m == "POOLED" else X[X.m == m]; t = g.net.mean() / g.net.std() * np.sqrt(len(g)); P(f"  {m:7s} " + " | ".join(f"{nm} {f(g[(g.t >= a) & (g.t < z)])}" for nm, a, z in PER) + f" | all {f(g)} t {t:+.1f}")
    if lab.startswith("IBS base, HIGH"):
        cells = [X[(X.t >= a) & (X.t < z)].net.mean() for _, a, z in PER]; up = sum(X[(X.m == m) & (X.t < "2010-01-01")].net.mean() > 0 for m in ("N225", "HSI", "KOSPI"))
        P(f"  -> {'CONFIRMED' if all(c > 0 for c in cells) and up >= 2 else 'NOT confirmed'} (pooled by period {', '.join(f'{c:+.3f}' for c in cells)}; markets positive in 2001-09: {up} of 3)")
P("\nRSI4 (RSI(4) below 25 in an uptrend) on non-US indices with real opens, net % a trade by period:"); L = []
for m in ("CAC", "STOXX50", "AEX", "IBEX", "SMI", "DAX", "N225", "HSI", "KOSPI", "TSX"):
    d = prep(raw(m)); T = run(d, "RSI4L", "R1"); T = T[(T.leg == 0) & (T.t >= "2001-01-01")].assign(m=m); L.append(T); P(f"  {m:8s} " + " | ".join(f"{nm} {f(T[(T.t >= a) & (T.t < z)])}" for nm, a, z in PER) + f" | all {f(T)}")
X = pd.concat(L); P(f"  POOLED   " + " | ".join(f"{nm} {f(X[(X.t >= a) & (X.t < z)])}" for nm, a, z in PER) + f" | all {f(X)} t {X.net.mean() / X.net.std() * np.sqrt(len(X)):+.1f}")
open("runs/research/asia_ibs_unseen.txt", "w").write("\n".join(out) + "\n")
