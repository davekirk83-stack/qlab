"""Doc 414 - improving the daily dip books (DK 21 Dec 18:33: "Work to improve the systems. Come on man.").
Today's evidence (docs 411, 413): the dip trade pays MORE when the market is weak (Turnaround Tuesday: all of its money below the 200-day; index dips
below the 200-day beat dips above it), yet the live RSI4 book only buys ABOVE the 200-day average. Question: is the trend filter costing us the best trades?
DATA/COST as doc 402: 16 indices daily 2000-Dec 2026; 3bp round trip + 7%/yr financing per night; fills at the close. PERIODS 2000-09 / 2010-17 / 2018-26.
BOOKS (all fixed in advance, textbook values):
 RSI4      live rule: close above 200-day, RSI(4) < 25 -> buy; out at RSI(4) > 55 or 10 days.
 RSI4_ANY  same without the 200-day condition.          RSI4_DN  same, only when close is BELOW the 200-day.
 R14       RSI(14) < 30 -> buy; out at RSI(14) > 50 or 15 days.          LOW50  close is the 50-day low -> buy; out after 5 days.
 Each also with a catastrophe stop variant is NOT tested here (docs 279/384: stops cost edge on these books).
MEASURES: trades, net per trade, win %, net % a year per market, worst fall of the pooled monthly curve, by period; same on S&P 500 + Nasdaq 100;
 and the worst single trade (no stop, so the tail matters).
BETTER THAN LIVE = more net % a year than RSI4 pooled AND on S&P+Nasdaq, positive in all three periods, and worst fall not more than 1.5x RSI4's.
A better book goes to the checker, then the IG demo daily books; the live book and config are DK's decision."""
import sys, numpy as np, pandas as pd
sys.path.insert(0, "src/research"); import livermore_market_rule as L
f = lambda s: s.fillna(False).values; rows = []
for m in L.IDX:
    d = L.load(m); c = d.close; ma = c.rolling(200).mean(); r4 = L.rsi(c, 4); r14 = L.rsi(c, 14); ok = ma.notna()
    pos = {"RSI4": L.hold(f(ok & (c > ma) & (r4 < 25)), f(r4 > 55), 10), "RSI4_ANY": L.hold(f(ok & (r4 < 25)), f(r4 > 55), 10), "RSI4_DN": L.hold(f(ok & (c < ma) & (r4 < 25)), f(r4 > 55), 10),
           "R14": L.hold(f(ok & (r14 < 30)), f(r14 > 50), 15), "LOW50": L.hold(f(ok & (c <= c.rolling(50).min())), f(pd.Series(False, index=c.index)), 5)}
    for b, p in pos.items():
        for t in L.trades(d, p, [(c < ma).values]): rows.append(dict(book=b, mkt=m, t=t[0], r=t[1], nights=t[2], below=bool(t[3])))
T = pd.DataFrame(rows); T["per"] = T.t.map(L.per); out = []
def line(x, lab):
    nm = x.mkt.nunique(); yrs = 26.9; eq = (x.groupby(x.t.dt.to_period("M")).r.sum() / nm); cum = eq.cumsum(); dd = (cum - cum.cummax()).min()
    byd = x.groupby("t").r.mean(); mb = byd.groupby(byd.index.to_period("M")).mean(); tt = mb.mean() / (mb.std() / len(mb) ** .5)
    pp = " | ".join(f"{p} {1e4*g.r.mean():+.0f}bp ({len(g)}) {100*g.r.sum()/nm/((g.t.max()-g.t.min()).days/365.25+0.01):+.1f}%/yr" for p, g in x.groupby("per"))
    return f"{lab:22s} {len(x):5d} trades {len(x)/nm/yrs:4.1f}/yr avg {1e4*x.r.mean():+6.1f}bp win {100*(x.r>0).mean():.0f}% t(month) {tt:+.1f} | {100*x.r.sum()/nm/yrs:+.2f}%/yr worst fall {100*dd:.1f}% worst trade {100*x.r.min():.1f}% avg nights {x.nights.mean():.1f} | {pp}"
for b in ["RSI4", "RSI4_ANY", "RSI4_DN", "R14", "LOW50"]:
    x = T[T.book == b]; out.append(line(x, b + " all 16")); out.append(line(x[x.mkt.isin(["SPX", "NDX"])], b + " S&P+Nasdaq"))
open("runs/research/dip_books_improve.txt", "w").write("\n".join(out)); print("\n".join(out)); T.to_csv("runs/research/dip_books_improve_trades.csv.gz", index=False)
