import pandas as pd, numpy as np
cs=pd.read_csv('data_macro/BAA10Y.csv'); cs.columns=['d','v']
cs['v']=pd.to_numeric(cs.v,errors='coerce'); cs=cs.dropna(); cs['d']=pd.to_datetime(cs.d)
cs=cs.set_index('d').v
d=cs-cs.shift(10)
sd=d.rolling(250,min_periods=250).std().shift(1)
z=d/sd
def spx_load():
    s=pd.read_csv('data_hist/SPX_yahoo.csv',usecols=['Date','Close']); s['Date']=pd.to_datetime(s.Date,utc=True).dt.tz_localize(None).dt.normalize()
    return s.set_index('Date').Close.dropna()
def load(n):
    s=pd.read_csv(f'data_daily/{n}.csv',index_col=0); s.index=pd.to_datetime(s.index,utc=True).tz_localize(None).normalize()
    return s.close.dropna()
spx=spx_load(); spx=spx[spx.index>='1985-01-01']
hi=spx.rolling(50,min_periods=50).max()
def signals(delay=0):
    out=[]
    for t,zz in z.dropna().items():
        if t not in spx.index: # use next spx day on/after? signal needs SPX; use last spx close <=t
            continue
        h=hi.get(t); 
        if pd.isna(h): continue
        p=spx[t]
        if zz>=1.5 and p>=0.97*h: out.append((t,-1))
        elif zz<=-1.5 and p<=0.95*h: out.append((t,1))
    return out
def run(px,sigs,delay=0,H=10,start=None):
    idx=px.index; trades=[]; busy_until=-1
    for t,side in sigs:
        i=idx.searchsorted(t,side='right')+delay  # first day strictly after t
        if i+H>=len(idx)+0 and i+H>len(idx)-1: continue
        if i<=busy_until: continue
        e=i+H
        r=px.iloc[e]/px.iloc[i]-1
        trades.append((idx[i],side,r)); busy_until=e
    return pd.DataFrame(trades,columns=['ent','side','r'])
def stats(tr,px,a,b,label):
    t=tr[(tr.ent>=a)&(tr.ent<=b)]
    base=(px.shift(-10)/px-1)[(px.index>=a)&(px.index<=b)].dropna().mean()
    out={}
    for sd_ in (-1,1):
        x=t[t.side==sd_]
        if len(x)==0: print(label,sd_,'n0');continue
        net=x.side*x.r-0.0003
        ex=x.side*(x.r-base)
        tt=net.mean()/(net.std()/np.sqrt(len(net))) if len(net)>1 else np.nan
        print(f"{label:10s} {'SHORT' if sd_<0 else 'LONG '} n={len(x):3d} net={net.mean()*1e4:8.1f}bp hit={(net>0).mean():.2f} t={tt:5.2f} worst={net.min()*1e4:8.0f}bp base={base*1e4:6.1f} excess={ex.mean()*1e4:7.1f}")
periods=[('TRAIN','1986-01-01','2005-12-31'),('TEST','2006-01-01','2026-12-31'),('H1','2006-01-01','2015-12-31'),('H2','2016-01-01','2026-12-31')]
sg=signals()
print('n signals',len(sg), 'short',sum(s==-1 for _,s in sg),'long',sum(s==1 for _,s in sg))
for dl in (0,1):
    print('--- extra delay',dl)
    tr=run(spx,sg,dl)
    for n,a,b in periods: stats(tr,spx,a,b,n)
print('--- no one-at-a-time (all signals independent)')
# overlap check
tr=run(spx,sg,0)
print('trades',len(tr))
for n in ['NDX','DAX','FTSE','N225']:
    px=load(n); tr=run(px,sg,0)
    stats(tr,px,'2006-01-01','2026-12-31',n)
# data checks
print('cs last',cs.index[-1],'missing-vs-spx days',len(set(spx.index[spx.index>='1986'])-set(cs.index)),'cs days not spx',len(set(cs.index)-set(spx.index)))
print(z.dropna().loc['2006':].describe())
