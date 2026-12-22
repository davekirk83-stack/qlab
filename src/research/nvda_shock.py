"""Doc 435 - what does the US Tech 100 do after its biggest member falls hard on news? (DK sent 22 Dec: Nvidia -5% on the chip export bill.)
Rules fixed before the run. Nvidia daily closes (data_stocks/NVDA.csv.gz) and the Nasdaq 100 (data_daily/NDX.csv), 2016-2026 (Nvidia a top-ten member).
EVENT  Nvidia closes down 5% or more on the day. Split by whether the index itself fell more than 1% that day (market-wide) or not (Nvidia's own news).
MEASURE the index over the next 1 and 5 trading days, entered at that day's close, v all days; Nvidia itself over the same; one event per day; t across years.
Also the same for a fall of 5% or more in ANY of Apple, Microsoft, Nvidia (the three largest), as a wider sample. A read, not a book: no pass mark."""
import numpy as np, pandas as pd
def stock(t):
    d = pd.read_csv(f"data_stocks/{t}.csv.gz", index_col=0); d.index = pd.to_datetime(d.index, utc=True).tz_localize(None).normalize(); c = [x for x in d.columns if x.lower() in ("adj close", "close", "adjclose")]; return d[c[0]].astype(float).dropna()
n = pd.read_csv("data_daily/NDX.csv", index_col=0); n.index = pd.to_datetime(n.index, utc=True).tz_localize(None).normalize(); n = n.close.astype(float); n = n[n.index >= "2016-01-01"]
S = {t: stock(t).reindex(n.index) for t in ("NVDA", "AAPL", "MSFT")}; r = n.pct_change(); f1 = n.shift(-1) / n - 1; f5 = n.shift(-5) / n - 1
print(f"Nvidia file ends {S['NVDA'].dropna().index[-1].date()}; index ordinary day {1e4*f1.mean():+.1f}bp, ordinary 5 days {1e4*f5.mean():+.1f}bp")
def show(lab, m, own=None):
    for nm, f in (("next day", f1), ("next 5 days", f5)):
        x = f[m].dropna(); ya = x.groupby(x.index.year).mean(); t = ya.mean() / (ya.std() / len(ya) ** .5) if len(ya) > 2 else np.nan
        extra = "" if own is None else f" | Nvidia itself {1e4*((own.shift(-1 if nm=='next day' else -5)/own-1)[m]).mean():+.0f}bp"
        print(f"  {lab:46s} {nm:11s} n {len(x):3d} index {1e4*x.mean():+6.1f}bp up {100*(x>0).mean():3.0f}% t {t:+.2f} yrs+ {(ya>0).sum()}/{len(ya)}{extra}")
nv = S["NVDA"].pct_change(); ev = nv <= -0.05
show("Nvidia -5% or worse, any day", ev, S["NVDA"]); show("  and the index fell more than 1% (market-wide)", ev & (r < -0.01), S["NVDA"]); show("  and the index fell less than 1% (own news)", ev & (r >= -0.01), S["NVDA"])
big = pd.concat([S[t].pct_change() <= -0.05 for t in S], axis=1).any(axis=1); show("any of Apple, Microsoft, Nvidia -5% or worse", big); show("  and the index fell less than 1% (own news)", big & (r >= -0.01))
print("  last ten Nvidia events:", [(str(d.date()), round(100 * nv[d], 1), round(100 * r[d], 1), round(100 * f5[d], 1) if not np.isnan(f5[d]) else None) for d in ev[ev].index[-10:]], "(date, Nvidia %, index %, index next 5 days %)")
