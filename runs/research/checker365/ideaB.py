import pandas as pd, numpy as np
C=pd.read_pickle('C.pkl');M=pd.read_pickle('M.pkl')
idx=C.index; n=len(idx)
s=pd.Series(np.arange(n),index=idx)
qe=[]
for y in range(2005,2027):
    for mth in (3,6,9,12):
        sub=idx[(idx.year==y)&(idx.month==mth)]
        if len(sub): qe.append(s[sub[-1]])
qe=[q for q in qe if idx[q]>=pd.Timestamp('2005-06-01') and idx[q]<=pd.Timestamp('2026-09-30')]
allqe=[]
for y in range(2005,2027):
    for mth in (3,6,9,12):
        sub=idx[(idx.year==y)&(idx.month==mth)]
        if len(sub): allqe.append(s[sub[-1]])
Cv=C.values; Mv=M.values
def leg(qi, k, which, frac=0.10):
    # returns dict per quarter
    T=qi; F=T-5+k
    pq=allqe[allqe.index(qi)-1]
    if F+0<0 or T+5+max(k,0)>=n: pass
    univ=Mv[F]&(Cv[F]>=5)&~np.isnan(Cv[F])&~np.isnan(Cv[pq])&~np.isnan(Cv[T+k if k>0 else T])
    return F,pq,univ
rows=[]
def run(k=0,legs=(1,2)):
    out=[]
    for qi in qe:
        T=qi; F=T-5+k; pq=allqe[allqe.index(qi)-1]
        # window for leg1 [F, F+5]; for k=0 that's T
        E1=F+5
        if E1>=n: continue
        univ=Mv[F]&(Cv[F]>=5)&~np.isnan(Cv[F])&~np.isnan(Cv[pq])&~np.isnan(Cv[E1])
        if univ.sum()<20: continue
        qtd=Cv[F]/Cv[pq]-1
        ids=np.where(univ)[0]; q=qtd[ids]
        nn=max(10,int(round(0.1*len(ids))))
        o=np.argsort(q); L=ids[o[:nn]]; W=ids[o[-nn:]]
        r1=Cv[E1]/Cv[F]-1; bm1=np.nanmean(r1[ids])
        rec=dict(qe=idx[qi],k=k,n=nn,bm1=bm1,W=np.nanmean(r1[W]),L=np.nanmean(r1[L]))
        if k==0:
            E2=T+5
            if E2<n:
                u2=univ&~np.isnan(Cv[E2])
                ids2=np.where(u2)[0]
                r2=Cv[E2]/Cv[T]-1; bm2=np.nanmean(r2[ids2])
                L2=[i for i in L if u2[i]]
                rec.update(L2=np.mean(r2[L2]),bm2=bm2,nL2=len(L2))
        out.append(rec)
    return pd.DataFrame(out)
def stats(x,label):
    x=np.asarray(x); x=x[~np.isnan(x)]
    return x
def summ(df,rawc,bmc,label):
    res={}
    for per,mask in [('TRAIN',df.qe<'2016-01-01'),('TEST',df.qe>='2016-01-01'),('T1 16-20',(df.qe>='2016-01-01')&(df.qe<'2021-01-01')),('T2 21-26',df.qe>='2021-01-01')]:
        d=df[mask].dropna(subset=[rawc]); 
        raw=d[rawc]-0.004; ab=d[rawc]-d[bmc]; abn=ab-0.004
        t=abn.mean()/(abn.std(ddof=1)/np.sqrt(len(d))) if len(d)>2 else np.nan
        tg=ab.mean()/(ab.std(ddof=1)/np.sqrt(len(d))) if len(d)>2 else np.nan
        print(f"{label:8s}{per:9s} nQ={len(d):3d} rawnet={raw.mean()*100:6.2f}% abnG={ab.mean()*100:6.2f}% abnN={abn.mean()*100:6.2f}% hit={np.mean(raw>0)*100:4.0f}% worst={raw.min()*100:6.1f}% t(abnN)={t:5.2f} t(abnG)={tg:5.2f}")
d0=run(0)
summ(d0,'W','bm1','L1 W')
d0['spread']=d0.W-d0.L; d0['zero']=0.0
# spread: W minus L, cost 80bp (long & short)? report gross and net of 40bp per position (80bp)
for per,mask in [('TRAIN',d0.qe<'2016-01-01'),('TEST',d0.qe>='2016-01-01'),('T1',(d0.qe>='2016-01-01')&(d0.qe<'2021-01-01')),('T2',d0.qe>='2021-01-01')]:
    d=d0[mask]; sp=d.spread; net=sp-0.008
    print('SPREAD',per,len(d),f"gross={sp.mean()*100:.2f}% net80bp={net.mean()*100:.2f}% t(gross)={sp.mean()/(sp.std(ddof=1)/np.sqrt(len(d))):.2f}")
summ(d0,'L','bm1','L1 L(short?)')
d0['L2r']=d0.L2
summ(d0,'L2','bm2','L2 L')
# placebo
res={}
for k in [-30,-25,-20,-15,-10,0,10,15,20,25,30]:
    d=run(k); d=d[d.qe>='2016-01-01']
    ab=(d.W-d.bm1); res[k]=(ab.mean(),(ab-0.004).mean(),len(d))
    print('placebo k',k,f"abnG={ab.mean()*100:.2f}% abnN={(ab-0.004).mean()*100:.2f}% nQ={len(d)}")
vals=sorted([v[0] for v in res.values()],reverse=True)
print('rank of real among 11:',vals.index(res[0][0])+1)
d0.to_csv('B_k0.csv')
