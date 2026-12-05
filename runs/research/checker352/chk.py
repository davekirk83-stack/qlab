import pandas as pd, numpy as np, pickle, warnings
warnings.filterwarnings('ignore')
from ck import *
m=load_1m(); D1=load_true()
months=lambda a,b:[p.strftime('%Y_%m') for p in pd.period_range(a,b,freq='M')]
D3=load_old(months('2023-12','2025-12')); D4=load_old(months('2020-01','2024-01'))
out=pickle.load(open('trades.pkl','rb'))
pd.set_option('display.width',250)
for k in ['1','2','3','4']:
    t=out[k]
    print(k,'delayed entries:\n',t[t.delay>0][['sig','entry','exit','dir','pts','reason','delay']].to_string())
    print(k,'holds > 1320 min:',(t.mins>1320).sum(), 'pts sum',t[t.mins>1320].pts.sum().round(1))
    print(t[t.mins>1320][['sig','entry','exit','dir','pts','reason','mins']].head(12).to_string())
    print(k,'top 5 trades',t.pts.nlargest(5).round(1).tolist(),'bottom 5',t.pts.nsmallest(5).round(1).tolist())
    print(k,'gap-through stops (loss worse than -50.01):',(t.pts<-50.01).sum(), t[t.pts<-50.01].pts.sum().round(1))
# data checks
for nm,D in [('true',D1),('old2024-25',D3),('old2020-23',D4)]:
    ts=D.ts
    print(nm,'rows',len(D),'dups',ts.duplicated().sum(),'monotonic',ts.is_monotonic_increasing,'off-5m-grid',(ts.dt.minute%5!=0).sum())
    bad=((D.high<D[['open','close']].max(axis=1))|(D.low>D[['open','close']].min(axis=1))|(D.high<D.low)).sum()
    print(' ohlc inconsistent',bad,' zero-range bars',(D.high==D.low).sum(),' vol==0',(D.vol==0).sum())
    g=ts.diff().dt.total_seconds()/60
    print(' gaps: >5m',(g>5).sum(),' 10-55m',((g>5)&(g<60)).sum(),' 60-65m (maint)',((g>=60)&(g<=65)).sum(),' >65m & <2d',((g>65)&(g<2880)).sum(),' >=2d',(g>=2880).sum())
    r=(D.high-D.low)/D.close
    print(' largest bar range %:',(100*r.nlargest(5)).round(2).tolist(), ts[r.nlargest(5).index].astype(str).tolist())
    j=(D.open-D.close.shift()).abs()/D.close
    cont=g==5
    print(' largest open-vs-prev-close jump on contiguous bars (pts):',(D.open-D.close.shift()).abs()[cont].nlargest(5).round(2).tolist(), ts[(D.open-D.close.shift()).abs()[cont].nlargest(5).index].astype(str).tolist())
print('true: buy+sell==vol share',((D1.buy+D1.sell)==D1.vol).mean(),' buy+sell>vol',((D1.buy+D1.sell)>D1.vol).sum(),' mean (buy+sell)/vol',((D1.buy+D1.sell)/D1.vol).mean())
print('true: delta col overflow rows',(D1.delta>2**31).sum(),' delta col == buy-sell where small',((D1.delta==D1.d)|(D1.delta-2**32==D1.d)).mean())
print('true: prices on 0.25 grid',((D1[['open','high','low','close']]*4)%1==0).all().all())
# old files vs 1m aggregation
mm=m.set_index('ts'); a=mm.resample('5min').agg({'open':'first','high':'max','low':'min','close':'last'}).dropna()
x=D3.set_index('ts').join(a,rsuffix='_m',how='inner')
print('old 5m vs 1m-resampled: matched',len(x),'of',len(D3),'; mean|close diff|',(x.close-x.close_m).abs().mean(),' median',(x.close-x.close_m).abs().median(),' mean high-high_m',(x.high-x.high_m).mean(),' mean low-low_m',(x.low-x.low_m).mean(),' mean spread col',D3.spread.mean())
x4=D4.set_index('ts').join(a,rsuffix='_m',how='inner'); print('2020-23: matched',len(x4),'of',len(D4),' mean|close diff|',(x4.close-x4.close_m).abs().mean())
# basis futures vs CFD
y=D1.set_index('ts').join(a,rsuffix='_m',how='left'); b=(y.close-y.close_m)
print('true-flow 5m bars with no CFD 5m match',b.isna().sum(),'of',len(y)); 
print('basis by month mean/min/max:\n',b.groupby(b.index.to_period('M')).agg(['mean','min','max','std']).round(1).to_string())
db=b.dropna().diff().abs(); print('largest bar-to-bar basis jumps',db.nlargest(8).round(1).to_dict())
# 1m checks
g=m.ts.diff().dt.total_seconds()/60
print('1m rows',len(m),'dups 0; gaps >1d:',(g>1440*1).sum()); 
gg=m[(g>3*1440)]; print('1m gaps >3 days start-after:',[(str(m.ts[i-1]),str(m.ts[i])) for i in gg.index][:40])
r=(m.high-m.low); print('1m biggest ranges',r.nlargest(8).round(1).tolist(), m.ts[r.nlargest(8).index].astype(str).tolist())
print('1m ohlc inconsistent',((m.high<m[['open','close']].max(axis=1))|(m.low>m[['open','close']].min(axis=1))).sum(),' flat bars share',(m.high==m.low).mean())
# weekday missing days in 1m during 2026-04..11 and 2024-25
days=pd.Series(1,index=m.ts).resample('D').sum()
bd=pd.bdate_range('2020-01-02','2026-11-20'); miss=[d for d in bd if days.get(d,0)<300]
print('weekdays with <300 1m bars:',len(miss)); print([str(d.date()) for d in miss])
d5=pd.Series(1,index=D1.ts).resample('D').sum(); print('true-flow weekdays with <100 5m bars',[ (str(d.date()),int(d5.get(d,0))) for d in pd.bdate_range('2026-04-01','2026-11-20') if d5.get(d,0)<100])
