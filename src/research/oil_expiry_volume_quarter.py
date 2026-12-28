"""Doc 487 - three ideas from Quantpedia's 2026 posts, not in the record (DK 27 Dec 22:45 "Okay go on then"). RULES FIXED BEFORE THE RUN. First look.
A  CRUDE OIL FUTURES EXPIRY (Quantpedia Nov 2026). D = last trading day of the front WTI future: 3 business days before the 25th (before the last business
   day preceding the 25th when the 25th is not a business day; US federal holidays not modelled - noted). Oil funds (roll cost inside, no roll jumps): USO, BNO, UGA.
   A1 short USO on D and D+1 (enter close D-1, exit close D+1), 6bp. A2 long BNO / short USO, close D-1 to close D+1, 12bp. A3 same, D-3 to D+3. A4 long UGA / short USO D-1..D+1.
   Halves: to 2018 / 2019 - Dec 2026. Placebo: the same windows shifted +10 business days. PASS: net > 0 both halves, later-half t >= 2, beats the placebo in both.
B  VOLUME DRY-UP (Quantpedia 24 Sep 2026: runs of falling activity precede above-average S&P returns). S&P 500 index volume (Yahoo), 1990-2026.
   Signal at the close: volume lower than the day before for N days running (N = 3, 4, 5). Long next 1, 3, 5 days against all days. Halves 1990-2007 / 2008-2026. 3bp.
   PASS: signal beats all days net of 3bp at 3 and 5 days in both halves for at least two neighbouring N, later-half t of the difference >= 2.
C  MONTH OF THE QUARTER (Quantpedia Nov 2026). S&P 500 monthly return by position in the calendar quarter (1st, 2nd, 3rd month), halves 1950-87 / 1988-2026 and 2010-26. Description only."""
import pandas as pd, numpy as np
def st(x): x = pd.Series(x).dropna(); return f"n{len(x):4d} {x.mean() * 1e4:+7.1f}bp t {x.mean() / x.std() * len(x) ** .5:+.2f}" if len(x) > 8 else f"n{len(x)}"
E = {k: pd.read_csv(f"data_commod/ETF_{k}.csv", index_col=0, parse_dates=True)["Adj Close"].dropna() for k in ("USO", "BNO", "UGA")}
bd = pd.bdate_range("2006-01-01", "2026-12-31")
def expiry(y, m):
    d = pd.Timestamp(y, m, 25)
    if d not in bd: d = bd[bd < d][-1]
    return bd[bd < d][-3]
EXP = [expiry(y, m) for y in range(2006, 2027) for m in range(1, 13)]
def win(c, D, a, b, shift=0):
    i = c.index.searchsorted(D) + shift
    if i + a - 1 < 0 or i + b >= len(c) or abs((c.index[min(i, len(c) - 1)] - D).days) > 3 + shift * 2: return np.nan
    return c.iloc[i + b] / c.iloc[i + a - 1] - 1
print("A oil expiry (net)")
for nm, legs, a, b, cost in (("A1 short USO D..D+1", [("USO", -1)], 0, 1, .0006), ("A2 BNO-USO D-1..D+1", [("BNO", 1), ("USO", -1)], -1, 1, .0012), ("A3 BNO-USO D-3..D+3", [("BNO", 1), ("USO", -1)], -3, 3, .0012), ("A4 UGA-USO D-1..D+1", [("UGA", 1), ("USO", -1)], -1, 1, .0012)):
    for sh, lab in ((0, "expiry "), (10, "placebo")):
        r = pd.Series({D: sum(s * win(E[k], D, a, b, sh) for k, s in legs) - cost for D in EXP}).dropna()
        print(f" {nm:22s} {lab} to 2018 {st(r[:'2018'])} | 2019-26 {st(r['2019':])} | 2023-26 {st(r['2023':])}")
print("B volume dry-up, S&P 500 (signal v all days, net of 3bp on the signal)")
s = pd.read_csv("data_hist/SPX_yahoo.csv", index_col=0, parse_dates=True).loc["1990":]; c = s["Close"]; v = s["Volume"].replace(0, np.nan); dn = (v < v.shift(1)).astype(int)
for N in (3, 4, 5):
    sig = dn.rolling(N).sum() == N
    for a, z in (("1990", "2007"), ("2008", "2026")):
        line = f" N={N} {a}-{z} n{int(sig[a:z].sum()):4d} |"
        for h in (1, 3, 5):
            fw = (c.shift(-h) / c - 1)[a:z]; x = fw[sig[a:z]] - 0.0003; d = x.mean() - fw.mean(); line += f" {h}d: {x.mean() * 1e4:+.1f} v {fw.mean() * 1e4:+.1f}bp (diff t {d / (x.std() / len(x) ** .5):+.1f}) |"
        print(line)
print("C month of the quarter, S&P 500 monthly % (mean, t)")
m = pd.read_csv("data_hist/SPX_yahoo.csv", index_col=0, parse_dates=True)["Close"].resample("ME").last().pct_change().loc["1950":]
for a, z in (("1950", "1987"), ("1988", "2026"), ("2010", "2026")):
    x = m[a:z]; print(f" {a}-{z}: " + " | ".join(f"month {k + 1}: {x[(x.index.month - 1) % 3 == k].mean() * 100:+.2f}% (t {x[(x.index.month - 1) % 3 == k].mean() / x[(x.index.month - 1) % 3 == k].std() * ((x.index.month - 1) % 3 == k).sum() ** .5:+.1f})" for k in range(3)))
