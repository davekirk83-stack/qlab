"""Doc 434 - do our index dip books do worse when companies cannot buy their own shares? (The Market Ear, 22 Dec 2026, sent by DK: about 32% of S&P 500
companies in buyback blackout now, rising to nearly all by mid-January.) Rules fixed before the run.
BLACKOUT (the usual desk convention, about six weeks before results until just after): 15 Dec-25 Jan, 15 Mar-25 Apr, 15 Jun-25 Jul, 15 Sep-25 Oct. Else OPEN.
TRADES the dip books' own lists from doc 426 (runs/research/badweek_flag_trades.csv.gz: RSI4, RSI4D, IBS, TT; 3bp + financing), by entry date.
Also the plain index: S&P 500 average daily move and share of days down more than 1%, blackout v open, 2000-26.
A FINDING = blackout v open differs by t above 2 across years on S&P + Nasdaq and the same sign on all 16."""
import numpy as np, pandas as pd
T = pd.read_csv("runs/research/badweek_flag_trades.csv.gz", parse_dates=["t"]); md = T.t.dt.month * 100 + T.t.dt.day
bo = lambda md: (md >= 1215) | (md <= 125) | ((md >= 315) & (md <= 425)) | ((md >= 615) & (md <= 725)) | ((md >= 915) & (md <= 1025)); T["bo"] = bo(md); T["yr"] = T.t.dt.year
for lab, mk in (("S&P+Nasdaq", ["SPX", "NDX"]), ("all 16", None)):
    print("==", lab)
    for b in ("RSI4", "RSI4D", "IBS", "TT"):
        x = T[(T.book == b) & (T.mkt.isin(mk) if mk else True)]; a, o = x[x.bo], x[~x.bo]; d = (a.groupby("yr").r.mean() - o.groupby("yr").r.mean()).dropna()
        print(f"  {b:6s} blackout n {len(a):5d} {1e4*a.r.mean():+6.1f}bp win {100*(a.r>0).mean():3.0f}% | open n {len(o):5d} {1e4*o.r.mean():+6.1f}bp win {100*(o.r>0).mean():3.0f}% | gap by year {1e4*d.mean():+6.1f}bp t {d.mean()/(d.std()/len(d)**.5):+.2f} yrs+ {(d>0).sum()}/{len(d)}")
c = pd.read_csv("data_daily/SPX.csv", index_col=0); c.index = pd.to_datetime(c.index, utc=True).tz_localize(None).normalize(); r = c.close.pct_change().dropna(); m = pd.Series(bo(r.index.month * 100 + r.index.day), index=r.index)
d = (r[m].groupby(r[m].index.year).mean() - r[~m].groupby(r[~m].index.year).mean()).dropna()
print(f"== S&P 500 daily: blackout {1e4*r[m].mean():+.1f}bp a day, {100*(r[m]<-0.01).mean():.1f}% of days down more than 1% | open {1e4*r[~m].mean():+.1f}bp, {100*(r[~m]<-0.01).mean():.1f}% | gap by year {1e4*d.mean():+.1f}bp t {d.mean()/(d.std()/len(d)**.5):+.2f}; share of days in blackout {100*m.mean():.0f}%")
