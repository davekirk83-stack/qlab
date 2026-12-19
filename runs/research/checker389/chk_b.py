import numpy as np, pandas as pd, chk_common as c, sys
mem,C,V=c.load()
M=c.member_mask(mem,C.index,C.columns).values
idx=C.index; T,N=C.shape
cols=list(C.columns)
ret=C.pct_change(fill_method=None)
EWR=ret.mean(axis=1)            # equal-weight avg of all stocks with data that day
R=ret.sub(EWR,axis=0).values
Rr=ret.values
ew=EWR.values
med=V.rolling(60,min_periods=60).median().shift(1)
vr=(V/med).values
raw=(vr>=3)&(np.abs(R)>=0.04)
RECURSIVE = (len(sys.argv)<2 or sys.argv[1]!='rawlook')
flag=np.zeros_like(raw)
for j in range(N):
    last=-999
    rj=raw[:,j]
    for t in np.where(rj)[0]:
        # no flagged day in previous 40 trading days
        if RECURSIVE:
            if t-last>40: flag[t,j]=True; last=t
        else:
            pass
if not RECURSIVE:
    cs=np.cumsum(raw,axis=0)
    for t in range(T):
        prev=cs[t-1]-cs[max(t-41,0)] if t>0 else 0   # raw flags in t-40..t-1
        flag[t]=raw[t]&(prev==0)
# count of flags in the 40 days up to and incl d: window d-39..d
csf=np.cumsum(flag,axis=0)
def nflag(d):
    lo=d-40
    return csf[d]-(csf[lo] if lo>=0 else 0)
# leaders
Pc=C.values
ewc=np.nancumprod(1+np.nan_to_num(ew))  # compounded EW
ewc=np.cumprod(1+np.nan_to_num(ew))
Rf=np.nan_to_num(R)
valid=~np.isnan(R)
yrs=sorted(set(idx.year))
corr_cache={}
def corr_for_year(y):
    if y in corr_cache: return corr_cache[y]
    p=idx.searchsorted(pd.Timestamp(f'{y}-01-01'))
    if p<253: corr_cache[y]=None; return None
    w=slice(p-252,p)
    ok=valid[w].sum(0)>=240
    X=Rf[w]
    X=X-X.mean(0); sd=np.sqrt((X**2).sum(0)); sd[sd==0]=np.nan
    Z=X/sd
    CM=Z.T@Z
    CM[:,~ok]=-np.inf; CM[~ok,:]=-np.inf
    np.fill_diagonal(CM,-np.inf)
    CM[np.isnan(CM)]=-np.inf
    corr_cache[y]=(CM,ok)
    return corr_cache[y]
HS=[5,20]
rows=[]; rows2=[]
ld,lj=np.where(flag & M)
for d,j in zip(ld,lj):
    y=idx[d].year
    cc=corr_for_year(y)
    if cc is None: continue
    CM,ok=cc
    if not ok[j]: continue
    order=np.argsort(-CM[j],kind='stable')
    grp={'peer':order[:5],'ctrl':order[99:104]}
    sgn=np.sign(R[d,j])
    for g,lst in grp.items():
        for k in lst:
            if not np.isfinite(CM[j,k]): continue
            if not M[d,k]: continue
            if nflag(d)[k]>0: continue
            if not (vr[d,k]<2): continue   # NaN -> excluded
            # B1
            for H in HS:
                e=d+1; x=d+1+H
                if x>=T: continue
                p0,p1=Pc[e,k],Pc[x,k]
                if np.isnan(p0) or np.isnan(p1): continue
                uni=ewc[x]/ewc[e]-1
                rows.append((idx[d],j,k,g,H,sgn*((p1/p0-1)-uni)-0.002))
            # B2
            if g=='peer':
                fut=np.where(vr[d+2:d+21,k]>=3)[0] if d+21<=T else np.array([])
                if len(fut):
                    jj=d+2+fut[0]
                    if jj<T and not np.isnan(Pc[jj-1,k]) and not np.isnan(Pc[jj,k]):
                        ab=Pc[jj,k]/Pc[jj-1,k]-1-ew[jj]
                        rows2.append((idx[d],j,k,sgn,ab,sgn*ab-0.002))
B=pd.DataFrame(rows,columns=['date','l','p','g','H','net'])
B2=pd.DataFrame(rows2,columns=['date','l','p','sgn','ab','net'])
print('leaders (member flags):',len(ld),' B rows',len(B),'B2 rows',len(B2))
per={'TRAIN':('2006','2015'),'TEST':('2016','2026'),'TESTa':('2016','2020'),'TESTb':('2021','2026')}
def tab(df,col='net'):
    dm=df.groupby('date')[col].mean()
    out={}
    for k,(a,b) in per.items():
        s=dm.loc[a:b]
        if len(s)<2: out[k]=(np.nan,np.nan,len(s),len(df.loc[a:b]) if len(df) else 0);continue
        out[k]=(s.mean()*100,s.mean()/(s.std(ddof=1)/np.sqrt(len(s))),len(s),len(df[(df.date>=a)&(df.date<=b+'-12-31')]))
    return out
for H in HS:
    for g in ['peer','ctrl']:
        s=B[(B.H==H)&(B.g==g)]
        o=tab(s)
        dm=s.groupby('date').net.mean()
        ym=dm.groupby(dm.index.year).mean()
        print(f'B1 H={H} {g}: '+' | '.join(f"{k} {v[0]:.3f}% t={v[1]:.2f} dates={v[2]} rows={v[3]}" for k,v in o.items()),' posyrs',(ym>0).sum(),'/',len(ym), 'posyrs TEST',(ym.loc[2016:]>0).sum(),'/',len(ym.loc[2016:]))
o=tab(B2)
dm=B2.groupby('date').net.mean(); ym=dm.groupby(dm.index.year).mean()
print('B2 signed net: '+' | '.join(f"{k} {v[0]:.3f}% t={v[1]:.2f} dates={v[2]} rows={v[3]}" for k,v in o.items()),' posyrs',(ym>0).sum(),'/',len(ym))
for lab,sg in [('UP',1),('DOWN',-1)]:
    s=B2[B2.sgn==sg]; o=tab(s,'ab')
    print('B2 unsigned ab',lab,' | '.join(f"{k} {v[0]:.3f}% t={v[1]:.2f} dates={v[2]} rows={v[3]}" for k,v in o.items()))
B.to_pickle('/tmp/claude-0/-home-claude-qlab/e9e8b055-c291-5ab7-bd4d-297976f2830c/scratchpad/B.pkl')
