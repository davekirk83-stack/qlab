"""Doc 427 - does the bad-week Turnaround Tuesday need a hard Monday? Rules fixed before the run.
WHY  checker 426 found (after the fact, on S&P 500 + Nasdaq) that flagged Tuesdays pay only when Monday itself fell more than 1% (about +1.2% a trade v +0.09%).
TEST the same split on the 14 indices the checker did NOT look at (out of sample), then DJI/RUT, then S&P+Nasdaq for reference.
 TT = Monday closes down -> buy close, sell next close; 3bp + 7%/yr per night. FLAG = previous Mon-Fri week closed down more than 2%.
 Cells: flag & Monday worse than -1% | flag & Monday 0 to -1% | no flag & Monday worse than -1% | no flag & Monday 0 to -1%.
CONFIRMED = on the 14 others, "flag & hard Monday" beats "flag & soft Monday" by t above 2 across years AND is positive in all three periods.
If confirmed, the demo double-size keys on both; if not, it stays on the flag alone."""
import sys, numpy as np, pandas as pd
sys.path.insert(0, "src/research"); import livermore_market_rule as L
rows = []
for m in L.IDX:
    d = L.load(m); c = d.close; r = c.pct_change(); nxt = c.shift(-1) / c - 1; wk = c.resample("W-FRI").last().dropna(); bad = (wk.pct_change() < -0.02).shift(1).reindex(c.index, method="bfill").fillna(False).astype(bool)
    nights = pd.Series((c.index[1:] - c.index[:-1]).days.tolist() + [np.nan], index=c.index)
    x = pd.DataFrame({"t": c.index, "mon": r.values, "r": (nxt - 0.0003 - 0.07 * nights / 365).values, "flag": bad.values})[(c.index.dayofweek == 0) & (r.values < 0)].dropna(); x["mkt"] = m; rows.append(x)
T = pd.concat(rows); T["yr"] = T.t.dt.year; T["per"] = T.t.map(L.per); T["hard"] = T.mon < -0.01
def s(x): return f"n {len(x):5d} {1e4*x.r.mean():+6.1f}bp win {100*(x.r>0).mean():3.0f}% | " + " ".join(f"{k[:7]} {1e4*v:+.0f}" for k, v in x.groupby("per").r.mean().items())
G = {"14 others (out of sample)": [m for m in L.IDX if m not in ("SPX", "NDX", "DJI", "RUT")], "DJI+RUT": ["DJI", "RUT"], "S&P+Nasdaq (where it was found)": ["SPX", "NDX"]}
for lab, mk in G.items():
    x = T[T.mkt.isin(mk)]; print("==", lab)
    for fl in (True, False):
        for hd in (True, False): print(f"  {'flag' if fl else 'no flag':8s} {'hard Monday' if hd else 'soft Monday':12s} {s(x[(x.flag == fl) & (x.hard == hd)])}")
    a = x[x.flag & x.hard].groupby("yr").r.mean(); b = x[x.flag & ~x.hard].groupby("yr").r.mean(); dl = (a - b).dropna(); print(f"  flagged: hard minus soft by year {1e4*dl.mean():+.1f}bp t {dl.mean()/(dl.std()/len(dl)**.5):+.2f} yrs+ {(dl>0).sum()}/{len(dl)}")
    byd = x[x.flag].groupby(["t", "hard"]).r.mean().reset_index(); print(f"  flagged, one per date: hard {1e4*byd[byd.hard].r.mean():+.1f}bp (n {byd.hard.sum()}), soft {1e4*byd[~byd.hard].r.mean():+.1f}bp (n {(~byd.hard).sum()})")
