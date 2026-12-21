import numpy as np, pandas as pd
PIP=1e-4
def load(p):
    z=np.load(f"{p}.npz"); return {k:z[k] for k in z.files}
def sim(D,n=20,k=2.0,delay=15,spread=1.5,rollmult=1.0,fin=0.01/365,slip=0.0,mode="4h",anchor=("ny",18),atrm=3.0,maxbars=30,
        px="fixed",stopfirst=True,tgt_lag=1,exec_mid_ext=False):
    loc=D[anchor[0]]-anchor[1]*60; blk=loc//240; off=loc%240
    mid={f:(D["b"+f]+D["a"+f])/2 for f in "ohlc"}
    if px=="fixed" or px=="maxfd":
        nym=D["ny"]%1440; roll=(nym>=16*60+55)&(nym<18*60+5); half=spread*PIP/2*np.where(roll,rollmult,1.0)
        if px=="maxfd": half=np.maximum(half,(D["ac"]-D["bc"])/2)
        B={f:mid[f]-half for f in "ohlc"}; A={f:mid[f]+half for f in "ohlc"}
    elif px=="ig":  # original doc-394 model: max(floor, 2x dukas spread), 5x in rollover
        nym=D["ny"]%1440; roll=(nym>=16*60+55)&(nym<18*60+5); half=np.maximum(spread*PIP,np.where(roll,5,2)*np.clip(D["ac"]-D["bc"],0,None))/2
        B={f:mid[f]-half for f in "ohlc"}; A={f:mid[f]+half for f in "ohlc"}
    else:
        B={f:D["b"+f] for f in "ohlc"}; A={f:D["a"+f] for f in "ohlc"}
    if exec_mid_ext:  # robustness: trigger off mid extremes
        B=dict(B); A=dict(A); B["h"]=mid["h"];B["l"]=mid["l"];A["h"]=mid["h"];A["l"]=mid["l"]
    # bars
    ub,s,cnt=np.unique(blk,return_index=True,return_counts=True); e=s+cnt
    keep=cnt>=60; s=s[keep]; e=e[keep]; ub=ub[keep]; nb=len(s)
    mc=mid["c"][e-1]; mh=np.array([mid["h"][a:b].max() for a,b in zip(s,e)]); ml=np.array([mid["l"][a:b].min() for a,b in zip(s,e)])
    cs=pd.Series(mc); ma=cs.rolling(n).mean().values; sd=cs.rolling(n).std(ddof=0).values; lo=ma-k*sd; hi=ma+k*sd
    pc=np.r_[mc[0],mc[:-1]]; tr=np.maximum(mh-ml,np.maximum(abs(mh-pc),abs(ml-pc))); atr=pd.Series(tr).ewm(alpha=1/14,adjust=False).mean().values
    day=(D["ny"]-18*60)//1440
    T=[]; i=max(40,n+2); 
    while i<nb-1:
        d=0
        if mc[i]>lo[i] and mc[i-1]<lo[i-1]: d=1
        elif mc[i]<hi[i] and mc[i-1]>hi[i-1]: d=-1
        if d==0: i+=1; continue
        j=i+1; a,b=s[j],e[j]; q=a+np.searchsorted(off[a:b],delay)
        if q>=b: i+=1; continue
        ent=A["o"][q] if d>0 else B["o"][q]; st=ent-d*atrm*atr[i]
        X=B if d>0 else A
        last=min(j+maxbars-1,nb-1); ex=None
        if mode=="1m":
            end=e[last]; sl=slice(q,end)
            # target per minute: ma of bar before the minute's kept bar
            bi=np.searchsorted(s,np.arange(q,end),side="right")-1; tg=ma[bi-tgt_lag]
            if d>0: hs=X["l"][sl]<=st; ht=X["h"][sl]>=tg
            else: hs=X["h"][sl]>=st; ht=X["l"][sl]<=tg
            hit=hs|ht
            if hit.any():
                m=int(np.argmax(hit)); g=q+m; op=X["o"][g]
                isstop=hs[m] if stopfirst else (hs[m] and not ht[m])
                if isstop: pxo=(min(st,op) if d>0 else max(st,op))-d*slip*PIP; why="stop"
                else: pxo=max(tg[m],op) if d>0 else min(tg[m],op); why="tgt"
                ex=(g,pxo,why); xb=int(bi[m])
        else:
            for kk in range(j,last+1):
                a2=q if kk==j else s[kk]; b2=e[kk]
                lw=X["l"][a2:b2].min(); hg=X["h"][a2:b2].max(); op=X["o"][a2]; tg=ma[kk-tgt_lag]
                hs=(lw<=st) if d>0 else (hg>=st); ht=(hg>=tg) if d>0 else (lw<=tg)
                if hs and (stopfirst or not ht): ex=(b2-1,(min(st,op) if d>0 else max(st,op))-d*slip*PIP,"stop"); xb=kk; break
                if ht: ex=(b2-1,max(tg,op) if d>0 else min(tg,op),"tgt"); xb=kk; break
        if ex is None: g=e[last]-1; ex=(g,X["c"][g],"time"); xb=last
        g,pxo,why=ex; nights=int(day[g]-day[q])
        T.append((D["utc"][q],D["utc"][g],d,ent,pxo,why,nights,100*d*(pxo-ent)/ent-100*fin*nights,off[q]+0, (D["ny"][q]%1440)//60, xb-j+1, g-q))
        i=xb  # flat at close of bar xb: bar xb may itself signal
        if xb==j-1: i=j
        i=max(i,j) if True else i
    t=pd.DataFrame(T,columns=["tin","tout","d","ent","ex","why","nights","r","off","nyh","bars","mins"])
    t["tin"]=pd.to_datetime(t.tin.values.astype("datetime64[m]")); t["tout"]=pd.to_datetime(t.tout.values.astype("datetime64[m]")); return t
def stats(t,label="",full=False):
    r=t.r.values; y=t.tin.dt.year
    mo=t.groupby(t.tin.dt.to_period("M")).r.sum(); idx=pd.period_range("2012-01","2026-12",freq="M"); mo=mo.reindex(idx,fill_value=0.0)
    tm=mo.mean()/mo.std(ddof=1)*np.sqrt(len(mo)); cum=np.cumsum(r); dd=(cum-np.maximum.accumulate(np.r_[0,cum])[1:]).min() if len(r) else 0
    per=[r[(y>=a)&(y<=b)].sum() for a,b in ((2012,2019),(2020,2022),(2023,2026))]; yr=t.groupby(y).r.sum()
    s=f"{label:34s} n={len(r):4d} tot={r.sum():+7.1f}% mean={100*r.mean():+5.2f}bp t={tm:+5.2f} P=[{per[0]:+6.1f},{per[1]:+6.1f},{per[2]:+6.1f}] yrs+={int((yr>0).sum())}/{len(yr)} dd={dd:6.1f}"
    print(s,flush=True)
    if full:
        print("   by exit:",t.groupby("why").r.agg(["size","sum","mean"]).round(3).to_dict("index"))
        print("   long/short:",t.groupby("d").r.agg(["size","sum"]).round(2).to_dict("index"))
        print("   drop top10:",round(np.sort(r)[:-10].sum(),1),"top10 sum",round(np.sort(r)[-10:].sum(),1),"worst10",round(np.sort(r)[:10].sum(),1))
        print("   years:",yr.round(1).to_dict()); print("   win rate",round((r>0).mean(),3),"avg nights",round(t.nights.mean(),2),"by entry NY hour:",t.groupby("nyh").r.agg(["size","sum"]).round(1).to_dict("index"))
    return r.sum()
