"""Doc 565 supplementary (NOT registered, post-hoc, labelled so): daily Yahoo N225 2000-2026, fade of the SQ-day gap (open vs prev close), open->close, 3bp cost each way-rolled (5bp round trip)."""
import pandas as pd, numpy as np, sys
sys.path.insert(0,'src/research'); import sq_nikkei as S
n=pd.read_csv('data_daily/N225.csv',index_col=0); n.index=pd.to_datetime(n.index,utc=True).tz_localize(None).normalize()
n['gap']=n.open/n.close.shift()-1; n['oc']=n.close/n.open-1
td=set(n.index)
n=n.dropna(); n=n[n.gap!=0]
sq=S.sq_dates(td,2000,2026); major={pd.Timestamp(d):m for d,m in sq}
n['sq']=n.index.isin(list(major)); n['major']=[major.get(i,False) for i in n.index]
n['ret_bp']=-np.sign(n.gap)*n.oc*1e4-5
n['year']=n.index.year
def st(x,l):
    t=x.mean()/(x.std(ddof=1)/np.sqrt(len(x))); print(f'{l}: n {len(x)} net {x.mean():+.1f}bp t {t:.2f} hit {(x>0).mean()*100:.0f}% worst {x.min():+.0f}')
for l,m in (('MAJOR SQ all',n.major),('MAJOR 2000-12',n.major&(n.year<=2012)),('MAJOR 2013-19',n.major&n.year.between(2013,2019)),('MAJOR 2020-26',n.major&(n.year>=2020)),
            ('any SQ all',n.sq),('any SQ 2000-12',n.sq&(n.year<=2012)),('any SQ 2013-19',n.sq&n.year.between(2013,2019)),('any SQ 2020-26',n.sq&(n.year>=2020)),
            ('other days all',~n.sq),('other Fridays',~n.sq&(n.index.weekday==4)),('other days 2020-26',~n.sq&(n.year>=2020))):
    st(n[m].ret_bp,l)
print('major by year:',n[n.major].groupby('year').ret_bp.mean().round(0).to_dict())
