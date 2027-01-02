import pandas as pd, numpy as np, math, sys
from math import erf
sys.path.insert(0,"runs/research/vol_rsi")
def N_(x): return 0.5*(1+np.vectorize(erf)(x/math.sqrt(2)))
def bs(S,K,T,s,call):
    S=np.asarray(S,float); T=np.maximum(np.asarray(T,float),0); out=np.where(call,np.maximum(S-K,0),np.maximum(K-S,0)).astype(float)
    m=T>1e-9; v=s*np.sqrt(np.where(m,T,1)); d1=(np.log(S/K)+0.5*v*v)/v; d2=d1-v
    c=S*N_(d1)-K*N_(d2); p=c-S+K
    return np.where(m,np.where(call,c,p),out)
T=pd.read_csv("runs/research/nm_exit_fixes_base_trades.csv"); T["e"]=pd.to_datetime(T.entry_t,utc=True); T["x"]=pd.to_datetime(T.exit_t,utc=True)
ny=lambda t: t.dt.tz_convert("America/New_York")
x=pd.read_csv("data_alpaca/QQQ_1m.csv.gz",index_col=0); x.index=pd.to_datetime(x.index,utc=True,format="ISO8601"); xn=x.index.tz_convert("America/New_York")
x["d"]=xn.date; x["m"]=xn.hour*60+xn.minute; rth=x[(x.m>=570)&(x.m<960)]; dclose=rth.groupby("d").close.last(); dlastm=rth.groupby("d").m.last()+1
v=pd.read_csv("data_hist/VIX_yahoo.csv",index_col=0); v=v[pd.to_datetime(v.index,errors="coerce").notna()]; v.index=pd.to_datetime(v.index); vix=pd.to_numeric(v["Close"],errors="coerce").dropna().shift(1)
T["d"]=ny(T.e).dt.date; T["me"]=ny(T.e).dt.hour*60+ny(T.e).dt.minute; T["mx"]=ny(T.x).dt.hour*60+ny(T.x).dt.minute
T["cm"]=T.d.map(dlastm); T["Sc"]=T.d.map(dclose); T["vix"]=pd.to_datetime(T.d).map(vix); T=T.dropna(subset=["vix","Sc","cm"])
T["idx"]=T.ret*1e4                                   # index trade, bp of notional, spread included
Y=252*390.0; T["T0"]=(T.cm-T.me).clip(lower=0)/Y; T["T1"]=(T.cm-T.mx).clip(lower=0)/Y; call=(T.side>0).values
def run(volk,N,cost,mode):
    s=T.vix.values*1.25/100*volk; S0=T.entry.values; K=S0
    p0=bs(S0,K,T.T0.values,s,call)
    if mode=="O1": v1=bs(T.exit.values,K,T.T1.values,s,call)
    elif mode=="O2": v1=bs(T.Sc.values,K,0*T.T1.values,s,call)
    else:                                              # debit spread held to the close
        K2=S0*(1+np.where(call,1,-1)*s*np.sqrt(T.T0.values)); p0=p0-bs(S0,K2,T.T0.values,s,call); v1=bs(T.Sc.values,K,0*T.T1.values,s,call)-bs(T.Sc.values,K2,0*T.T1.values,s,call)
    return N*(v1-p0)/S0*1e4-cost*N, p0/S0*1e4
def st(r,lab):
    r=pd.Series(r,index=T.index); day=r.groupby(T.d).sum(); d=pd.Series(day.values,index=pd.to_datetime(day.index)); mo=d.groupby(d.index.to_period("M")).sum(); yrs=10.9; y=d.index.year
    cum=d.cumsum(); dd=(cum-cum.cummax()).min()
    return f"{lab:44s} {r.mean():+6.2f}bp/trade | {d.sum()/yrs/100:+6.2f}%/yr | 2016-20 {d[y<2021].sum()/5/100:+6.2f} 2021-26 {d[y>=2021].sum()/5.9/100:+6.2f} | worst day {d.min()/100:+.2f}% worst month {mo.min()/100:+.2f}% max fall {dd/100:+.1f}% | win {(r>0).mean():.0%}"
print(st(T.idx.values,"INDEX trade (live rule, spread in)")); _,prem=run(1,1,0,"O1"); print(f"premium at entry: median {np.median(prem):.0f}bp of the index, time to close median {np.median((T.cm-T.me)):.0f} min")
for volk in (1.0,0.8,1.2):
    print(f"--- volatility guess x{volk}")
    for mode,ml in (("O1","O1 option, same exits"),("O2","O2 option held to the close"),("SP","debit spread held to the close")):
        for N in (1,2):
            for cost in (1.1,4.4) if (volk==1.0) else (1.1,):
                r,_=run(volk,N,cost,mode); print(st(r,f"{ml}, N={N}, cost {cost}bp"))
