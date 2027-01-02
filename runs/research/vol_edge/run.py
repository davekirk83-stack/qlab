import pandas as pd, numpy as np, sys
sys.path.insert(0,"runs/research/vol_rsi"); from run import ld
vix,v3,spy,vxy=ld("VIX"),ld("VIX3M"),ld("SPY"),ld("VIXY")
D=pd.DataFrame({"vix":vix,"v3":v3,"spy":spy,"vxy":vxy}).dropna()
D["erv"]=D.spy.pct_change().rolling(10).std()*np.sqrt(252)*100; D["evrp"]=D.vix-D.erv; D["con"]=D.vix<D.v3
D["r"]=D.vxy.pct_change()
def target(D,fixed=None):
    sz=(D.vix/100) if fixed is None else fixed
    w=pd.Series(0.0,index=D.index)
    w[(D.evrp>0)&D.con]=-sz; w[(D.evrp<=0)&D.con]=-0.5*sz; w[(D.evrp<=0)&~D.con]=sz
    return w
def bt(D,cost=0.0005,lag=1,fixed=None,band=0.02):
    tg=target(D,fixed).shift(lag).fillna(0); w=[]; cur=0.0
    for x in tg.values:
        if abs(x-cur)>band or (x==0 and cur!=0) or np.sign(x)!=np.sign(cur): cur=x
        w.append(cur)
    w=pd.Series(w,index=D.index); ret=w*D.r - cost*w.diff().abs().fillna(0)
    return ret.dropna(), w
def st(r):
    r=r.dropna(); e=(1+r).cumprod(); y=len(r)/252; mo=r.groupby(r.index.to_period("M")).sum(); yr=r.groupby(r.index.year).sum()
    return f"{(e.iloc[-1]**(1/y)-1)*100:+6.1f}%/yr Sh {r.mean()/r.std()*np.sqrt(252):.2f} maxDD {(e/e.cummax()-1).min()*100:5.1f}% worst month {mo.min()*100:+.1f}% worst yr {yr.min()*100:+.1f}%"
print("data",D.index[0].date(),D.index[-1].date(),len(D))
r,w=bt(D); print("T1 source settings 2011-May 2025, 5bp:",st(r[:"2025-05-31"]), "| short",f"{(w<0).mean():.0%}","cash",f"{(w==0).mean():.0%}","long",f"{(w>0).mean():.0%}","| avg size",f"{w.abs().mean():.0%}")
for c in (0.0005,0.002):
    r,w=bt(D,cost=c); print(f"T2 to Dec 2026, {c*1e4:.0f}bp: all {st(r)}"); print(f"     2011-18 {st(r[:'2018'])}"); print(f"     2019-26 {st(r['2019':])}")
r2,_=bt(D,cost=0.002,lag=2); print("T2 harsh check, signal a full day late, 20bp:",st(r2))
r,w=bt(D,cost=0.002); print("T3 TRUE out-of-sample Jun 2025-Dec 2026, 20bp:",st(r["2025-06-01":]),"| total",f"{((1+r['2025-06-01':]).prod()-1)*100:+.1f}%")
print("by year (20bp):"," ".join(f"{y}:{v*100:+.0f}%" for y,v in r.groupby(r.index.year).apply(lambda x:(1+x).prod()-1).items()))
e=(1+r).cumprod(); dd=e/e.cummax()-1; t=dd.idxmin(); pk=e[:t].idxmax(); rec=e[t:][e[t:]>=e[pk]].index
print("worst fall:",f"{dd.min()*100:.1f}% from {pk.date()} to {t.date()}, recovered {rec[0].date() if len(rec) else 'not yet'}")
print("T4 per GBP 395 (20bp): GBP a year",round(395*r.mean()*252,1),"| worst fall GBP",round(395*dd.min(),1),"| worst day",f"{r.min()*100:.1f}%")
for fx in (0.10,0.15,0.20):
    rf,_=bt(D,cost=0.002,fixed=fx); print(f"Attempt A fixed size {fx:.0%}: {st(rf)} | OOS Jun25-: {((1+rf['2025-06-01':]).prod()-1)*100:+.1f}%")
sp=D.spy.pct_change().reindex(r.index); print("Attempt B beside SPY: corr",round(r.corr(sp),2),"| SPY alone",st(sp),"| SPY + strategy",st(sp+r))
pd.DataFrame({"ret":r,"w":w.reindex(r.index)}).to_csv("runs/research/vol_edge/daily.csv")
