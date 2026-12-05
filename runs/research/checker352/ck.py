import pandas as pd, numpy as np, glob, sys, pickle
R='/home/claude/qlab-git/'
NY='America/New_York'
P=dict(atr=20,cb=5,maxc=4.0,minexp=1.25,mincp=0.5,minds=0.05,tmult=40.0,stop=50.0,tact=47.0,toff=27.5,
       maxd=5,cool=5,fast=36,slow=72,minre=1.3,tick=0.25)

def load_1m():
    a=pd.concat([pd.read_csv(f,parse_dates=['ts']) for f in sorted(glob.glob(R+'data_dukas/USATECHIDXUSD_*1m.csv.gz'))])
    a=a.drop_duplicates('ts').sort_values('ts').reset_index(drop=True)
    return a
def load_true():
    d=pd.read_csv(R+'data_nq_cache/nq_true_delta_5m.csv.gz')
    d['ts']=pd.to_datetime(d.ts_recv,utc=True).dt.tz_localize(None)
    d['d']=d.buy-d.sell
    return d
def load_old(months):
    d=pd.concat([pd.read_csv(R+'data_nq_cache/nq_5m_%s.csv.gz'%m) for m in months])
    d['ts']=pd.to_datetime(d.ts,utc=True).dt.tz_localize(None)
    d['d']=0
    return d.reset_index(drop=True)

def signals(d,use_delta,f32=False):
    F=np.float32 if f32 else np.float64
    h=d.high.values.astype(np.float64);l=d.low.values.astype(np.float64);c=d.close.values.astype(np.float64);n=len(d)
    tr=np.empty(n);tr[0]=h[0]-l[0]
    tr[1:]=np.maximum(h[1:]-l[1:],np.maximum(np.abs(h[1:]-c[:-1]),np.abs(l[1:]-c[:-1])))
    tr=tr.astype(F)
    L=P['atr'];atr=np.empty(n,dtype=F);atr[0]=tr[0]
    for i in range(1,n):
        if i<L: atr[i]=(atr[i-1]*F(i)+tr[i])/F(i+1)
        elif i==L: atr[i]=F(np.sum(tr[i-L+1:i+1].astype(np.float64))/L)
        else: atr[i]=(atr[i-1]*F(L-1)+tr[i])/F(L)
    kf=F(2.0)/F(P['fast']+1);ks=F(2.0)/F(P['slow']+1)
    ef=np.empty(n,dtype=F);es=np.empty(n,dtype=F);ef[0]=es[0]=F(c[0]);cf=c.astype(F)
    for i in range(1,n):
        ef[i]=cf[i]*kf+ef[i-1]*(F(1)-kf); es[i]=cf[i]*ks+es[i-1]*(F(1)-ks)
    bull=(c>ef)&(c>es)&(ef>es); bear=(c<ef)&(c<es)&(ef<es)
    cb=P['cb']
    hs=pd.Series(h);ls=pd.Series(l)
    ch=hs.rolling(cb).max().shift(1).values; cl=ls.rolling(cb).min().shift(1).values
    ratr=np.r_[np.nan,atr[:-1].astype(np.float64)]
    cavg=pd.Series(tr.astype(np.float64)).rolling(cb).mean().shift(1).values
    with np.errstate(all='ignore'):
        cr=np.where(ratr>0,(ch-cl)/ratr,999.0); er=np.where(ratr>0,tr/ratr,0.0)
        rng=h-l; cp=np.where(rng>0,(c-l)/np.where(rng>0,rng,1),0.5)
        re=np.where(cavg>0,rng/cavg,0.0)
        vol=d.vol.values.astype(float); ds=np.where(vol>0,d.d.values/np.where(vol>0,vol,1),0.0)
    coiled=cr<=P['maxc']; ign=er>=P['minexp']
    fu=ds>=P['minds'] if use_delta else True; fd=ds<=-P['minds'] if use_delta else True
    cL=coiled&ign&(c>ch)&(cp>=P['mincp'])&fu
    cS=coiled&ign&(c<cl)&(cp<=1-P['mincp'])&fd
    ok=np.arange(n)>=(L+cb+5)
    pre=re>=P['minre']
    longS=ok&cL&bull&pre; shortS=ok&cS&bear&pre
    return longS,shortS,atr.astype(np.float64),dict(coreL=(ok&cL).sum(),coreS=(ok&cS).sum(),both=(ok&cL&cS).sum())

def run(d,m,use_delta,fav_first=False,f32=False,count_from=None,count_to=None,verbose=False,mode=None,maxdelay=None,excl=None):
    longS,shortS,atr,info=signals(d,use_delta,f32)
    ts=d.ts.values.astype('datetime64[ns]')
    ny=pd.DatetimeIndex(ts).tz_localize('UTC').tz_convert(NY)
    tsec=(ny.hour*3600+ny.minute*60+ny.second).values; dow=ny.dayofweek.values  # Mon=0
    cT=15*3600+55*60;oT=18*3600+5*60
    isclose=(tsec>=cT)&(tsec<cT+300); closed=(tsec>=cT)&(tsec<oT)
    wk=(dow==5)|((dow==6)&(tsec<oT))|((dow==4)&(tsec>=cT))
    sess=~isclose&~closed&~wk
    tdkey=(ny+pd.Timedelta(hours=6)).normalize().tz_localize(None).values
    n=len(d)
    nxt=np.full(n+1,n);
    for i in range(n-1,-1,-1): nxt[i]=i if isclose[i] else nxt[i+1]
    mts=m.ts.values.astype('datetime64[ns]');mo=m.open.values;mh=m.high.values;ml=m.low.values;mc=m.close.values;M=len(m)
    five=np.timedelta64(5,'m')
    cand=np.where(longS|shortS)[0]
    trades=[];lastExit=-999999;exit_time=np.datetime64('1900-01-01');curkey=None;cnt=0
    blocked=dict(sess=0,cool=0,cap=0,inpos=0,nodata=0)
    for i in cand:
        if not sess[i]: blocked['sess']+=1;continue
        if ts[i]+five<exit_time: blocked['inpos']+=1;continue
        if i-lastExit<P['cool']: blocked['cool']+=1;continue
        if tdkey[i]!=curkey: curkey=tdkey[i];cnt=0
        if cnt>=P['maxd']: blocked['cap']+=1;continue
        t0=ts[i]+five
        j=np.searchsorted(mts,t0)
        if j>=M: blocked['nodata']+=1;continue
        if maxdelay is not None and (mts[j]-t0)/np.timedelta64(1,'m')>maxdelay: blocked['nodata']+=1;continue
        if excl is not None and any(a<=ts[i]<b for a,b in excl): continue
        dr=1 if longS[i] else -1
        e=mo[j]; tgt=max(round(atr[i]*P['tmult']/P['tick'])*P['tick'],P['tick'])
        stop=e-dr*P['stop']; tp=e+dr*tgt; best=e; act=False
        fi=nxt[i+1]; Ft=ts[fi] if fi<n else np.datetime64('2200-01-01')
        k=j; res=None
        while k<M:
            if mts[k]>=Ft: res=(mo[k],'daily_close');break
            adv=ml[k] if dr==1 else mh[k]; fav=mh[k] if dr==1 else ml[k]
            ff=fav_first
            if mode=='dir': ff=(mc[k]<mo[k]) if dr==1 else (mc[k]>mo[k])
            path=[mo[k],fav,adv,mc[k]] if ff else [mo[k],adv,fav,mc[k]]
            for pi,p in enumerate(path):
                if dr*(p-stop)<=0:
                    px=p if pi==0 else stop
                    res=(px,'trail_stop' if act else 'hard_stop');break
                if dr*(p-tp)>=0:
                    res=(p if pi==0 else tp,'target');break
                if dr*(p-best)>0:
                    best=p
                    if dr*(best-e)>=P['tact']: act=True
                    if act:
                        ns=best-dr*P['toff']
                        if dr*(ns-stop)>0: stop=ns
            if res: break
            k+=1
        if res is None: k=M-1;res=(mc[k],'end_of_data')
        xt=mts[k]
        exit_time=xt if res[1]=='daily_close' else xt  # exit inside minute k
        lastExit=max(np.searchsorted(ts,xt,side='right')-1,i+1) if True else 0
        cnt+=1
        eny=pd.Timestamp(mts[j]).tz_localize('UTC').tz_convert(NY)
        hm=eny.hour*60+eny.minute
        cost=1.2 if (570<=hm<960) else 2.2
        trades.append(dict(sig=ts[i],entry=mts[j],entry_ny=eny.tz_localize(None),exit=xt,dir=dr,e=e,x=res[0],pts=dr*(res[0]-e),
                           cost=cost,reason=res[1],delay=(mts[j]-t0)/np.timedelta64(1,'m'),mins=(xt-mts[j])/np.timedelta64(1,'m'),nbars=k-j+1))
    t=pd.DataFrame(trades)
    if count_from is not None: t=t[t.entry>=np.datetime64(count_from)]
    if count_to is not None: t=t[t.entry<np.datetime64(count_to)]
    return t.reset_index(drop=True),blocked,info

def rep(t,name,start,end,costmult=1.0,full=True):
    t=t.copy();t['net']=t.pts-t.cost*costmult
    wd=np.busday_count(np.datetime64(start),np.datetime64(end)+1)
    w=t[t.pts>0];lo=t[t.pts<0]
    cum=t.net.cumsum().values; pk=np.maximum.accumulate(np.r_[0,cum])[1:]; dd=(pk-cum).max() if len(t) else 0
    print('=== %s ==='%name)
    print('trades %d | weekdays %d | trades/weekday %.3f | win%% (gross>0) %.2f | win%% (net>0) %.2f | zero-gross %d'%(len(t),wd,len(t)/wd,100*len(w)/len(t),100*(t.net>0).mean(),(t.pts==0).sum()))
    print('avg winner %.2f | avg loser %.2f | gross %.2f | costs %.2f | net %.2f | maxDD(net) %.2f'%(w.pts.mean(),lo.pts.mean(),t.pts.sum(),(t.cost*costmult).sum(),t.net.sum(),dd))
    if full:
        print('long %d net %.1f | short %d net %.1f'%((t.dir==1).sum(),t.net[t.dir==1].sum(),(t.dir==-1).sum(),t.net[t.dir==-1].sum()))
        print('RTH entries %d, non-RTH %d'%((t.cost==1.2).sum(),(t.cost==2.2).sum()))
        print('by year net:',t.groupby(t.entry_ny.dt.year).net.sum().round(1).to_dict(),' n:',t.groupby(t.entry_ny.dt.year).size().to_dict())
        t26=t[t.entry_ny.dt.year==2026]
        if len(t26): print('2026 by month net:',t26.groupby(t26.entry_ny.dt.month).net.sum().round(1).to_dict(),' n:',t26.groupby(t26.entry_ny.dt.month).size().to_dict())
        print('exit reasons:',t.reason.value_counts().to_dict())
        print('by NY weekday of entry (Mon=0):',t.groupby(t.entry_ny.dt.dayofweek).size().to_dict())
        print('entry delay>0 min: %d ; max delay %.0f ; zero-minute trades %d; max hold min %.0f'%((t.delay>0).sum(),t.delay.max(),(t.mins==0).sum(),t.mins.max()))
    return t

if __name__=='__main__':
    m=load_1m()
    months=lambda a,b:[p.strftime('%Y_%m') for p in pd.period_range(a,b,freq='M')]
    D1=load_true(); D3=load_old(months('2023-12','2025-12')); D4=load_old(months('2020-01','2024-01'))
    out={}
    for ff in (False,True):
        tag=' [FAV FIRST]' if ff else ''
        t,b,info=run(D1,m,True,ff); print(b,info); out['1'+tag]=rep(t,'CASE 1 true flow, delta on'+tag,'2026-04-01','2026-11-20')
        t,b,info=run(D1,m,False,ff); print(b,info); out['2'+tag]=rep(t,'CASE 2 true flow file, no delta'+tag,'2026-04-01','2026-11-20')
        t,b,info=run(D3,m,False,ff,count_from='2024-01-01',count_to='2025-12-01'); print(b,info); out['3'+tag]=rep(t,'CASE 3 2024-01..2025-11, no delta'+tag,'2024-01-01','2025-11-30')
        if not ff: rep(t,'CASE 3 costs doubled','2024-01-01','2025-11-30',costmult=2.0,full=True)
        t,b,info=run(D4,m,False,ff,count_from='2020-01-01',count_to='2024-01-01'); print(b,info); out['4'+tag]=rep(t,'CASE 4 2020..2023, no delta'+tag,'2020-01-01','2023-12-31')
    pickle.dump(out,open('trades.pkl','wb'))
    for k,v in out.items(): v.to_csv('trades_case%s.csv'%k.replace(' ','').replace('[','_').replace(']',''),index=False)
