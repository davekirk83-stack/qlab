"""Doc 428 - Turnaround Tuesday: skip the dead trades? Rules fixed before the run.
LEAD (doc 427, seen after the run on 2000-26): a down Monday of less than 1% with no bad week behind it makes nothing.
OUT-OF-SAMPLE TEST on data nobody has looked at for this: S&P 500 daily closes 1953-1999 (five-day weeks; data_hist/SPX_yahoo.csv).
 No index trading costs existed then as now; apply today's 3bp + 7%/yr per night so the cells are comparable. Dividends ignored (one night).
 TT = Monday closes below the previous close -> buy the close, sell the next close. FLAG = previous Mon-Fri week closed down more than 2%.
 Cells as doc 427. KEEP = flag or Monday worse than -1%. DEAD = neither.
CONFIRMED = on 1953-1999 DEAD trades average below +5bp net AND KEEP beats DEAD by t above 2 across years.
Then, for the record on 2000-26 (in sample): TT all v TT keep-only on S&P 500 and on S&P + Nasdaq: trades, net/trade, % a year, worst fall, by period.
If confirmed -> checker -> demo runs keep-only beside all; the live book is DK's decision."""
import sys, numpy as np, pandas as pd
sys.path.insert(0, "src/research"); import livermore_market_rule as L
def cells(c):
    r = c.pct_change(); nxt = c.shift(-1) / c - 1; wk = c.resample("W-FRI").last().dropna(); bad = (wk.pct_change() < -0.02).shift(1).reindex(c.index, method="bfill").fillna(False).astype(bool)
    nights = pd.Series((c.index[1:] - c.index[:-1]).days.tolist() + [np.nan], index=c.index)
    x = pd.DataFrame({"t": c.index, "mon": r.values, "r": (nxt - 0.0003 - 0.07 * nights / 365).values, "flag": bad.values})[(c.index.dayofweek == 0) & (r.values < 0)].dropna()
    x["yr"] = x.t.dt.year; x["hard"] = x.mon < -0.01; x["keep"] = x.flag | x.hard; return x
def s(x): return f"n {len(x):5d} {1e4*x.r.mean():+6.1f}bp win {100*(x.r>0).mean():3.0f}%"
h = pd.read_csv("data_hist/SPX_yahoo.csv", index_col=0, parse_dates=True).Close.dropna(); h = h[(h.index >= "1953-01-01") & (h.index < "2000-01-01")]; X = cells(h)
print("== S&P 500 1953-1999 (out of sample)")
for fl in (True, False):
    for hd in (True, False): print(f"  {'bad week' if fl else 'no bad week':12s} {'hard Monday' if hd else 'soft Monday':12s} {s(X[(X.flag == fl) & (X.hard == hd)])}")
a = X[X.keep].groupby("yr").r.mean(); b = X[~X.keep].groupby("yr").r.mean(); dl = (a - b).dropna()
print(f"  KEEP {s(X[X.keep])} | DEAD {s(X[~X.keep])} | keep minus dead by year {1e4*dl.mean():+.1f}bp t {dl.mean()/(dl.std()/len(dl)**.5):+.2f} yrs+ {(dl>0).sum()}/{len(dl)}")
for dec in range(1950, 2000, 10): y = X[(X.yr >= dec) & (X.yr < dec + 10)]; print(f"  {dec}s keep {s(y[y.keep])} | dead {s(y[~y.keep])}")
print("== 2000-2026 (in sample, for the record)")
for lab, mk in (("S&P 500", ["SPX"]), ("S&P+Nasdaq", ["SPX", "NDX"])):
    T = pd.concat([cells(L.load(m).close).assign(mkt=m) for m in mk]); T["per"] = T.t.map(L.per)
    for nm, x in (("all down Mondays", T), ("keep only", T[T.keep]), ("dead only", T[~T.keep])):
        eq = x.groupby("t").r.sum() / len(mk); cum = eq.cumsum(); print(f"  {lab:11s} {nm:17s} {s(x)} {100*x.r.sum()/len(mk)/26.97:+.2f}%/yr worst fall {100*(cum-cum.cummax()).min():+.1f}% | " + " ".join(f"{k[:7]} {1e4*v:+.0f}" for k, v in x.groupby("per").r.mean().items()))
