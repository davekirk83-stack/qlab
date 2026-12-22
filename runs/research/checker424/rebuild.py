"""Independent rebuild of doc 424 (weekly levels). Written from the rules only."""
import pandas as pd, numpy as np, glob, os, sys
R='/home/claude/qlab'
IDX="AEX,ASX,CAC,DAX,DJI,FTSE,HSI,IBEX,KOSPI,N225,NDX,RUT,SMI,SPX,STOXX50,TSX".split(',')
def crypto_daily():
    out={}
    for f in sorted(glob.glob(R+'/data_binance/*USDT_5m.csv.gz')):
        s=os.path.basename(f).split('USDT')[0]
        d=pd.read_csv(f); d.index=pd.to_datetime(d.t,unit='ms'); 
        g=d.resample('1D').agg({'o':'first','h':'max','l':'min','c':'last','v':'sum'}).dropna(subset=['c'])
        g.columns=['open','high','low','close','vol']
        if s=='BTC':
            b=pd.read_csv(R+'/data_daily/BTC.csv',index_col=0); b.index=pd.to_datetime(b.index,utc=True).tz_localize(None).normalize()
            b=b[b.index<min(g.index[0],pd.Timestamp('2021-06-01'))] if g.index[0]>pd.Timestamp('2021-06-01') else b[b.index<g.index[0]]
            b['vol']=np.nan; g=pd.concat([b,g])
        out[s]=g
    return out
def index_daily():
    out={}
    for s in IDX:
        b=pd.read_csv(f'{R}/data_daily/{s}.csv',index_col=0); b.index=pd.to_datetime(b.index,utc=True).tz_localize(None).normalize()
        b=b[~b.index.duplicated()].dropna(subset=['close']); b['vol']=np.nan; out[s]=b
    return out
def events(d,rule,K=3,LB=104,MEM=8):
    w=d.resample(rule).agg({'open':'first','high':'max','low':'min','close':'last','vol':lambda x:x.sum(min_count=1)}).dropna(subset=['close'])
    n=len(w); c=w.close.values; h=w.high.values; l=w.low.values
    ema=w.close.ewm(span=11,adjust=False).mean(); e=ema.values
    tr=np.zeros(n,int)
    for i in range(14,n):
        if c[i]<e[i] and e[i]<e[i-4]: tr[i]=-1
        elif c[i]>e[i] and e[i]>e[i-4]: tr[i]=1
    sl=np.zeros(n,bool); sh=np.zeros(n,bool)
    for i in range(K,n-K):
        sl[i]= l[i]==l[i-K:i+K+1].min(); sh[i]= h[i]==h[i-K:i+K+1].max()
    volr=(w.vol/w.vol.shift(1).rolling(20).mean()).values
    # entry: close of first daily bar after the week label; exit h weeks later, same convention
    dc=d.close; pos=np.searchsorted(d.index.values,w.index.values,side='right')
    ent=np.array([dc.values[p] if p<len(dc) else np.nan for p in pos])
    entd=np.array([d.index[p] if p<len(dc) else pd.NaT for p in pos])
    rows=[]; lost=[]; broke=[]   # (level, week idx)
    for t in range(1,n):
        a=max(0,t-1-LB); b=t-1-K   # swings confirmed by end of week t-1
        ev=dict(LOSS=0,RECLAIM=0,BREAK=0,FAILED=0)
        if b>=a:
            lows=l[a:b+1][sl[a:b+1]]; highs=h[a:b+1][sh[a:b+1]]
            lo=lows[lows<c[t-1]]; hi=highs[highs>c[t-1]]
            sup=lo.max() if len(lo) else np.nan; res=hi.min() if len(hi) else np.nan
            if c[t]<sup: ev['LOSS']=1; lost.append((sup,t))
            if c[t]>res: ev['BREAK']=1; broke.append((res,t))
        lost=[x for x in lost if t-x[1]<=MEM]; broke=[x for x in broke if t-x[1]<=MEM]
        k=[x for x in lost if x[1]<t and c[t]>x[0]]
        if k: ev['RECLAIM']=1; lost=[x for x in lost if x not in k]
        k=[x for x in broke if x[1]<t and c[t]<x[0]]
        if k: ev['FAILED']=1; broke=[x for x in broke if x not in k]
        r=dict(week=w.index[t],trend=tr[t],volr=volr[t],entry_day=entd[t],**ev)
        for H in (1,2,4): r[f'r{H}']= ent[t+H]/ent[t]-1 if t+H<n else np.nan
        rows.append(r)
    return pd.DataFrame(rows).iloc[26:]   # warm-up
SIGN=dict(LOSS=-1,FAILED=-1,RECLAIM=1,BREAK=1)
def score(df,ev,cut,H,weekly=False):
    s=SIGN[ev]; x=df[df[f'r{H}'].notna()].copy(); x['y']=x.week.dt.year
    m=x[ev]==1
    if cut=='with': m&= x.trend==s
    if cut=='against': m&= x.trend==-s
    if cut=='with_vol': m&= (x.trend==s)&(x.volr>1.5)
    if cut=='vol': m&= x.volr>1.5
    e=x[m]; col=f'r{H}'
    if weekly:   # one obs per calendar week: cross-sectional mean
        e=e.groupby('week').agg(**{col:(col,'mean'),'y':('y','first')}).reset_index()
        xb=x.groupby('week').agg(**{col:(col,'mean'),'y':('y','first')}).reset_index()
    else: xb=x
    if len(e)==0: return None
    py=(e.groupby('y')[col].mean()-xb.groupby('y')[col].mean()).dropna()*s
    ny=e.groupby('y')[col].size()
    t=py.mean()/(py.std(ddof=1)/np.sqrt(len(py))) if len(py)>2 else np.nan
    rec=e[e.y>=2024]; recb=xb[xb.y>=2024]
    # week-clustered t: excess vs same-week class mean, one obs per week
    return dict(event=ev,cut=cut,H=H,n=len(e),weeks=e.week.nunique(),after=100*e[col].mean(),base=100*xb[col].mean(),
        pooled_edge=100*s*(e[col].mean()-xb[col].mean()),yr_edge=100*py.mean(),t=t,yrs_pos=f"{(py>0).sum()}/{len(py)}",
        edge2426=100*s*(rec[col].mean()-recb[col].mean()) if len(rec) else np.nan,hit=100*((s*e[col])>0).mean(),
        peryear=dict((int(k),(round(100*v,2),int(ny[k]))) for k,v in py.items()))
if __name__=='__main__':
    pd.set_option('display.width',250); pd.set_option('display.max_columns',30)
    res={}
    for cls,data,rule in (('crypto',crypto_daily(),'W-SUN'),('indices',index_daily(),'W-FRI')):
        df=pd.concat([events(d,rule).assign(sym=s) for s,d in data.items()]); res[cls]=df
        df.to_csv(f'{R}/runs/research/checker424/events_{cls}.csv.gz',index=False)
        cuts=['all','with','against']+(['vol','with_vol'] if cls=='crypto' else [])
        for weekly in (False,True):
            rows=[score(df,e,c,H,weekly) for e in SIGN for c in cuts for H in (1,2,4)]
            t=pd.DataFrame([r for r in rows if r]); 
            print(f'\n=== {cls} {"ONE PER WEEK" if weekly else "pooled events"} ==='); print(t.drop(columns='peryear').round(2).to_string(index=False))
            t.to_csv(f'{R}/runs/research/checker424/table_{cls}_{"weekly" if weekly else "events"}.csv',index=False)
