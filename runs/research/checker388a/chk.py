import pandas as pd, numpy as np
H=pd.read_csv('../../../data_macro/btc_hashrate_mempool.csv')
print('hash rows',len(H),'dups',H.date.duplicated().sum(),'nonpos',(H.avgHashrate<=0).sum(),'nan',H.avgHashrate.isna().sum())
H['date']=pd.to_datetime(H.date); H=H.drop_duplicates('date').set_index('date').avgHashrate
full=pd.date_range(H.index.min(),H.index.max()); print('missing days',len(full.difference(H.index)), list(full.difference(H.index))[:10])
H=H.reindex(full).interpolate()
r=H.pct_change(); print('big daily jumps >40%:',(r.abs()>.4).sum(), r[r.abs()>.4].head(5).to_dict())
h30=H.rolling(30).mean(); h60=H.rolling(60).mean()
C=(h30<h60); valid=h60.notna()
ev=C.shift(1).eq(True)&C.eq(False)&h60.shift(1).notna()
evd=list(ev[ev].index); print('events',len(evd),[d.date().isoformat() for d in evd])
def load(f):
    p=pd.read_csv(f,index_col=0); p.index=pd.to_datetime(p.index).tz_localize(None).normalize()
    print(f,'dups',p.index.duplicated().sum(),'nonpos',(p.close<=0).sum(),'nan',p.close.isna().sum(),'missing days',len(pd.date_range(p.index.min(),p.index.max()).difference(p.index)))
    return p.close
END=pd.Timestamp('2026-11-06')
splits={'TRAIN':('2014-12-01','2019-12-31'),'TEST':('2020-01-01','2026-11-06'),'TEST_A':('2020-01-01','2022-12-31'),'TEST_B':('2023-01-01','2026-11-06')}
def trades(px,dates):
    out=[];busy=None
    for d in sorted(dates):
        e=d+pd.Timedelta(days=1)
        if busy is not None and e<=busy: continue   # event while open ignored (event day d<=exit)
        x=e+pd.Timedelta(days=90)
        if x>END or e not in px.index or x not in px.index: continue
        out.append((e,np.log(px[x]/px[e])-.002)); busy=x
    return out
def stats(tr,name):
    for s,(a,b) in splits.items():
        t=[v for e,v in tr if pd.Timestamp(a)<=e<=pd.Timestamp(b)]
        if not t: print(name,s,'n=0');continue
        t=np.array(t); tt=t.mean()/(t.std(ddof=1)/np.sqrt(len(t))) if len(t)>1 else np.nan
        print(f"{name} {s} n={len(t)} mean={t.mean()*1e4:.0f}bp hit={np.mean(t>0):.2f} worst={t.min()*100:.1f}% t={tt:.2f}")
def uncond(px):
    x=px.index+pd.Timedelta(days=90); ok=pd.Series(x,index=px.index)
    ret={}
    for e,xx in zip(px.index,x):
        if xx<=END and xx in px.index: ret[e]=np.log(px[xx]/px[e])-.002
    ret=pd.Series(ret)
    for s,(a,b) in splits.items():
        r_=ret[(ret.index>=a)&(ret.index<=b)]; print('uncond',s,f'n={len(r_)} mean={r_.mean()*1e4:.0f}bp hit={(r_>0).mean():.2f}')
for nm,f in [('BTC','../../../data_daily/BTC.csv'),('ETH','../../../data_daily/ETH.csv')]:
    px=load(f); print('==',nm); tr=trades(px,evd); stats(tr,nm)
    print('entries',[e.date().isoformat() for e,_ in tr])
    print('trade detail',[(e.date().isoformat(),round(v*100,1)) for e,v in tr])
    uncond(px)
    for sh in (-45,45):
        stats(trades(px,[d+pd.Timedelta(days=sh) for d in evd]),f'{nm} placebo{sh:+d}')
