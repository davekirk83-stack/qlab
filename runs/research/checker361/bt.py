import pandas as pd, numpy as np, pickle, sys
from data import *
NY="America/New_York"; TDSHIFT=6
P=dict(atr=20,cb=5,maxc=4.0,minexp=1.25,mincp=0.5,tmult=40.0,stop=50.0,tact=47.0,toff=27.5,maxd=5,cool=5,fast=36,slow=72,minre=1.3,tick=0.25)

def signals(d,filt,f32=False):
    F=np.float32 if f32 else np.float64
    h=d.high.values.astype(float);l=d.low.values.astype(float);c=d.close.values.astype(float);n=len(d)
    tr=np.empty(n);tr[0]=h[0]-l[0]
    tr[1:]=np.maximum(h[1:]-l[1:],np.maximum(np.abs(h[1:]-c[:-1]),np.abs(l[1:]-c[:-1])))
    tr=tr.astype(F)
    L=P['atr'];atr=np.empty(n,dtype=F);atr[0]=tr[0]
    for i in range(1,n):
        if i<L: atr[i]=(atr[i-1]*F(i)+tr[i])/F(i+1)
        elif i==L: atr[i]=F(np.sum(tr[i-L+1:i+1].astype(np.float64))/L)
        else: atr[i]=(atr[i-1]*F(L-1)+tr[i])/F(L)
    kf=F(2.0)/F(P['fast']+1);ks=F(2.0)/F(P['slow']+1)
    ef=np.empty(n,dtype=F);es=np.empty(n,dtype=F);cf=c.astype(F);ef[0]=es[0]=cf[0]
    for i in range(1,n):
        ef[i]=cf[i]*kf+ef[i-1]*(F(1)-kf); es[i]=cf[i]*ks+es[i-1]*(F(1)-ks)
    bull=(c>ef)&(c>es)&(ef>es); bear=(c<ef)&(c<es)&(ef<es)
    cb=P['cb']
    ch=pd.Series(h).rolling(cb).max().shift(1).values; cl=pd.Series(l).rolling(cb).min().shift(1).values
    ratr=np.r_[np.nan,atr[:-1].astype(float)]
    cavg=pd.Series(tr.astype(float)).rolling(cb).mean().shift(1).values
    with np.errstate(all='ignore'):
        cr=np.where(ratr>0,(ch-cl)/ratr,999.0); er=np.where(ratr>0,tr/ratr,0.0)
        rng=h-l; cp=np.where(rng>0,(c-l)/np.where(rng>0,rng,1),0.5)
        re=np.where(cavg>0,rng/cavg,0.0)
    coiled=cr<=P['maxc']; ign=er>=P['minexp']
    cL=coiled&ign&(c>ch)&(cp>=P['mincp'])
    cS=coiled&ign&(c<cl)&(cp<=1-P['mincp'])
    ok=np.arange(n)>=(L+cb+5)
    if filt:
        pre=re>=P['minre']; longS=ok&cL&bull&pre; shortS=ok&cS&bear&pre
    else:
        longS=ok&cL; shortS=ok&cS
    return longS,shortS,atr.astype(float)

def run(d,m,filt,mode='adv',f32=False,maxdelay=None,flat='code'):
    longS,shortS,atr=signals(d,filt,f32)
    ts=d.ts.values.astype('datetime64[ns]')
    ny=pd.DatetimeIndex(ts).tz_localize('UTC').tz_convert(NY)
    tsec=(ny.hour*3600+ny.minute*60+ny.second).values; dow=ny.dayofweek.values
    cT=15*3600+55*60;oT=18*3600+5*60
    isclose=(tsec>=cT)&(tsec<cT+300); closed=(tsec>=cT)&(tsec<oT)
    wk=(dow==5)|((dow==6)&(tsec<oT))|((dow==4)&(tsec>=cT))
    sess=~isclose&~closed&~wk
    tdkey=(ny+pd.Timedelta(hours=TDSHIFT)).normalize().tz_localize(None).values
    n=len(d)
    nxt=np.full(n+1,n)
    for i in range(n-1,-1,-1): nxt[i]=i if isclose[i] else nxt[i+1]
    mts=m.ts.values.astype('datetime64[ns]');mo=m.open.values;mh=m.high.values;ml=m.low.values;mc=m.close.values;M=len(m)
    gap=np.r_[0,(np.diff(mts)/np.timedelta64(1,'m'))]  # minutes since previous 1m bar
    five=np.timedelta64(5,'m')
    cand=np.where(longS|shortS)[0]
    trades=[];lastExit=-999999;exit_time=np.datetime64('1900-01-01');curkey=None;cnt=0
    for i in cand:
        if not sess[i]: continue
        if ts[i]+five<=exit_time: continue     # position still open at close of bar i (exit in minute >= bar close)
        if i-lastExit<P['cool']: continue
        if tdkey[i]!=curkey: curkey=tdkey[i];cnt=0
        if cnt>=P['maxd']: continue
        t0=ts[i]+five
        j=np.searchsorted(mts,t0)
        if j>=M: continue
        delay=(mts[j]-t0)/np.timedelta64(1,'m')
        if maxdelay is not None and delay>maxdelay: continue
        dr=1 if longS[i] else -1
        e=mo[j]; tgt=max(round(atr[i]*P['tmult']/P['tick'])*P['tick'],P['tick'])
        stop=e-dr*P['stop']; tp=e+dr*tgt; best=e; act=False
        if flat=='code':
            fi=nxt[i+1]; Ft=ts[fi] if fi<n else np.datetime64('2200-01-01')
        else:  # wall clock: next 15:55 NY at or after entry time
            en=pd.Timestamp(mts[j]).tz_localize('UTC').tz_convert(NY)
            f=en.normalize()+pd.Timedelta(hours=15,minutes=55)
            if f<en: f=(en.normalize()+pd.Timedelta(days=1)).tz_localize(None).tz_localize(NY)+pd.Timedelta(hours=15,minutes=55)
            Ft=np.datetime64(f.tz_convert('UTC').tz_localize(None))
        k=j; res=None
        while k<M:
            if mts[k]>=Ft: res=(mo[k],'daily_close');break
            adv=ml[k] if dr==1 else mh[k]; fav=mh[k] if dr==1 else ml[k]
            if mode=='adv': ff=False
            elif mode=='fav': ff=True
            else: # 'dir': up-minute O-L-H-C, down-minute O-H-L-C (doji treated as up)
                up=mc[k]>=mo[k]; ff=(not up) if dr==1 else up
            path=[mo[k],fav,adv,mc[k]] if ff else [mo[k],adv,fav,mc[k]]
            for pi,p in enumerate(path):
                if dr*(p-stop)<=0:
                    res=(p if pi==0 else stop,'trail_stop' if act else 'hard_stop');break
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
        xt=mts[k]; exit_time=xt
        lastExit=max(np.searchsorted(ts,xt,side='right')-1,i+1)
        cnt+=1
        eny=pd.Timestamp(mts[j]).tz_localize('UTC').tz_convert(NY)
        hm=eny.hour*60+eny.minute
        cost=1.2 if (570<=hm<960) else 2.2
        mg=gap[j+1:k+1].max() if k>j else 0
        trades.append(dict(sig=ts[i],entry=mts[j],entry_ny=eny.tz_localize(None),exit=xt,dir=dr,e=e,x=res[0],pts=dr*(res[0]-e),
            cost=cost,reason=res[1],delay=delay,mins=(xt-mts[j])/np.timedelta64(1,'m'),maxgap=mg,atr=atr[i]))
    t=pd.DataFrame(trades)
    t=t[(t.entry>=np.datetime64('2024-01-01'))&(t.entry<np.datetime64('2026-11-21'))].reset_index(drop=True)
    t['net']=t.pts-t.cost
    return t

PER=[('2024-01-01','2025-01-01'),('2025-01-01','2025-12-01'),('2025-12-01','2026-03-20'),('2026-03-20','2026-11-21')]
def dd(x):
    cum=np.cumsum(x); pk=np.maximum.accumulate(np.r_[0,cum])[1:]; return (pk-cum).max() if len(x) else 0
def rep(t,name):
    w=t[t.pts>0];lo=t[t.pts<0]
    print('=== %s ==='%name)
    print('trades %d | win%% %.2f | avgW %.2f | avgL %.2f | gross %.2f | cost %.2f | net %.2f | maxDD %.2f | zero-gross %d'%(len(t),100*len(w)/len(t),w.pts.mean(),lo.pts.mean(),t.pts.sum(),t.cost.sum(),t.net.sum(),dd(t.net.values),(t.pts==0).sum()))
    print('periods net:',[(a,round(t.net[(t.entry>=np.datetime64(a))&(t.entry<np.datetime64(b))].sum(),2),int(((t.entry>=np.datetime64(a))&(t.entry<np.datetime64(b))).sum())) for a,b in PER])
    mm=t.groupby(t.entry.dt.to_period('M')).net.sum()
    print('months positive %d of %d'%((mm>0).sum(),len(mm)))
    j=t[(t.entry>=np.datetime64('2026-01-01'))&(t.entry<np.datetime64('2026-01-28'))]
    print('Jan 1-27 2026: n %d long %d short %d win%% %.2f gross %.2f net %.2f'%(len(j),(j.dir==1).sum(),(j.dir==-1).sum(),100*(j.pts>0).mean() if len(j) else 0,j.pts.sum(),j.net.sum()))
    print('reasons',t.reason.value_counts().to_dict(),'| long',(t.dir==1).sum(),'short',(t.dir==-1).sum(),'| RTH',(t.cost==1.2).sum(),'| delay>0',(t.delay>0).sum(),'delay>5',(t.delay>5).sum(),'| maxhold',t.mins.max())
def load():
    m=merged(); m=m[m.ts>=pd.Timestamp('2023-12-15')].reset_index(drop=True)
    return to5(m),m
if __name__=='__main__':
    d,m=load(); print(len(d),len(m),d.ts.min(),d.ts.max())
    out={}
    for nm,filt in (('G1',True),('G0',False)):
        t=run(d,m,filt); rep(t,nm+' base'); out[nm]=t
        for mode in ('fav','dir'):
            t2=run(d,m,filt,mode=mode); print('  (c) %s %s net %.2f trades %d gross %.2f'%(nm,mode,t2.net.sum(),len(t2),t2.pts.sum()))
        t3=run(d,m,filt,maxdelay=5); rep(t3,nm+' (d) skip delay>5')
        h=t[t.maxgap>61]; print('  (d) %s trades held across hole >60 missing min: %d gross %.2f net %.2f'%(nm,len(h),h.pts.sum(),h.net.sum()))
        print(h[['sig','entry','exit','dir','pts','reason','maxgap']].to_string())
        t4=run(d,m,filt,f32=True); print('  (e) float32 indicators: trades %d net %.2f'%(len(t4),t4.net.sum()))
        t5=run(d,m,filt,flat='wall'); print('  (e) wall-clock flat: trades %d net %.2f'%(len(t5),t5.net.sum()))
        out[nm+'_d']=t3
        t.to_csv('trades_%s.csv'%nm,index=False)
    pickle.dump(out,open('out.pkl','wb'))
