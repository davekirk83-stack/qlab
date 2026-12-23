import pandas as pd, numpy as np
D='/home/claude/qlab/data_fund/'
adj=pd.read_csv(D+'wide_px/monthly_adj.csv.gz',index_col=0,parse_dates=True)
raw=pd.read_csv(D+'wide_px/monthly_raw.csv.gz',index_col=0,parse_dates=True)
dv=pd.read_csv(D+'wide_px/monthly_dollar_volume.csv.gz',index_col=0,parse_dates=True)
f=pd.read_csv(D+'spinoffs/form10_filings.csv',parse_dates=['filed'])
u=pd.read_csv(D+'universe/sec_listed_2026-12-22.csv')
idx=adj.index; N=len(idx)
A=adj.values; R=raw.values; V=dv.values
first=f.groupby('cik').filed.min()
u2=u.drop_duplicates('cik').set_index('cik')
ff=first.to_frame('filed').join(u2[['ticker','name']],how='inner').dropna(subset=['ticker'])
ff=ff[ff.ticker.isin(adj.columns)]
cols={c:i for i,c in enumerate(adj.columns)}
f10set=set(ff.ticker)
hist=np.cumsum(~np.isnan(A),axis=0)  # count of priced months up to t inclusive
firstidx=np.array([np.argmax(~np.isnan(A[:,j])) if (~np.isnan(A[:,j])).any() else -1 for j in range(A.shape[1])])
floor=(R>=2)&(V>=2e6)&~np.isnan(A)
def bench(t,h,excl):
    if t+h>=N: return np.nan
    m=floor[t]&(hist[t]>24)&~np.isnan(A[t+h])
    for j in excl: m[j]=False
    if m.sum()==0: return np.nan
    return np.mean(A[t+h][m]/A[t][m]-1)
def stats(x,yrs,label):
    x=np.array(x);
    return x
def run(events,h,lag,excl,cost=0.01):
    out=[]
    for tk,L in events:
        j=cols[tk]; t=L+lag
        if t+h>=N or t>=N: continue
        if not floor[t,j]: continue
        if np.isnan(A[t+h,j]): continue
        r=A[t+h,j]/A[t,j]-1
        b=bench(t,h,excl)
        if np.isnan(b): continue
        out.append(dict(tk=tk,t=idx[t],yr=idx[t].year,ret=r-cost,bm=b,ab=r-cost-b))
    return pd.DataFrame(out)
excl10=[cols[t] for t in f10set]
# events A
evA=[]
for cik,r in ff.iterrows():
    j=cols[r.ticker]; L=firstidx[j]
    if L<0 or idx[L]<pd.Timestamp('2009-03-01'): continue
    d=(idx[L]-r.filed).days
    if 20<=d<=540: evA.append((r.ticker,L))
print('events A',len(evA))
def rep(df,name):
    if len(df)==0: print(name,'empty');return
    ym=df.groupby('yr').ab.mean()
    t=ym.mean()/(ym.std(ddof=1)/np.sqrt(len(ym))) if len(ym)>1 else np.nan
    print(f"{name}: n={len(df)} mean_net={df.ret.mean():.4f} med_net={df.ret.median():.4f} mean_ab={df.ab.mean():.4f} med_ab={df.ab.median():.4f} hit={(df.ab>0).mean():.3f} t_yr={t:.2f} worst_yr={ym.min():.4f}({ym.idxmin()}) nyrs={len(ym)}")
res={}
for h in (12,6,3):
    df=run(evA,h,0,excl10); res[('E1',h)]=df
    rep(df,f'E1 {h}m ALL');rep(df[df.yr<=2016],f'E1 {h}m TRAIN');rep(df[df.yr>=2017],f'E1 {h}m TEST(<=2025)') if True else 0
for h in (12,6,3):
    df=run(evA,h,1,excl10); rep(df,f'E2 {h}m ALL');rep(df[df.yr<=2016],f'E2 {h}m TRAIN');rep(df[df.yr>=2017],f'E2 {h}m TEST')
df=res[('E1',12)]
for nm,d in (('ALL',df),('TRAIN',df[df.yr<=2016]),('TEST',df[df.yr>=2017])):
    s=d.ab.sort_values(ascending=False)
    lo,hi=np.percentile(d.ab,[1,99])
    print(nm,'ex-top3 mean',s.iloc[3:].mean(),'winsor',d.ab.clip(lo,hi).mean(), 'ex top3 med',s.iloc[3:].median())
d=df.sort_values('ab',ascending=False)
nm=ff.set_index('ticker').name
d['name']=d.tk.map(nm)
print(d.head(5)[['tk','name','t','ret','ab']]);print(d.tail(5)[['tk','name','t','ret','ab']])
print(df.yr.value_counts().sort_index().to_dict())
df.to_csv('A_E1_12.csv',index=False)
# control
newl=[]
for j,c in enumerate(adj.columns):
    L=firstidx[j]
    if L>=0 and idx[L]>=pd.Timestamp('2009-03-01') and c not in f10set: newl.append((c,L))
print('new listings',len(newl))
excl_new=excl10+[cols[c] for c,_ in newl]
ctrl=run(newl,12,0,excl10)  # control bench excludes F10 only (events excluded? use both variants)
rep(ctrl,'CTRL E1 12m (bench excl F10)')
ctrl2=run(newl,12,0,excl_new); rep(ctrl2,'CTRL E1 12m (bench excl F10+newlist)')
# TEST B
def runB(a,b,cost0=0.015,fin=0.04):
    out=[]
    for tk,L in newl:
        j=cols[tk]; t=L+a; c=L+b
        if c>=N: continue
        if not floor[t,j] or np.isnan(A[c,j]): continue
        r=A[c,j]/A[t,j]-1
        # benchmark over t..c
        m=floor[t]&(hist[t]>24)&~np.isnan(A[c])
        for k in excl_new: m[k]=False
        bm=np.mean(A[c][m]/A[t][m]-1)
        pnl=-(r-bm)-cost0-fin*(b-a)/12
        out.append(dict(tk=tk,t=idx[t],yr=idx[t].year,r=r,bm=bm,pnl=pnl,mon=idx[t]))
    return pd.DataFrame(out)
def repB(d,name):
    if len(d)==0: print(name,'empty');return
    g=d.groupby('mon').pnl.mean(); 
    # month-clustered t: regress via cluster-robust SE of the mean
    e=d.pnl-d.pnl.mean(); cs=e.groupby(d.mon).sum()
    se=np.sqrt((cs**2).sum())/len(d); t=d.pnl.mean()/se
    print(f"{name}: n={len(d)} mean={d.pnl.mean():.4f} med={d.pnl.median():.4f} hit={(d.pnl>0).mean():.3f} t_mc={t:.2f} worst={d.pnl.min():.3f}({d.loc[d.pnl.idxmin(),'tk']},{d.loc[d.pnl.idxmin(),'t'].date()}) p5={d.pnl.quantile(.05):.3f} nmonths={d.mon.nunique()}")
Bres={}
for nm,(a,b) in {'A lockup 5-7':(5,7),'P 2-4':(2,4),'P 8-10':(8,10),'P 10-12':(10,12),'B fade 1-13':(1,13)}.items():
    d=runB(a,b); Bres[nm]=d
    repB(d[d.yr<=2016],nm+' TRAIN');repB(d[(d.yr>=2017)&(d.yr<=2024)],nm+' TEST');repB(d,nm+' ALL')
dB=Bres['B fade 1-13']; dB.to_csv('B_fade.csv',index=False)
T=dB[(dB.yr>=2017)&(dB.yr<=2024)].sort_values('pnl')
print(T.head(10)[['tk','t','r','bm','pnl']])
print('B test ex worst 5',T.iloc[5:].pnl.mean(),'ex worst 20',T.iloc[20:].pnl.mean(),'median',T.pnl.median(), 'winsor1/99',T.pnl.clip(*T.pnl.quantile([.01,.99])).mean())
print('B test by entry year');print(T.groupby('yr').pnl.agg(['count','mean','median']))
x=T[~T.yr.isin([2020,2021,2022])]; print('ex 2020-22 entries',len(x),x.pnl.mean(),x.pnl.median()); 
x=T[T.yr.isin([2020,2021,2022])]; print('2020-22 entries',len(x),x.pnl.mean(),x.pnl.median())
# price glitch scan: max single-month adj move among the worst tickers
for tk in T.head(10).tk:
    s=adj[tk].dropna(); r=s.pct_change(); print(tk,'maxmonthly',r.max().round(2),r.idxmax().date(),'min',r.min().round(2), 'raw/adj ratio changes',(raw[tk]/adj[tk]).dropna().iloc[[0,-1]].round(3).tolist())
