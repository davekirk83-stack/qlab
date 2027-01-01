"""Doc 540: sunshine/mood. Rules: runs/research/sunshine540/RULES.md (committed before run)."""
import pandas as pd, numpy as np, requests, os, sys
D='/home/claude/qlab'
CITY={'NY':(40.71,-74.01,'America/New_York',8),'LON':(51.51,-0.13,'Europe/London',7),
      'FRA':(50.11,8.68,'Europe/Berlin',8),'PAR':(48.86,2.35,'Europe/Paris',8),'TYO':(35.68,139.69,'Asia/Tokyo',8)}
MK={'SPX':'NY','NDX':'NY','DJI':'NY','RUT':'NY','FTSE':'LON','DAX':'FRA','CAC':'PAR','N225':'TYO'}
COST={'SPX':1.5,'NDX':1.5,'DJI':1.5,'RUT':1.5,'FTSE':2,'DAX':2,'CAC':2,'N225':2}
def weather(c):
    import time
    f=f'{D}/data_weather/{c}_cloud.csv'
    if os.path.exists(f): return pd.read_csv(f,index_col=0,parse_dates=True)
    la,lo,tz,h=CITY[c]; out=[]; os.makedirs(f'{D}/data_weather/chunks',exist_ok=True)
    for y in range(2000,2027):
        cf=f'{D}/data_weather/chunks/{c}_{y}.csv'
        if os.path.exists(cf): out.append(pd.read_csv(cf,parse_dates=['t'])); continue
        for k in range(12):
            try:
                r=requests.get('https://archive-api.open-meteo.com/v1/archive',params=dict(latitude=la,longitude=lo,start_date=f'{y}-01-01',end_date=f'{y}-12-31' if y<2026 else '2026-12-30',hourly='cloud_cover',timezone=tz),timeout=90)
                if r.status_code==200: break
                time.sleep(30*(k+1))
            except Exception as e: time.sleep(20*(k+1))
        else: raise SystemExit(f'fetch failed {c} {y}')
        j=r.json()['hourly']; df=pd.DataFrame({'t':pd.to_datetime(j['time']),'c':j['cloud_cover']}); df.to_csv(cf,index=False); out.append(df); time.sleep(3)
    w=pd.concat(out); w['d']=w.t.dt.normalize(); w['h']=w.t.dt.hour
    s=w[(w.h>=h-2)&(w.h<=h-1)].groupby('d').c.mean().rename('cloud')   # two hours before the open hour
    s.to_frame().to_csv(f); return s.to_frame()
def load(m):
    d=pd.read_csv(f'{D}/data_daily/{m}.csv',index_col=0); d.index=pd.to_datetime(d.index,utc=True).tz_localize(None).normalize()
    d['r']=np.log(d.close/d.open)*1e4
    w=weather(MK[m]); x=d.join(w,how='inner').dropna(subset=['r','cloud'])
    x['sun']=np.where(x.cloud<=30,1,np.where(x.cloud>=70,-1,0)); x['mon']=x.index.month; x['yr']=x.index.year
    return x
def t(a): 
    a=np.asarray(a); return a.mean()/(a.std(ddof=1)/np.sqrt(len(a))) if len(a)>2 else np.nan
def contrast(x):
    y=x.copy(); y['rd']=y.r-y.groupby('mon').r.transform('mean')   # season control
    s=y[y.sun==1].rd; c=y[y.sun==-1].rd
    diff=s.mean()-c.mean(); se=np.sqrt(s.var()/len(s)+c.var()/len(c)); return diff,diff/se,len(s),len(c)
def perm(x,n=2000,seed=1):
    rng=np.random.default_rng(seed); y=x[x.sun!=0].copy(); y['rd']=y.r-y.groupby('mon').r.transform('mean')
    obs=y[y.sun==1].rd.mean()-y[y.sun==-1].rd.mean(); cnt=0
    g=[(i.values,y.sun.values[i.values]) for _,i in pd.Series(np.arange(len(y))).groupby(y.mon.values)]
    rd=y.rd.values
    for _ in range(n):
        lab=np.empty(len(y))
        for idx,l in g: lab[idx]=rng.permutation(l)
        cnt+= (rd[lab==1].mean()-rd[lab==-1].mean())>=obs
    return (cnt+1)/(n+1)
def ruleA(x,m):
    z=x[x.sun==1]; return z.r-COST[m]
out=[]
def P(*a):
    s=' '.join(str(i) for i in a); print(s); out.append(s)
allA={}
for m in ['SPX','NDX','DJI','RUT','FTSE','DAX','CAC','N225']:
    x=load(m); tr=x[x.yr<=2012]; te=x[x.yr>=2013]; h1=te[te.yr<=2019]; h2=te[te.yr>=2020]
    P(f'== {m} ({MK[m]}) rows {len(x)} {x.index[0].date()}..{x.index[-1].date()}; sunny share {np.mean(x.sun==1):.2f} cloudy {np.mean(x.sun==-1):.2f}')
    for nm,z in [('TRAIN',tr),('TEST',te),('TEST a 2013-19',h1),('TEST b 2020-26',h2)]:
        d,tt,ns,nc=contrast(z); a=ruleA(z,m)
        P(f'  {nm:15s} sunny-cloudy (season-adj) {d:+6.2f}bp t {tt:+5.2f} (n {ns}/{nc}) | RuleA net/trade {a.mean():+6.2f}bp t {t(a):+5.2f} hit {np.mean(a>0):.2f} | all-days {z.r.mean():+5.2f}bp')
    if m in('SPX','FTSE','DAX','CAC','N225'): P(f'  permutation p (TEST, within-month shuffle): {perm(te[te.sun!=0] if False else te):.3f}')
    allA[m]=ruleA(te,m)
open(f'{D}/runs/research/sunshine540/out.txt','w').write('\n'.join(out)+'\n')
