# checker 514 library: own loading, swings, trade simulation, event detection. Only S.walk is imported from the repo.
import sys, os, pickle, numpy as np, pandas as pd, warnings
from numba import njit
warnings.filterwarnings("ignore")
ROOT="/home/claude/qlab"; HERE=f"{ROOT}/runs/research/checker514"; sys.path.insert(0,f"{ROOT}/src")
import structure_scanner as S
AGG={"open":"first","high":"max","low":"min","close":"last","vol":"sum"}
BUILD={"BTCUSDT":"crypto","ETHUSDT":"crypto","SOLUSDT":"crypto","XRPUSDT":"crypto","BNBUSDT":"crypto","DOGEUSDT":"crypto","ADAUSDT":"crypto","LINKUSDT":"crypto",
 "USATECHIDXUSD":"index","USA500IDXUSD":"index","USA30IDXUSD":"index","USSC2000IDXUSD":"index","DEUIDXEUR":"index","GBRIDXGBP":"index",
 "XAUUSD":"metals/oil","XAGUSD":"metals/oil","LIGHTCMDUSD":"metals/oil","BRENTCMDUSD":"metals/oil"}
UNSEEN={"AVAXUSDT":"crypto","LTCUSDT":"crypto","FRAIDXEUR":"index","JPNIDXJPY":"index","AUSIDXAUD":"index","HKGIDXHKD":"index"}
ALL={**BUILD,**UNSEEN}
def cost(n):
    g=ALL[n]
    if g=="crypto": return 0.0014,0.0
    if g=="index" or n=="XAUUSD": return 0.0001,0.00018
    return 0.0003,0.00018
@njit(cache=True)
def swing_low_conf(L,n):
    """out[k] = low of the most recent swing low (n bars each side) whose confirmation bar (i+n) is <= k"""
    N=len(L); out=np.full(N,np.nan); last=np.nan
    for k in range(N):
        i=k-n
        if i>=n:
            ok=True; v=L[i]
            for q in range(i-n,i):
                if L[q]<=v: ok=False; break
            if ok:
                for q in range(i+1,i+n+1):
                    if L[q]<v: ok=False; break
            if ok: last=v
        out[k]=last
    return out
@njit(cache=True)
def sim(O,H,L,C,SL,k,e,stop,maxb):
    """long from close of bar k at e; stop; once 1R up trail to last confirmed 4h swing low x0.999 if above stop and below close; time limit maxb bars"""
    N=len(C); risk=e-stop; st=stop; armed=False; end=min(k+maxb,N-1)
    for kx in range(k+1,end+1):
        if L[kx]<=st: return min(st,O[kx])-e,kx
        if (not armed) and H[kx]>=e+risk: armed=True
        s=SL[kx]*0.999
        if armed and s==s and st<s and s<C[kx]: st=s
    return C[end]-e,end
def load(n):
    d=pd.read_pickle(f"{HERE}/cache/{n}.pkl"); d.index=d.index.as_unit("ns"); d4=d.resample("4h").agg(AGG).dropna(); dd=d.resample("1D").agg(AGG).dropna()
    t=d.index; t4=d4.index
    tr=(dd.close.ewm(span=50,adjust=False).mean()>dd.close.ewm(span=200,adjust=False).mean()).shift(1)
    up15=tr.reindex(t.normalize(),method="ffill").fillna(False).values.astype(bool); up4=tr.reindex(t4.normalize(),method="ffill").fillna(False).values.astype(bool)
    cl,cur,X=S.walk(d4)
    SL4=swing_low_conf(d4.low.values,5)
    # on 15m bars: a 4h swing low confirmed at close of 4h bar k is usable from the first 15m bar at/after t4[k]+4h
    s=pd.Series(SL4,index=t4+pd.Timedelta(hours=4)); SL15=s.reindex(t,method="ffill").values
    # last 15m bar index inside each 4h bar
    last15=np.searchsorted(t.asi8,(t4+pd.Timedelta(hours=4)).asi8)-1
    return dict(n=n,grp=ALL[n],d=d,d4=d4,dd=dd,t=t,t4=t4,up15=up15,up4=up4,cl=cl,cur=cur,SL4=SL4,SL15=SL15,last15=last15,
                O=d.open.values,H=d.high.values,L=d.low.values,C=d.close.values,O4=d4.open.values,H4=d4.high.values,L4=d4.low.values,C4=d4.close.values)
def mk(P,k,kx,e,stop,pnl,tf,extra):
    c,f=cost(P["n"]); t=P["t"] if tf==15 else P["t4"]; te=t[k]+pd.Timedelta(minutes=15 if tf==15 else 240); tx=t[kx]+pd.Timedelta(minutes=15 if tf==15 else 240)
    days=(t[kx]-t[k]).total_seconds()/86400; net=pnl/e-2*c-f*days; risk=e-stop
    return dict(mkt=P["n"],grp=P["grp"],t=te,tx=tx,k=k,e=e,stop=stop,sf=risk/e,pct=net*100,R=net*e/risk,days=days,**extra)
def slow_trades(P,tf=4):
    """buy the scanner's confirming 4h close of an up-break; stop RH-0.1w; tf=4: simulate on 4h bars (180), tf=15: on 15m bars (2880)"""
    out=[]; busy=-1
    for r in P["cl"]:
        if r["exit"]!=1: continue
        j=r["end"]; w=r["RH"]-r["RL"]; e=P["C4"][j]; stop=r["RH"]-0.1*w
        if tf==4:
            if j<=busy or j+2>=len(P["C4"]): continue
            pnl,kx=sim(P["O4"],P["H4"],P["L4"],P["C4"],P["SL4"],j,e,stop,180); k=j
        else:
            k=int(P["last15"][j])
            if k<=busy or k+8>=len(P["C"]): continue
            pnl,kx=sim(P["O"],P["H"],P["L"],P["C"],P["SL15"],k,e,stop,2880)
        busy=kx; out.append(mk(P,k,kx,e,stop,pnl,tf,dict(w=w,RH=r["RH"],RL=r["RL"],up=bool(P["up4"][j]),ext=(e-r["RH"])/w,det=P["t4"][r["det"]]+pd.Timedelta(hours=4))))
    return out
def fast_trades(P,maxn=2,sfrac=0.3):
    """first 1h close above RH of a live range (hour before closed <= RH); stop e-0.3w; max 2 entries per range; 15m sim"""
    out=[]; busy=-1; t=P["t"]; C=P["C"]; mn=t.minute.values; N=len(C)
    for r in P["cl"]+([P["cur"]] if P["cur"] else []):
        a=int(np.searchsorted(t.asi8,(P["t4"][r["det"]]+pd.Timedelta(hours=4)).value))
        b=min(int(np.searchsorted(t.asi8,(P["t4"][r["end"]]+pd.Timedelta(hours=4)).value))-1,N-1) if "end" in r else N-1   # last 15m bar of the end bar (owner goes one bar further; that bar is minute 00 so never an hour close)
        RH=r["RH"]; w=RH-r["RL"]; n=0
        for k in range(max(a,8),b+1):
            if mn[k]!=45 or k<=busy or n>=maxn or not (C[k]>RH and C[k-4]<=RH): continue
            e=C[k]; stop=e-sfrac*w; pnl,kx=sim(P["O"],P["H"],P["L"],C,P["SL15"],k,e,stop,2880); busy=kx; n+=1
            out.append(mk(P,k,kx,e,stop,pnl,15,dict(w=w,RH=RH,RL=r["RL"],up=bool(P["up15"][k]),ext=(e-RH)/w,det=P["t4"][r["det"]]+pd.Timedelta(hours=4),hourgap=(t[k]-t[k-4]).total_seconds()/3600)))
    return out
def summ(T):
    if not len(T): return "0 trades"
    T=T.sort_values("t"); cum=T.R.cumsum(); dd=(cum-np.maximum(cum.cummax(),0)).min(); m=T.groupby(T.t.dt.tz_localize(None).dt.to_period("M")).R.sum(); a=T[T.t<"2024"]; b=T[T.t>="2024"]
    return f"{len(T):4d} trades | won {(T.R>0).mean():.0%} | {T.R.mean():+.2f}R ({T.pct.mean():+.2f}%) | total {T.R.sum():+6.1f}R | worst fall {dd:+5.1f}R | 2020-23 {a.R.mean():+.2f} ({len(a)}) 2024-26 {b.R.mean():+.2f} ({len(b)}) | months up {(m>0).mean():.0%} | hold {T.days.median():.1f}d"
def load_all(names):
    f=f"{HERE}/cache/P.pkl"
    if os.path.exists(f): P=pickle.load(open(f,"rb"))
    else:
        P={n:load(n) for n in ALL}; pickle.dump(P,open(f,"wb"))
    return {n:P[n] for n in names}
