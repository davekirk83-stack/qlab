import sys; sys.path.insert(0,'runs/research/checker565')
import io,contextlib
with contextlib.redirect_stdout(io.StringIO()):
    from chk import *
d=df.copy(); d['rng']=(d.high-d.low)/d.close*1e4
for yr in (2014,2018,2022,2025):
    x=d[(d.index.year==yr)&(d.index.weekday<5)]
    h=x.groupby([x.index.hour]).agg(n=('close','size'),vol=('vol','mean'),rng=('rng','mean'))
    print(yr);print(h.round(3).T.to_string())
x=d[(d.index.year>=2020)&(d.index.weekday<5)]
m=x[(x.index.hour==23)&(x.index.minute>=50)|(x.index.hour==0)&(x.index.minute<=10)]
g=m.groupby([m.index.hour,m.index.minute]).agg(n=('close','size'),vol=('vol','mean'),rng=('rng','mean'))
print(g.round(3).to_string())
# bars per year / per day coverage around 00:00-00:10 on TSE days
for y in range(2013,2027):
    td=[t for t in tdays if t.year==y and t<=pd.Timestamp('2026-11-27')]
    have=sum(1 for t in td if (t+pd.Timedelta(minutes=4)) in df.index)
    haveref=sum(1 for t in td if len(df.loc[t-pd.Timedelta(hours=1):t-pd.Timedelta(minutes=1)])>0)
    print(y,len(td),'bar0004',have,'ref',haveref)
