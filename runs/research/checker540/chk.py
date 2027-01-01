import pandas as pd, numpy as np
from scipy import stats
D='/home/claude/qlab/'
rng=np.random.default_rng(1)
out=[]
def P(*a):
    s=' '.join(str(x) for x in a); print(s); out.append(s)
for mk,wf,cost in [('SPX','NY',1.5),('FTSE','LON',2.0)]:
    d=pd.read_csv(D+f'data_daily/{mk}.csv',index_col=0)
    idx=pd.to_datetime(d.index,utc=True).tz_localize(None).normalize()
    d.index=idx
    w=pd.read_csv(D+f'data_weather/{wf}_cloud_daily.csv'); w['d']=pd.to_datetime(w['d']); w=w.set_index('d')['cloud']
    d['r']=np.log(d.close/d.open)*1e4
    d['cloud']=w.reindex(d.index)
    P(mk,'rows',len(d),'dup dates',d.index.duplicated().sum(),'missing cloud',d.cloud.isna().sum(),'range',d.index[0].date(),d.index[-1].date(),'zero-range rows',(d.r==0).sum())
    d=d.dropna(subset=['r','cloud'])
    d['m']=d.index.month; d['y']=d.index.year
    d['adj']=d.r-d.groupby('m').r.transform('mean')
    d['S']=d.cloud<=30; d['C']=d.cloud>=70
    def seg(name,x,perm=False):
        s=x[x.S]; c=x[x.C]
        t=stats.ttest_ind(s.adj,c.adj,equal_var=False)
        t1=s.adj.mean()-c.adj.mean()
        ra=s.r-cost
        P(f'{mk} {name}: nS={len(s)} nC={len(c)} T1={t1:.3f}bp t={t.statistic:.3f} | RuleA mean net={ra.mean():.3f}bp n={len(ra)} (raw sunny {s.r.mean():.3f}, cloudy {c.r.mean():.3f})')
        if perm:
            y=x[x.S|x.C]; lab=y.S.values; a=y.adj.values; mm=y.m.values
            cnt=0
            groups=[np.where(mm==k)[0] for k in range(1,13)]
            for _ in range(2000):
                l=lab.copy()
                for g in groups: l[g]=rng.permutation(lab[g])
                if a[l].mean()-a[~l].mean()>=t1: cnt+=1
            P(f'  perm p (one-sided >=) = {(cnt+1)/2001:.4f}')
    seg('TRAIN',d[d.y<=2012]); te=d[d.y>=2013]
    seg('TEST',te,perm=(mk=='SPX')); seg('TEST13-19',te[te.y<=2019]); seg('TEST20-26',te[te.y>=2020])
open(D+'runs/research/checker540/RESULT.txt','w').write('\n'.join(out)+'\n')
