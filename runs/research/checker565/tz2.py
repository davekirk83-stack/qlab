import sys; sys.path.insert(0,'runs/research/checker565')
import io,contextlib
with contextlib.redirect_stdout(io.StringIO()):
    from chk import *
d=df.copy(); d['rng']=(d.high-d.low)/d.close*1e4
x=d[(d.index.year>=2020)&(d.index.weekday<5)]
tm=x.index.hour*60+x.index.minute
sel=x[(tm>=23*60+35)|(tm<=12)]
g=sel.groupby(sel.index.strftime('%H:%M')).agg(n=('close','size'),vol=('vol','mean'),rng=('rng','mean'))
print(g.loc[['23:35','23:40','23:44','23:45','23:46','23:50','23:58','23:59','00:00','00:01','00:02','00:05','00:10','00:12']].round(2))
# 2020+ TSE days vs non-TSE weekdays (holiday) range at 00:00
td=set(tdays)
x2=x[(x.index.strftime('%H:%M')=='00:00')]
isT=x2.index.normalize().isin(list(td))
print('00:00 bar rng TSE days',x2[isT].rng.mean().round(2),'vol',x2[isT].vol.mean().round(3),'| non-TSE weekdays',x2[~isT].rng.mean().round(2),x2[~isT].vol.mean().round(3))
# SQ days: gross move first 5 min abs vs others (2020+)
rows=[]
for dd,(mj,f) in sq.items():
    if dd.year<2020: continue
    try: rows.append((dd,abs(df.at[dd+pd.Timedelta(minutes=4),'close']-df.loc[:dd-pd.Timedelta(minutes=1)].close.iloc[-1])/df.at[dd+pd.Timedelta(minutes=4),'close']*1e4))
    except Exception as e: pass
print('SQ abs 0-5min move bp mean',np.mean([r for _,r in rows]).round(1),len(rows))
oth=[]
for dd in tdays:
    if dd.year>=2020 and dd not in sq and dd<=pd.Timestamp('2026-11-25'):
        try: oth.append(abs(df.at[dd+pd.Timedelta(minutes=4),'close']-df.loc[:dd-pd.Timedelta(minutes=1)].close.iloc[-1])/df.at[dd+pd.Timedelta(minutes=4),'close']*1e4)
        except: pass
print('other abs',np.mean(oth).round(1),len(oth))
# SQ-day list with trade detail for major, 2020+
for dd,(mj,f) in sq.items():
    if mj:
        r=run(dd)
        if not isinstance(r,str): print(dd.date(),round(r-5,1))
