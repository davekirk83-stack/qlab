"""Doc 433 part 2 - is the gold/oil link a matter of regime? DK 22 Dec 13:29: "And probably understanding of global risk and current affairs".
Today's story (Dec 2026, from the news): war in the Gulf -> oil up -> inflation fear -> Fed raising rates, 10-year above 5% -> gold down. So oil up = gold DOWN now,
where in 2006-12 they rose together. Rules fixed before the run:
 REGIME  "rates rising" = the 10-year yield is above its level 120 trading days ago; "rates falling" = below. Known each day.
 R1  same-week correlation of gold and oil (funds GLD, USO), and of gold with the 10-year yield's weekly change, in each regime and by period.
 R2  tradeable version: gold over the NEXT day and next 5 days after oil rose / fell by more than 1 of its own 60-day standard deviations, in each regime.
 R3  the same for oil shocks that came WITH a rise in the 10-year yield that day (an "inflation scare" day) against oil shocks without.
A regime LEAD = the next-5-day gap between "after oil up" and "after oil down" has t above 2 across years within a regime, same sign in both halves of the sample."""
import numpy as np, pandas as pd
def px(f): d = pd.read_csv(f"data_commod/{f}.csv", index_col=0, parse_dates=True)["Adj Close"].dropna(); return d[(d > 0) & (d.index < "2026-12-22")]
G, O = px("ETF_GLD"), px("ETF_USO"); ix = G.index.intersection(O.index); ix = ix[ix >= "2006-05-01"]; g, o = G.pct_change().reindex(ix), O.pct_change().reindex(ix)
y = pd.to_numeric(pd.read_csv("data_macro/DGS10.csv", index_col=0, parse_dates=True).iloc[:, 0], errors="coerce").dropna().reindex(ix, method="ffill"); dy = y.diff(); up = (y > y.shift(120))
print(f"10-year yield file ends {y.dropna().index[-1].date()} at {y.dropna().iloc[-1]:.2f}; regime now: {'rates rising' if up.iloc[-1] else 'rates falling'}; share of days rates rising {100*up.mean():.0f}%")
W = pd.DataFrame({"g": G.reindex(ix).resample("W-FRI").last().pct_change(), "o": O.reindex(ix).resample("W-FRI").last().pct_change(), "dy": y.resample("W-FRI").last().diff(), "up": up.resample("W-FRI").last()}).dropna()
print("== R1 weekly correlations")
for lab, x in (("all", W), ("rates rising", W[W.up == True]), ("rates falling", W[W.up == False]), ("2006-12", W[:"2012"]), ("2013-19", W["2013":"2019"]), ("2020-26", W["2020":]), ("2026 only", W["2026":])):
    print(f"  {lab:14s} weeks {len(x):4d}  gold v oil {x.g.corr(x.o):+.2f}  gold v yield change {x.g.corr(x.dy):+.2f}  oil v yield change {x.o.corr(x.dy):+.2f}")
zo = o / o.rolling(60).std().shift(1); f1 = g.shift(-1); f5 = G.reindex(ix).shift(-5) / G.reindex(ix) - 1
def gap(maskU, maskD, f, lab):
    a, b = f[maskU].dropna(), f[maskD].dropna(); d = (a.groupby(a.index.year).mean() - b.groupby(b.index.year).mean()).dropna(); t = d.mean() / (d.std() / len(d) ** .5) if len(d) > 2 else np.nan
    h = len(d) // 2; print(f"  {lab:52s} after oil up {1e4*a.mean():+6.1f}bp (n {len(a)})  after oil down {1e4*b.mean():+6.1f}bp (n {len(b)})  gap by year {1e4*d.mean():+6.1f}bp t {t:+.2f} yrs+ {(d>0).sum()}/{len(d)}  halves {1e4*d.iloc[:h].mean():+.0f}/{1e4*d.iloc[h:].mean():+.0f}")
print("== R2 gold after an oil move beyond 1 sd, by rate regime")
for lab, m in (("rates rising", up), ("rates falling", ~up)):
    gap((zo > 1) & m, (zo < -1) & m, f1, f"{lab}: gold next day"); gap((zo > 1) & m, (zo < -1) & m, f5, f"{lab}: gold next 5 days")
print("== R3 oil shock with / without a yield rise the same day")
gap((zo > 1) & (dy > 0), (zo < -1) & (dy < 0), f5, "oil and yields moved together: gold next 5 days"); gap((zo > 1) & (dy <= 0), (zo < -1) & (dy >= 0), f5, "oil moved, yields did not follow: gold next 5 days")
print("== same-day (not tradeable, for understanding): gold's move on days oil rose more than 1 sd")
for lab, m in (("rates rising", up), ("rates falling", ~up), ("2026", pd.Series(ix.year == 2026, index=ix))): print(f"  {lab:14s} oil up days: gold {1e4*g[(zo>1)&m].mean():+.0f}bp (n {((zo>1)&m).sum()})   oil down days: gold {1e4*g[(zo<-1)&m].mean():+.0f}bp (n {((zo<-1)&m).sum()})")
