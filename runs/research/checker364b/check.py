import pandas as pd, numpy as np
pd.set_option('display.width',200)
def load(p):
    d=pd.read_csv(p,index_col=0)
    d.columns=[c.lower() for c in d.columns]
    if 'ts' in d.columns: d=d.set_index('ts')
    d.index=pd.to_datetime(d.index,utc=True)
    return d
def norm(d):
    # date = local exchange date: use UTC date (04:00/05:00/14:30 UTC all same day)
    d=d.copy(); d.index=d.index.tz_convert('UTC').normalize().tz_localize(None)
    return d
T=norm(load('data_daily/TNOTE.csv')); S=norm(load('data_daily/SPX.csv'))
I=norm(pd.read_csv('data_alpaca/IEF_1day.csv.gz').assign(ts=lambda x:pd.to_datetime(x.ts,utc=True)).set_index('ts'))
L=norm(pd.read_csv('data_alpaca/TLT_1day.csv.gz').assign(ts=lambda x:pd.to_datetime(x.ts,utc=True)).set_index('ts'))
for n,d in [('T',T),('S',S),('I',I),('L',L)]:
    print(n,len(d),d.index.min().date(),d.index.max().date(),'dups',d.index.duplicated().sum(),'sorted',d.index.is_monotonic_increasing,'nan',d.close.isna().sum())
COST=1.5
def lastdays(d,pos=-1):
    g=d.groupby([d.index.year,d.index.month])
    return g
def stats(x,label,cost=COST):
    x=x.dropna()*1e4; n=x-cost
    t=n.mean()/(n.std(ddof=1)/np.sqrt(len(n))) if len(n)>1 else np.nan
    return dict(set=label,n=len(x),gross=x.mean(),net=n.mean(),hit=(n>0).mean()*100,t=t,worst=n.min(),worst_m=n.idxmin().strftime('%Y-%m') if len(n) else '')
def w1(d,col='close'):
    r=d.close.pct_change()
    lm=d.index.to_series().groupby([d.index.year,d.index.month]).transform('max')
    sel=d.index==lm
    s=r[sel]; s.index=s.index.to_period('M'); return s
def w1_oc(d):
    r=d.close/d.open-1
    lm=d.index.to_series().groupby([d.index.year,d.index.month]).transform('max')
    s=r[d.index==lm]; s.index=s.index.to_period('M'); return s
def rows(s,sets,excl=False):
    out=[]
    for lab,(a,b) in sets.items():
        x=s[(s.index>=pd.Period(a))&(s.index<=pd.Period(b))]
        if excl: x=x[~x.index.month.isin([2,5,8,11])]
        out.append(stats(x,lab))
    return pd.DataFrame(out).round(2)
sets={'TRAIN 00-12':('2000-09','2012-12'),'TEST 13-26':('2013-01','2026-11'),'T1 13-19':('2013-01','2019-12'),'T2 20-26':('2020-01','2026-11')}
# last month: is Nov 2026 complete? data ends 11-06 for TNOTE!
print('TNOTE last',T.index[-3:],'SPX last',S.index[-3:])
sT=w1(T)
print('\nTNOTE W1 excl roll months'); print(rows(sT,sets,True))
print('\nTNOTE W1 all months'); print(rows(sT,sets,False))
for n,d in [('IEF',I),('TLT',L)]:
    s=w1(d); 
    print('\n',n,'all months 2016-2026 (first month 2016-01 has no prior day? pct_change gives NaN)');print(rows(s,{'2016-26':('2016-01','2026-11'),'2016-19':('2016-01','2019-12'),'2020-26':('2020-01','2026-11')}))
    print(n,'last bar',d.index[-1].date(),'Nov-2026 last-day sel date',d.index[d.index.to_period('M')=='2026-11'].max().date())
