import numpy as np, pandas as pd
COST={"NQ":2.2,"SP":0.7,"DJ":4.0,"DAX":3.0}
def bars(k,tf):
    if tf=="1D":
        d=pd.read_pickle(f"{k}_1m.pkl")
        return d.resample("24h",offset="22h",label="left",closed="left").agg({"open":"first","high":"max","low":"min","close":"last"}).dropna()
    return pd.read_pickle(f"{k}_{tf}.pkl")
def ind(d):
    c,h,l=d.close,d.high,d.low; x=d.copy()
    for n in (20,50,200): x[f"e{n}"]=c.ewm(span=n,adjust=False).mean()
    pc=c.shift(); tr=pd.concat([h-l,(h-pc).abs(),(l-pc).abs()],axis=1).max(axis=1); x["atr"]=tr.rolling(14).mean()
    x["ma"]=c.rolling(20).mean(); sd=c.rolling(20).std(ddof=0); x["sd"]=sd; x["up"]=x.ma+2*sd; x["lo"]=x.ma-2*sd
    bw=4*sd/x.ma; x["bw"]=bw
    x["sq"]=(bw<bw.rolling(500,min_periods=200).quantile(0.2)).astype(float).rolling(6).max().fillna(0).astype(bool)
    dl=c.diff(); g=dl.clip(lower=0).ewm(alpha=0.5,adjust=False).mean(); ls=(-dl.clip(upper=0)).ewm(alpha=0.5,adjust=False).mean()
    x["rsi2"]=100-100/(1+g/ls.replace(0,np.nan)); x.loc[ls==0,"rsi2"]=100
    x["tu"]=x.e50>x.e200; x["td"]=x.e50<x.e200
    return x
def fin_count(t0,t1):
    # number of 22:00 UTC stamps with t0 < T <= t1 on weekdays, Friday x3
    n=0; T=t0.normalize()+pd.Timedelta(hours=22)
    if T<=t0: T+=pd.Timedelta(days=1)
    while T<=t1:
        wd=T.dayofweek
        if wd<4: n+=1
        elif wd==4: n+=3
        T+=pd.Timedelta(days=1)
    return n
def sim(x,mk,sig,ex,side,k,maxb,entry="open",exit_at="open",spread=None):
    """sig, ex: bool arrays (signal at bar close; exit condition at bar close). side +1/-1. Returns DataFrame of trades."""
    o,h,l,c,atr=(x[n].values for n in ("open","high","low","close","atr")); idx=x.index; N=len(x)
    sp=COST[mk] if spread is None else spread; out=[]; i=0; sigi=np.flatnonzero(sig&np.isfinite(atr)&np.isfinite(x.e200.values)); p=0; free=0
    for i in sigi:
        if i<free or i+1>=N: continue
        a=atr[i]
        if entry=="open": e=o[i+1]; j0=i+1; t0=idx[i+1]
        else: e=c[i]; j0=i+1; t0=idx[i]+ (idx[1]-idx[0])
        st=e-side*k*a if k else None; px=None
        for j in range(j0,N):
            if st is not None:
                if side>0 and l[j]<=st: px=min(st,o[j]); xj=j; free=j; break
                if side<0 and h[j]>=st: px=max(st,o[j]); xj=j; free=j; break
            if ex[j] or (j-j0+1)>=maxb or j==N-1:
                if exit_at=="close" or j==N-1: px=c[j]; xj=j; free=j+1 if exit_at=="open" else j
                else: px=o[j+1]; xj=j+1; free=j+1
                break
        g=side*(px-e); f=fin_count(t0,idx[xj])*(1.9e-4 if side>0 else 0.5e-4)*e
        out.append((idx[i],side,g/a,(g-sp-f)/a,a,xj-j0))
    return pd.DataFrame(out,columns=["t","side","gross","net","atr","held"])
def per(t):
    return np.where(t<pd.Timestamp("2023-01-01"),"U1",np.where(t<pd.Timestamp("2025-11-01"),"U2","LY"))
def summ(df):
    if len(df)==0: return "n=0"
    df=df.assign(p=per(df.t)); s=f"n={len(df):5d} net {df.net.mean():+.3f} (gross {df.gross.mean():+.3f})"
    for p in ("U1","U2","LY"):
        q=df[df.p==p]; s+=f" {p} {q.net.mean():+.3f}[{len(q)}]"
    return s
def rules(x,line):
    c=x.close
    if line=="K1": return (x.tu&(c<x.lo)).values,(c>=x.ma).values,(x.td&(c>x.up)).values,(c<=x.ma).values,2,48
    if line=="K2": return (x.sq&(c>x.up)&x.tu).values,(c<x.ma).values,(x.sq&(c<x.lo)&x.td).values,(c>x.ma).values,1.5,48
    if line=="K3": return (x.tu&(x.rsi2<10)).values,(x.rsi2>70).values,(x.td&(x.rsi2>90)).values,(x.rsi2<30).values,2,24
