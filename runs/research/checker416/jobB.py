"""Checker 416 job B: shares at 50-day highs / RSI(2) extremes, S&P 500 member-days only; own code."""
import glob, numpy as np, pandas as pd
MEM = pd.read_csv("data_stocks_sp500_membership.csv", parse_dates=["start_date", "end_date"])
spx = pd.read_csv("data_daily/SPX.csv", index_col=0); spx.index = pd.to_datetime(spx.index, utc=True).tz_localize(None).normalize(); spx = spx[~spx.index.duplicated()].close
spxf = spx.shift(-6) / spx.shift(-1) - 1
def wrsi(c, n):
    x = c.diff(); u = x.clip(lower=0).ewm(alpha=1 / n, adjust=False).mean(); d = (-x.clip(upper=0)).ewm(alpha=1 / n, adjust=False).mean(); return 100 - 100 / (1 + u / d.replace(0, np.nan))
rows = []; nfiles = 0; memtick = set(MEM.ticker)
for f in sorted(glob.glob("data_stocks/*.csv.gz")):
    n = f.split("/")[-1][:-7]
    if n.endswith(".L"): continue
    d = pd.read_csv(f, index_col=0, parse_dates=True).rename(columns=str.lower); d = d[["open", "high", "low", "close"]].apply(pd.to_numeric, errors="coerce").dropna(); d = d[d.close > 0]
    if len(d) <= 300: continue
    d.index = pd.to_datetime(d.index).tz_localize(None).normalize() if getattr(d.index, "tz", None) is None else d.index.tz_localize(None).normalize()
    c = d.close; r = c.pct_change(); ma = c.rolling(200).mean()
    Z = pd.DataFrame({"mkt": n, "c": c, "rsi2": wrsi(c, 2), "hi50": c >= c.rolling(50).max(), "ma": ma, "vol": r.rolling(60).std(), "fwd": c.shift(-6) / c.shift(-1) - 1, "fwd0": c.shift(-5) / c - 1, "d1": c.shift(-1) / c - 1})
    Z["seen"] = np.arange(len(Z)); ok = np.zeros(len(Z), bool)
    for _, q in MEM[MEM.ticker == n].iterrows(): ok |= (Z.index >= q.start_date) & ((Z.index <= q.end_date) if pd.notna(q.end_date) else True)
    Z = Z[ok & Z.ma.notna().values]; nfiles += 1; rows.append(Z)
Z = pd.concat(rows); Z.index.name = "date"; Z = Z.reset_index().dropna(subset=["fwd", "vol"]); Z = Z[Z.vol > 0]
Z["yr"] = Z.date.dt.year; Z["spxf"] = Z.date.map(spxf); Z["rel"] = Z.fwd - Z.spxf; Z["vs"] = Z.fwd / (Z.vol * 5 ** .5)
Z["xs"] = Z.fwd - Z.groupby("date").fwd.transform("mean")
Z["HIGH50"] = Z.hi50; Z["RUN"] = Z.rsi2 > 90; Z["DIP"] = Z.rsi2 < 10
L = []; P = L.append
P(f"US share files used {nfiles}; member stock-days {len(Z):,}; {Z.date.min().date()} to {Z.date.max().date()}; years {Z.yr.nunique()}")
mem_now = MEM[MEM.end_date.isna()].ticker.nunique(); P(f"coverage: membership tickers ever {len(memtick)}, with a price file {Z.mkt.nunique()}; names per day by year: " + " ".join(f"{y}:{int(v)}" for y, v in Z.groupby(['yr','date']).size().groupby('yr').mean().items()))
ever = MEM[(MEM.end_date.notna())].ticker.unique(); P(f"tickers that LEFT the index: {len(ever)} in membership file, {len(set(ever) & set(Z.mkt.unique()))} have price data  (missing leavers = survivorship gap)")
def yrs(x, col, f="mean", sign=-1):
    a = getattr(x.groupby("yr")[col], f)(); b = getattr(Z.groupby("yr")[col], f)(); dd = (a - b).dropna(); return f"{int((np.sign(dd)==sign).sum())}/{len(dd)}", dd
for s, sg in (("HIGH50", -1), ("RUN", -1), ("DIP", 1)):
    x = Z[Z[s]]; P(f"\n== {s}: n {len(x):,} ({100*len(x)/len(Z):.1f}% of days) ==")
    for col, lab in (("fwd", "raw 5d, entered next close"), ("rel", "minus S&P 500 same 5 days"), ("xs", "minus same-day average of all member shares"), ("vs", "volatility-scaled (5d move / 60d vol)")):
        k = 1 if col == "vs" else 100; y1, dd = yrs(x, col, "mean", sg); y2, _ = yrs(x, col, "median", sg); t = dd.mean() / (dd.std() / len(dd) ** .5)
        P(f"  {lab:44s} mean {k*x[col].mean():+.3f} v all {k*Z[col].mean():+.3f} | median {k*x[col].median():+.3f} v all {k*Z[col].median():+.3f} | years in claimed direction: mean {y1}, median {y2} | t across years {t:+.1f} | last 5y gap {k*dd[dd.index>=dd.index.max()-4].mean():+.3f}")
    P(f"  share volatility on signal days: median 60d daily vol {100*x.vol.median():.2f}% v all {100*Z.vol.median():.2f}%; up-rate {100*(x.fwd>0).mean():.1f}% v {100*(Z.fwd>0).mean():.1f}%")
    # exclude market-crash rebounds: drop days when S&P is below its 200-day
P("\n== is the all-days average inflated by crash rebounds? ==")
s200 = spx.rolling(200).mean(); Z["bull"] = Z.date.map(spx > s200)
for lab, sub in (("S&P above 200-day", Z[Z.bull == True]), ("S&P below 200-day", Z[Z.bull == False])):
    P(f"  {lab}: all {100*sub.fwd.mean():+.3f} (median {100*sub.fwd.median():+.3f}) | HIGH50 {100*sub[sub.HIGH50].fwd.mean():+.3f} (med {100*sub[sub.HIGH50].fwd.median():+.3f}, n {int(sub.HIGH50.sum()):,}) | RUN {100*sub[sub.RUN].fwd.mean():+.3f} (med {100*sub[sub.RUN].fwd.median():+.3f}) | DIP {100*sub[sub.DIP].fwd.mean():+.3f} (med {100*sub[sub.DIP].fwd.median():+.3f})")
w = Z.fwd.clip(Z.fwd.quantile(.01), Z.fwd.quantile(.99)); P(f"  winsorised 1%/99%: all {100*w.mean():+.3f} HIGH50 {100*w[Z.HIGH50].mean():+.3f} RUN {100*w[Z.RUN].mean():+.3f} DIP {100*w[Z.DIP].mean():+.3f}")
P("  by volatility third (60d vol ranked within the day): " + " | ".join(f"{q}: all {100*g.fwd.mean():+.3f} HIGH50 {100*g[g.HIGH50].fwd.mean():+.3f} RUN {100*g[g.RUN].fwd.mean():+.3f}" for q, g in Z.groupby(pd.cut(Z.groupby('date').vol.rank(pct=True), [0, 1/3, 2/3, 1], labels=['low', 'mid', 'high']), observed=True)))
P("\n== practical use as a filter (longs in names above their 200-day; 5 days, entered next close; cost not included) ==")
T = Z[Z.c > Z.ma]
for lab, x in (("all trend-up days", T), ("overbought: RUN or HIGH50", T[T.RUN | T.HIGH50]), ("not overbought", T[~(T.RUN | T.HIGH50)]), ("RUN only", T[T.RUN]), ("HIGH50 only", T[T.HIGH50]), ("pullback RSI2<10", T[T.DIP])):
    yy = x.groupby("yr").rel.mean(); P(f"  {lab:28s} n {len(x):9,} raw {100*x.fwd.mean():+.3f} med {100*x.fwd.median():+.3f} | v S&P {100*x.rel.mean():+.3f} (years below zero {int((yy<0).sum())}/{len(yy)}) | v same-day shares {100*x["xs"].mean():+.3f} | win {100*(x.fwd>0).mean():.1f}%")
a = T[T.RUN | T.HIGH50]; b = T[~(T.RUN | T.HIGH50)]; g = (b.groupby("yr").fwd.mean() - a.groupby("yr").fwd.mean())
P(f"  not-overbought minus overbought, raw: {100*(b.fwd.mean()-a.fwd.mean()):+.3f}% per 5-day trade; positive in {int((g>0).sum())}/{len(g)} years; relative to S&P: {100*(b.rel.mean()-a.rel.mean()):+.3f}; within-day: {100*(b["xs"].mean()-a["xs"].mean()):+.3f}")
P(f"  same-close entry instead of next close (HIGH50): {100*Z[Z.HIGH50].fwd0.mean():+.3f} v all {100*Z.fwd0.mean():+.3f}; day after the signal alone: {100*Z[Z.HIGH50].d1.mean():+.3f} v all {100*Z.d1.mean():+.3f}")
P(f"  shorting it: HIGH50 raw 5d mean {100*Z[Z.HIGH50].fwd.mean():+.3f} is still above zero - no short; typical share round-trip cost 0.05-0.10% is the size of the whole gap v S&P ({100*Z[Z.HIGH50].rel.mean():+.3f})")
print("\n".join(L)); open("runs/research/checker416/jobB.txt", "w").write("\n".join(L))
