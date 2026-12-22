"""Doc 425 control (written after the first run, labelled as such): is "weekly support lost" any better than simply "a bad week"?
Same book as WSL1 (buy next trading day's close, out RSI(4)>55 or 10 days, same costs), but the signal is the N worst weeks by weekly return per market,
N = that market's number of LOSS weeks (so same trade count), chosen with a threshold known at the time: weekly return below its own expanding
quantile q, q set per market so the count matches. Also: LOSS weeks that were NOT bad weeks, and bad weeks that were NOT LOSS weeks."""
import sys, numpy as np, pandas as pd
sys.path.insert(0, "src/research"); import livermore_market_rule as L, level_method_weekly as W
rows = []
for m in L.IDX:
    d = L.load(m); c = d.close; ma = c.rolling(200).mean(); r4 = L.rsi(c, 4); ok = ma.notna().values; idx = c.index
    X = W.events(d[["open", "high", "low", "close"]], "W-FRI"); w = W.weekly(d[["open", "high", "low", "close"]], "W-FRI"); wr = w.close.pct_change().reindex(X.index)
    q = X.LOSS.mean(); thr = wr.expanding(52).quantile(q).shift(1); bad = (wr < thr).fillna(False)
    for lab, mask in (("LOSS", X.LOSS.values), ("BADWEEK", bad.values), ("LOSS not bad", X.LOSS.values & ~bad.values), ("BAD not loss", bad.values & ~X.LOSS.values), ("LOSS and bad", bad.values & X.LOSS.values)):
        p0 = np.unique([idx.searchsorted(t, side="right") - 1 for t in X.index[mask]]); p0 = p0[(p0 >= 0) & (p0 < len(idx) - 1)]; s = np.zeros(len(idx), bool); s[p0 + 1] = True
        for t in L.trades(d, L.hold(s & ok, (r4 > 55).fillna(False).values, 10), []): rows.append(dict(sig=lab, mkt=m, t=t[0], r=t[1]))
T = pd.DataFrame(rows); T["yr"] = T.t.dt.year; T["per"] = T.t.map(L.per)
for us in (False, True):
    for lab in T.sig.unique():
        x = T[(T.sig == lab) & (T.mkt.isin(["SPX", "NDX"]) if us else True)]; ya = x.groupby("yr").r.mean(); pp = " ".join(f"{k[:7]} {1e4*v:+.0f}" for k, v in x.groupby("per").r.mean().items())
        print(f"{'S&P+Nq' if us else 'all 16':7s} {lab:13s} n {len(x):5d} net/trade {1e4*x.r.mean():+6.1f}bp win {100*(x.r>0).mean():3.0f}% t(yrs) {ya.mean()/(ya.std()/len(ya)**.5):+5.2f} yrs+ {(ya>0).sum()}/{len(ya)} | {pp}")
