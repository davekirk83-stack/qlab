"""Doc 426 - "bad week" as a size-up flag on the dip books' own trades. Rules fixed before the run (follows doc 425 / checker 425).
FLAG  the last completed Monday-Friday week closed down more than 2% (close to close), and the trade is entered in the week that follows. Known at entry.
BOOKS (livermore_market_rule helpers; 3bp + 7%/yr financing; close fills): RSI4 (live rule), RSI4D (same, close BELOW the 200-day; demo), IBS, TT
 (Monday down -> buy close, sell Tuesday close), TT below the 200-day (the lead in doc 411).
MARKETS S&P 500 + Nasdaq 100 (what we trade), and all 16 as the wider check.
SIZE-UP LEAD = on S&P+Nasdaq the flagged trades beat the rest by t above 2 across years, flagged trades positive in all three periods, and the same sign on all 16.
A lead goes to the checker; then the flag is logged on demo fills. Nothing live changes without DK."""
import sys, numpy as np, pandas as pd
sys.path.insert(0, "src/research"); import livermore_market_rule as L
f = lambda s: s.fillna(False).values; rows = []
for m in L.IDX:
    d = L.load(m); c = d.close; ma = c.rolling(200).mean(); r4 = L.rsi(c, 4); P, up = L.books(d)
    wk = c.resample("W-FRI").last().dropna(); bad = (wk.pct_change() < -0.02).shift(1)  # flag for the week AFTER a bad week
    flag = bad.reindex(c.index, method="bfill").fillna(False).astype(bool)  # each day takes its own week's label (week ending the coming Friday)
    st = np.r_[flag.values[1:], False]; dn = np.r_[(c < ma).values[1:], False]  # trades() reads states at i-1; shift so they are read at the entry day
    B = {"RSI4": P["RSI4"], "RSI4D": L.hold(f(ma.notna() & (c < ma) & (r4 < 25)), f(r4 > 55), 10), "IBS": P["IBS"], "TT": P["TT"]}
    for b, p in B.items():
        for t in L.trades(d, p, [st, dn]): rows.append(dict(book=b, mkt=m, t=t[0], r=t[1], flag=bool(t[3]), below=bool(t[4])))
T = pd.DataFrame(rows); T["yr"] = T.t.dt.year; T["per"] = T.t.map(L.per); T = pd.concat([T, T[(T.book == "TT") & T.below].assign(book="TT_below200")])
def s(x): return f"n {len(x):5d} {1e4*x.r.mean():+6.1f}bp win {100*(x.r>0).mean():3.0f}% | " + " ".join(f"{k[:7]} {1e4*v:+.0f}" for k, v in x.groupby("per").r.mean().items())
for lab, mk in (("S&P+Nasdaq", ["SPX", "NDX"]), ("all 16", L.IDX)):
    print("==", lab)
    for b in ("RSI4", "RSI4D", "IBS", "TT", "TT_below200"):
        x = T[(T.book == b) & T.mkt.isin(mk)]; a = x[x.flag]; o = x[~x.flag]; dl = (a.groupby("yr").r.mean() - o.groupby("yr").r.mean()).dropna()
        print(f"{b:12s} after bad week: {s(a)}\n{'':12s} rest          : {s(o)}\n{'':12s} difference by year {1e4*dl.mean():+.1f}bp t {dl.mean()/(dl.std()/len(dl)**.5):+.2f} yrs+ {(dl>0).sum()}/{len(dl)}; worst flagged trade {100*a.r.min():+.1f}%, share of trades flagged {100*len(a)/len(x):.0f}%")
T.to_csv("runs/research/badweek_flag_trades.csv.gz", index=False)
