import pandas as pd, numpy as np
C=pd.read_pickle('C.pkl');V=pd.read_pickle('V.pkl');M=pd.read_pickle('M.pkl')
idx=C.index;n=len(idx);cols=C.columns
Vn=V.where(V.notna())
med=Vn.shift(1).rolling(60,min_periods=40).median()
ratio=Vn/med
valid=M&C.notna()
cs=ratio.where(valid).median(axis=1)
rv=ratio.div(cs,axis=0)
rmax=rv.rolling(21,center=True,min_periods=1).max()
ev=(rv>=2.5)&(rv>=rmax)
print('events',ev.values.sum(), 'per stock-year',ev.values.sum()/600/21.8)
evd={}
for j,t in enumerate(cols):
    ii=np.where(ev.values[:,j])[0]
    if len(ii): evd[t]=idx[ii]
Cv=C.values;Mv=M.values
dates=idx.values
# predictions
preds=[]  # (j, p index)
for j,t in enumerate(cols):
    if t not in evd: continue
    E=evd[t]
    Es=pd.DatetimeIndex(E)
    cand=[]
    for e in Es:
        pe=e+pd.Timedelta(days=364)
        prev=e-pd.Timedelta(days=364)
        if ((Es>=prev-pd.Timedelta(days=7))&(Es<=prev+pd.Timedelta(days=7))).any():
            cand.append(pe)
    cand=sorted(cand)
    byyear={}
    for pe in cand: byyear.setdefault(pe.year,[]).append(pe)
    for y,lst in byyear.items():
        kept=[];last=None
        for pe in lst:
            p=idx.searchsorted(pe)
            if p>=n: continue
            if last is None or p-last>=20:
                kept.append(p);last=p
        for p in kept: preds.append((j,p))
print('preds',len(preds))
evi=ev.values
# bench per entry/exit
def trades(k=0):
    rows=[]
    bcache={}
    for j,p in preds:
        en=p-5+k; ex=p+1+k
        if en<0 or ex>=n: continue
        if not(Mv[en,j] and Cv[en,j]>=5): continue
        w=Cv[en:ex+1,j]
        if np.isnan(w).any(): continue
        y=idx[en].year
        if y<2008 or y>2026: continue
        if en not in bcache:
            u=Mv[en]&(Cv[en]>=5)&~np.isnan(Cv[en])&~np.isnan(Cv[ex])
            bcache[en]=np.nanmean(Cv[ex][u]/Cv[en][u]-1)
        r=w[-1]/w[0]-1
        has=evi[max(p-5,0):p+2,j].any()
        rows.append((idx[en],j,r,bcache[en],has))
    return pd.DataFrame(rows,columns=['d','j','r','bm','has'])
def summ(df,label):
    for per,mask in [('TRAIN',df.d<'2016-01-01'),('TEST',df.d>='2016-01-01'),('T1 16-20',(df.d>='2016-01-01')&(df.d<'2021-01-01')),('T2 21-26',df.d>='2021-01-01')]:
        d=df[mask]
        raw=d.r-0.004; ab=d.r-d.bm; abn=ab-0.004
        m=ab.groupby(d.d.dt.to_period('M')).mean()
        t=m.mean()/(m.std(ddof=1)/np.sqrt(len(m)))
        tn=(m-0.004).mean()/(m.std(ddof=1)/np.sqrt(len(m)))
        print(f"{label:6s}{per:9s} n={len(d):5d} rawnet={raw.mean()*100:5.2f}% abnG={ab.mean()*100:5.2f}% abnN={abn.mean()*100:5.2f}% hit={np.mean(raw>0)*100:3.0f}% months={len(m)} t(abnG)={t:5.2f} t(abnN)={tn:5.2f} share_with_event={d.has.mean()*100:.0f}%")
T0=trades(0)
print('extreme r', T0.r.describe())
summ(T0,'real')
res={}
for k in [-35,-30,-25,-20,-15,0,15,20,25,30,35]:
    T=trades(k); T=T[T.d>='2016-01-01']
    ab=T.r-T.bm; res[k]=ab.mean()
    print('placebo',k,f"n={len(T)} abnG={ab.mean()*100:.2f}% abnN={(ab.mean()-0.004)*100:.2f}% hasevent={T.has.mean()*100:.0f}%")
v=sorted(res.values(),reverse=True); print('rank',v.index(res[0])+1,'of 11')
T0.to_csv('A_trades.csv')
# share of all predicted windows with event
allp=[(j,p) for j,p in preds if idx[p].year>=2008]
print('all preds in 2008+',len(allp),'with event',np.mean([evi[max(p-5,0):p+2,j].any() for j,p in allp]))
