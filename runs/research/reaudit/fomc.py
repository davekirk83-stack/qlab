import re, sys, numpy as np, pandas as pd
lst=[l.split()[0] for l in open("runs/fomc_dates.txt") if l.strip() and not l.startswith("#") and "(U)" not in l]
F=sorted(set(pd.to_datetime(lst))|{pd.Timestamp("2026-10-28"),pd.Timestamp("2026-12-09")}); print("FOMC dates",len(F),F[0].date(),F[-1].date())
def ld(n):
    d=pd.read_csv(f"data_daily/{n}.csv",index_col=0); d.index=pd.to_datetime(d.index,utc=True).tz_convert(None).normalize(); return d.close.astype(float)
def st(v):
    v=pd.Series(v).dropna(); return f"n {len(v):3d} {v.mean():+6.1f}bp t {v.mean()/v.std()*np.sqrt(len(v)):+4.1f} win {(v>0).mean():.0%}" if len(v)>5 else f"n {len(v)}"
allr=[]
for n in ("SPX","NDX","DJI","RUT"):
    c=ld(n); r=c.pct_change()*1e4-1.0-1.9; x=r.reindex(pd.DatetimeIndex(F)).dropna(); allr.append(x.rename(n)); y=x.index.year
    print(f"{n}: all {st(x)} | 2000-11 {st(x[y<=2011])} | 2012-19 {st(x[(y>=2012)&(y<=2019)])} | 2020-26 {st(x[y>=2020])} | 2024-26 {st(x[y>=2024])} | every day {r.mean():+.1f}bp")
A=pd.concat(allr,axis=1); m=A.mean(axis=1); y=m.index.year
print(f"four-index average per meeting: all {st(m)} | 2000-11 {st(m[y<=2011])} | 2012-19 {st(m[(y>=2012)&(y<=2019)])} | 2020-26 {st(m[y>=2020])} | 2024-26 {st(m[y>=2024])}")
print("by year (bp sum of the average):"," ".join(f"{k}:{v:+.0f}" for k,v in m.groupby(y).sum().items())); cum=m.cumsum(); print("worst run of meetings:",round((cum-cum.cummax()).min()),"bp; worst single",round(m.min()),"bp; years positive",int((m.groupby(y).sum()>0).sum()),"of",m.groupby(y).ngroups)
# paper's window on QQQ 1-minute
x=pd.read_csv("data_alpaca/QQQ_1m.csv.gz",index_col=0); x.index=pd.to_datetime(x.index,utc=True,format="ISO8601"); ny=x.index.tz_convert("America/New_York"); x["d"]=ny.normalize().tz_localize(None); x["m"]=ny.hour*60+ny.minute
p14=x[x.m==840].groupby("d").open.first(); p1355=x[x.m==835].groupby("d").close.last(); days=sorted(p14.index)
out=[]
for f in F:
    if f in p1355.index:
        prev=[d for d in days if d<f]
        if prev and prev[-1] in p14.index: out.append(((p1355[f]/p14[prev[-1]]-1)*1e4-1.0-1.9,f))
v=pd.Series([a for a,_ in out],index=[b for _,b in out]); yy=v.index.year
print(f"Paper's window (14:00 the day before to 13:55 on the day), QQQ 2016-26: {st(v)} | 2016-20 {st(v[yy<=2020])} | 2021-26 {st(v[yy>=2021])} | 2024-26 {st(v[yy>=2024])}")
# control: same window on all other days
ctl=[]
for i in range(1,len(days)):
    d=days[i]
    if d in p1355.index and days[i-1] in p14.index and d not in set(F): ctl.append((p1355[d]/p14[days[i-1]]-1)*1e4-2.9)
print("same window on ordinary days:",st(ctl))
