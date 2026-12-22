"""Doc 416 - does waiting a day improve the index dip entries?  (DK 21 Dec: "Work to improve the systems"; "Keep going".)  Rules fixed before the run.
WHY: two results disagree. The scorecard (doc 415), which enters at the NEXT day's close, shows index 50-day lows followed by +0.54% over 5 days in
every period. The book test (doc 414), which buys the SAME close, made only +11bp a trade on 50-day lows and lost in 2018-26. The difference is the
first day: the day after a washout is often another down day. If so, the dip books are buying a day early.
DATA/COST as doc 402: 16 indices daily 2000-Dec 2026, 3bp round trip + 7%/yr financing, fills at the close. PERIODS 2000-09 / 2010-17 / 2018-26.
BOOKS, each entered at the signal close (delay 0), one close later (delay 1) and two later (delay 2). The exit rule is unchanged and counted from entry;
a delayed entry is still taken even if the signal has gone by then (no peeking at the outcome):
 RSI4   close above 200-day, RSI(4) < 25; out at RSI(4) > 55 or 10 days           (live book)
 LOW50  close is the 50-day low; out after 5 days
 R14    RSI(14) < 30; out at RSI(14) > 50 or 15 days
 IBS    (close-low)/(high-low) < 0.2; out when close > yesterday's high or 5 days  (live book's rule as in doc 402's code)
MEASURES: trades, net per trade, net % a year per market, worst fall, by period; pooled 16 and S&P 500 + Nasdaq 100.
BETTER = delay 1 beats delay 0 on net % a year pooled AND on S&P+Nasdaq, and in at least two of three periods, without a deeper worst fall.
Found-by-looking risk: one comparison per book, direction stated in advance (delay 1 better for LOW50 and R14; no prior view on RSI4 and IBS)."""
import sys, numpy as np, pandas as pd
sys.path.insert(0, "src/research"); import livermore_market_rule as L
f = lambda s: s.fillna(False).values; rows = []
for m in L.IDX:
    d = L.load(m); c = d.close; ma = c.rolling(200).mean(); r4 = L.rsi(c, 4); r14 = L.rsi(c, 14); ok = ma.notna(); ibs = (c - d.low) / (d.high - d.low).replace(0, np.nan)
    never = pd.Series(False, index=c.index)
    B = {"RSI4": (ok & (c > ma) & (r4 < 25), r4 > 55, 10), "LOW50": (ok & (c <= c.rolling(50).min()), never, 5), "R14": (ok & (r14 < 30), r14 > 50, 15), "IBS": (ok & (ibs < 0.2), c > d.high.shift(1), 5)}
    for b, (en, ex, mx) in B.items():
        for dl in (0, 1, 2):
            p = L.hold(f(en.shift(dl)), f(ex), mx)
            for t in L.trades(d, p, []): rows.append(dict(book=b, delay=dl, mkt=m, t=t[0], r=t[1], nights=t[2]))
T = pd.DataFrame(rows); T["per"] = T.t.map(L.per); out = []
def line(x, lab):
    nm = x.mkt.nunique(); yrs = 26.9; eq = x.groupby(x.t.dt.to_period("M")).r.sum() / nm; cum = eq.cumsum(); dd = (cum - cum.cummax()).min(); yr = x.groupby(x.t.dt.year).r.sum() / nm
    pp = " | ".join(f"{p} {1e4*g.r.mean():+.0f}bp {100*g.r.sum()/nm/9:+.1f}%/yr" for p, g in x.groupby("per"))
    return f"{lab:26s} {len(x):5d} trades avg {1e4*x.r.mean():+6.1f}bp win {100*(x.r>0).mean():.0f}% | {100*x.r.sum()/nm/yrs:+.2f}%/yr, years + {(yr>0).sum()}/{len(yr)}, worst fall {100*dd:.1f}% | {pp}"
for b in ["RSI4", "IBS", "LOW50", "R14"]:
    for dl in (0, 1, 2):
        x = T[(T.book == b) & (T.delay == dl)]; out.append(line(x, f"{b} delay {dl} all 16")); out.append(line(x[x.mkt.isin(["SPX", "NDX"])], f"{b} delay {dl} S&P+Nasdaq"))
open("runs/research/dip_delay.txt", "w").write("\n".join(out)); print("\n".join(out)); T.to_csv("runs/research/dip_delay_trades.csv.gz", index=False)
