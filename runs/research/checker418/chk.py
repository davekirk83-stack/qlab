import numpy as np, pandas as pd, glob, sys
D='/home/claude/qlab/data_dukas/'
OFFS=[0.0,0.20,0.35,0.65,0.80]
def load(stem, yearly=True):
    fs=sorted(glob.glob(D+stem+'_20??_1m.csv.gz')) if yearly else [D+stem+'_1m.csv.gz']
    df=pd.concat([pd.read_csv(f,parse_dates=['ts']) for f in fs]).drop_duplicates('ts').sort_values('ts').reset_index(drop=True)
    return df
def prep(df):
    ts=df.ts.values.astype('datetime64[m]').astype(np.int64)
    h=df.high.values; l=df.low.values; c=df.close.values
    # hourly ranges
    hr=ts//60
    g=pd.DataFrame({'hr':hr,'h':h,'l':l}).groupby('hr').agg(H=('h','max'),L=('l','min'))
    rng=(g.H-g.L)
    rm=rng.rolling(120).mean().shift(1)  # mean of previous 120 completed hourly bars
    hrange=rm.reindex(hr).values  # value at bar's hour
    d=np.diff(ts,prepend=ts[0]).astype(float)
    gapmax=pd.Series(d).rolling(60).max().values  # diffs for bars i-59..i
    pmaxh=pd.Series(h).rolling(60).max().shift(1).values
    pminl=pd.Series(l).rolling(60).min().shift(1).values
    return dict(ts=ts,h=h,l=l,c=c,d=d,hrange=hrange,gapmax=gapmax,pmaxh=pmaxh,pminl=pminl)
def events(P,S,K,off):
    """return list of (i,L,dir) with 24h dedupe per level"""
    ts,h,l=P['ts'],P['h'],P['l']
    b=K*P['hrange']
    ok=np.isfinite(b)&np.isfinite(P['pmaxh'])&(P['gapmax']<=30)
    out=[]
    # from below
    x=P['pmaxh']+0.25*b
    with np.errstate(invalid='ignore'):
        kmin=np.floor(x/S-off)+1; kmax=np.floor(h/S-off)
    cnt=np.where(ok,np.maximum(kmax-kmin+1,0),0).astype(int)
    for i in np.nonzero(cnt)[0]:
        for k in range(int(kmin[i]),int(kmax[i])+1): out.append((i,(k+off)*S,1))
    y=P['pminl']-0.25*b
    with np.errstate(invalid='ignore'):
        kmax2=np.ceil(y/S-off)-1; kmin2=np.ceil(l/S-off)
    cnt=np.where(ok,np.maximum(kmax2-kmin2+1,0),0).astype(int)
    for i in np.nonzero(cnt)[0]:
        for k in range(int(kmin2[i]),int(kmax2[i])+1): out.append((i,(k+off)*S,-1))
    out.sort(key=lambda e:(e[0]))
    last={}; ev=[]
    for i,L,dr in out:
        key=round(L,6)
        if key in last and ts[i]-last[key]<1440: continue
        last[key]=ts[i]; ev.append((i,L,dr))
    return ev
def race(P,i,L,dr,b):
    h,l,d=P['h'],P['l'],P['d']
    n=len(h); e=min(n,i+1+1440)
    if i+1>=n: return None
    hh=h[i+1:e]; ll=l[i+1:e]
    if dr==1: rej=ll<=L-b; brk=hh>=L+b
    else: rej=hh>=L+b; brk=ll<=L-b
    res=rej|brk
    if not res.any() or (e-(i+1))<1440 and False: pass
    if not res.any(): return None
    j=int(np.argmax(res))
    if rej[j] and brk[j]: return None
    if (d[i+1:i+2+j]>60).any(): return None   # gap into any bar up to resolving bar
    return 1 if rej[j] else 0
def clus_diff(y,r,day):
    y=np.asarray(y,float); r=np.asarray(r,bool)
    mR=y[r].mean(); mP=y[~r].mean(); nR=r.sum(); nP=(~r).sum()
    infl=np.where(r,(y-mR)/nR,-(y-mP)/nP)
    s=pd.Series(infl).groupby(np.asarray(day)).sum()
    se=np.sqrt((s**2).sum()); return mR,mP,mR-mP,(mR-mP)/se,nR,nP
def check1(name,P,S,pooled):
    b0=0.5*P['hrange']
    rows=[]
    for off in OFFS:
        for i,L,dr in events(P,S,0.5,off):
            r=race(P,i,L,dr,b0[i])
            if r is None: continue
            rows.append((name,off==0,off,P['ts'][i]//1440,r))
    df=pd.DataFrame(rows,columns=['mkt','round','off','day','rej'])
    return df
def tstat(x,day):
    x=np.asarray(x,float); m=x.mean(); s=pd.Series(x-m).groupby(np.asarray(day)).sum()
    return m,m/ (np.sqrt((s**2).sum())) *len(x)
if __name__=='__main__':
    which=sys.argv[1]
    if which=='1':
        allr=[]
        for name,stem,S,yr in [('AUDCAD','AUDCAD',1.0,True),('NZDCAD','NZDCAD',1.0,True),('AUDNZD','AUDNZD',1.0,True),('FTSE','GBRIDXGBP',500.0,False)]:
            P=prep(load(stem,yr)); df=check1(name,P,S,False); allr.append(df)
            mR,mP,dif,t,nR,nP=clus_diff(df.rej,df['round'],df.day)
            print(f'{name}: nR={nR} nP={nP} rejR={mR:.4f} rejP={mP:.4f} diff={dif:+.4f} t={t:.2f}',flush=True)
            for off in OFFS[1:]: 
                q=df[df.off==off]; print('   off',off,len(q),round(q.rej.mean(),4))
        df=pd.concat(allr); df.to_pickle('/home/claude/qlab/runs/research/checker418/c1.pkl')
        for lab,sub in [('FX3',df[df.mkt!='FTSE']),('ALL4',df)]:
            mR,mP,dif,t,nR,nP=clus_diff(sub.rej,sub['round'],sub.mkt+sub.day.astype(str))
            print(f'{lab}: nR={nR} nP={nP} rejR={mR:.4f} rejP={mP:.4f} diff={dif:+.4f} t={t:.2f}')
