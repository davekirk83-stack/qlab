import pandas as pd, numpy as np
from rebuild import score
c=pd.read_csv('events_crypto.csv.gz',parse_dates=['week','entry_day']); i=pd.read_csv('events_indices.csv.gz',parse_dates=['week','entry_day'])
print('crypto span',c.week.min(),c.week.max(), c.groupby('sym').week.min().to_dict())
def clusters(weeks,gap=4):
    w=np.sort(pd.to_datetime(pd.unique(weeks))); return 1+int((np.diff(w)>np.timedelta64(7*gap,'D')).sum()) if len(w) else 0
# 1
e=c[(c.LOSS==1)&(c.trend==1)&c.r4.notna()]
print('\n1. LOSS against: n',len(e),'weeks',e.week.nunique(),'clusters(gap>4w)',clusters(e.week),'coins',e.sym.value_counts().to_dict())
print(e.groupby(e.week.dt.year).agg(n=('r4','size'),weeks=('week','nunique'),r4=('r4','mean')).round(3))
for wk in (False,True):
    for H in (1,2,4):
        r=score(c,'LOSS','against',H,wk); print('weekly' if wk else 'events',H,{k:(round(v,2) if isinstance(v,float) else v) for k,v in r.items()})
# week-level: one obs/week, excess over the all-coin mean of the same year; non-overlapping clusters
ew=e.groupby('week').r4.mean(); print('weekly mean r4 %.2f  sd %.2f  naive t vs 0: %.2f'%(100*ew.mean(),100*ew.std(),ew.mean()/ew.std()*np.sqrt(len(ew))))
# baseline that matters: uptrend weeks without the event
up=c[(c.trend==1)&c.r4.notna()]; print('uptrend weeks r4 mean %.2f (n %d); all weeks %.2f'%(100*up.r4.mean(),len(up),100*c.r4.mean()))
py=(up.groupby(up.week.dt.year).r4.mean()-e.groupby(e.week.dt.year).r4.mean()).dropna(); print('edge v uptrend-week baseline per year',(100*py).round(2).to_dict(),'t',round(py.mean()/py.std()*np.sqrt(len(py)),2))
# cluster-level: mean per cluster
w=np.sort(ew.index.values); cid=np.r_[0,np.cumsum(np.diff(w)>np.timedelta64(28,'D'))]; cm=pd.Series(ew.loc[w].values).groupby(cid).mean()
print('cluster means r4: n %d mean %.2f t vs 0 %.2f; share negative %.2f'%(len(cm),100*cm.mean(),cm.mean()/cm.std()*np.sqrt(len(cm)),(cm<0).mean()))
# excluding pre-2020 BTC-only
# 2
print('\n2. BREAK with trend on volume')
for wk in (False,True):
    r=score(c,'BREAK','with_vol',2,wk); print({k:(round(v,2) if isinstance(v,float) else v) for k,v in r.items()})
e=c[(c.BREAK==1)&(c.trend==1)&(c.volr>1.5)&c.r2.notna()]; print('clusters',clusters(e.week,2)); print(e.groupby(e.week.dt.year).agg(n=('r2','size'),weeks=('week','nunique'),r2=('r2','mean')).round(3))
# 3
print('\n3. indices RECLAIM')
for cut in ('all','against'):
  for wk in (False,True):
    r=score(i,'RECLAIM',cut,2,wk); r.pop('peryear'); print(cut,'weekly' if wk else 'events',{k:(round(v,2) if isinstance(v,float) else v) for k,v in r.items()})
e=i[(i.RECLAIM==1)&i.r2.notna()]; print('distinct weeks',e.week.nunique(),'clusters gap>2w',clusters(e.week,2),'events per week dist',e.groupby('week').size().describe().round(2).to_dict())
# excess vs same-week cross-index mean (pure index-specific effect)
x=i[i.r2.notna()].copy(); x['wm']=x.groupby('week').r2.transform('mean'); ee=x[x.RECLAIM==1]; d=(ee.r2-ee.wm).groupby(ee.week).mean()
print('RECLAIM 2w excess over same-week all-index mean: %.3f%% t(weeks) %.2f'%(100*d.mean(),d.mean()/d.std()*np.sqrt(len(d))))
# 4 entry-day check
i['gap']=(i.entry_day-i.week).dt.days; c['gap']=(c.entry_day-c.week).dt.days
print('\n4. entry day gap after week label (days): indices',i.gap.value_counts().head(5).to_dict(),'crypto',c.gap.value_counts().head(3).to_dict())
# 5
print('\n5. indices LOSS all 2wk'); r=score(i,'LOSS','all',2); print({k:v for k,v in r.items() if k!='peryear'}); 
x=i[i.r2.notna()]; e=x[x.LOSS==1]; y=x.week.dt.year
t=pd.DataFrame({'n':e.groupby(e.week.dt.year).size(),'ev':100*e.groupby(e.week.dt.year).r2.mean(),'base':100*x.groupby(y).r2.mean()}); t['edge']=t.base-t.ev; print(t.round(2).to_string())
print('pooled: ev %.3f base %.3f ; event-weighted within-year edge %.3f ; equal-year edge %.3f'%(100*e.r2.mean(),100*x.r2.mean(),(t.edge*t.n).sum()/t.n.sum(),t.edge.mean()))
print('between-year part (events over-weight years whose baseline is): %.3f vs overall base %.3f'%((t.base*t.n).sum()/t.n.sum(),100*x.r2.mean()))
