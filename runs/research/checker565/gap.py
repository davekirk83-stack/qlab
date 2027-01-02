import sys; sys.path.insert(0,'runs/research/checker565')
import io,contextlib
with contextlib.redirect_stdout(io.StringIO()):
    from chk import *
print(df.groupby(df.index.year).size().to_string())
x=df[(df.index.year>=2015)&(df.index.year<=2017)]
print(x.groupby(x.index.to_period('M')).size().to_string())
# hours present on 2015-2017 days
print(x.groupby(x.index.hour).size().to_string())
# majors: reason per skip
for d,(mj,f) in sq.items():
    if not mj: continue
    r=run(d)
    if isinstance(r,str):
        w=df.loc[d-pd.Timedelta(days=1):d+pd.Timedelta(days=1)]
        print(d.date(),'fri',f.date(),r,'bars +-1d',len(w),'first/last on day',df.loc[d:d+pd.Timedelta(hours=23)].index.min())
# SQ date rule vs holidays
print([ (f.date(),d.date()) for d,(mj,f) in sq.items() if d!=f])
# 2nd Fridays in N225 data but holiday check: days where Friday missing in N225 while bars show cash session activity
