import pandas as pd, numpy as np, sys
sys.path.insert(0,"runs/research/vol_rsi"); from run import ld
def rsi_w(c,n):
    d=c.diff(); u=d.clip(lower=0).ewm(alpha=1/n,adjust=False).mean(); w=(-d.clip(upper=0)).ewm(alpha=1/n,adjust=False).mean(); return 100-100/(1+u/w)
def rsi_c(c,n):
    d=c.diff(); u=d.clip(lower=0).rolling(n).mean(); w=(-d.clip(upper=0)).rolling(n).mean(); return 100-100/(1+u/w)
def stats(r):
    r=r.dropna(); e=(1+r).cumprod(); yrs=len(r)/252; return e.iloc[-1]**(1/yrs)-1, r.mean()/r.std()*np.sqrt(252), (e/e.cummax()-1).min()
def f(s): return f"{s[0]*100:+6.1f}%/yr Sh {s[1]:.2f} DD {s[2]*100:5.1f}%"
V={k:ld(k) for k in ("VIXM","VIXY","SPY","QQQ","VIX")}
def overlay(sig_src,trade,eq,rsi,n,X,cost,lag,hold,a,b):
    c=V[sig_src]; R=rsi(c,n); s=((R.shift(1)<X)&(R>=X)).shift(lag,fill_value=False)
    on=s.copy()
    for h in range(1,hold): on=on|s.shift(h,fill_value=False)
    tr=V[trade].pct_change(); e=V[eq].pct_change()
    pos=on.shift(1,fill_value=False).reindex(tr.index,fill_value=False)      # held during day t+1
    ent=s.shift(1,fill_value=False).reindex(tr.index,fill_value=False)
    leg=(tr*pos - cost*ent).loc[a:b]; comb=(e.reindex(leg.index)+leg)
    return leg, comb, e.reindex(leg.index), int(ent.loc[a:b].sum())
def table(title,sig_src,trade,eq,rsi,cost,lag=0,hold=1,a="2011-01-11",b="2026-09-30",cells=None,split=False):
    print("\n"+title); base=None; better=0; tot=0
    for X in (80,85,90,95):
        for n in range(2,8):
            if cells and (X,n) not in cells: continue
            leg,comb,e,k=overlay(sig_src,trade,eq,rsi,n,X,cost,lag,hold,a,b)
            if base is None: base=stats(e); print(f" {eq} alone: {f(base)}")
            sc=stats(comb); sl=stats(leg); tot+=1; ok= sc[0]>base[0] and sc[2]>base[2]; better+=ok
            line=f" X{X} n{n}: trades {k:3d} | alone {sl[0]*100:+5.1f}%/yr DD {sl[2]*100:5.1f}% | with {eq}: {f(sc)} | Sharpe {sc[1]-base[1]:+.2f} {'BETTER' if ok else ''}"
            if split:
                for aa,bb in (("2011-01-11","2018-12-31"),("2019-01-01","2026-12-31")):
                    l2,c2,e2,k2=overlay(sig_src,trade,eq,rsi,n,X,cost,lag,hold,aa,bb); s2=stats(c2); b2=stats(e2)
                    line+=f" | {aa[:4]}-{bb[2:4]}: ret {100*(s2[0]-b2[0]):+.1f} DD {100*(s2[2]-b2[2]):+.1f}"
            print(line)
    print(f" cells with higher return AND smaller drawdown than {eq} alone: {better} of {tot}")
table("T1a reproduce, Wilder RSI, no cost, VIXM beside SPY","VIXM","VIXM","SPY",rsi_w,0)
table("T1b reproduce, simple-average RSI, no cost, VIXM beside SPY","VIXM","VIXM","SPY",rsi_c,0)
for nm,r in (("Wilder",rsi_w),("simple",rsi_c)):
    table(f"T2 honest {nm}: 10bp cost, to Dec 2026, halves","VIXM","VIXM","SPY",r,0.001,b="2026-12-31",split=True)
    table(f"T2 look-ahead check {nm}: entry one day late, 10bp","VIXM","VIXM","SPY",r,0.001,lag=1,b="2026-12-31")
    table(f"T3 {nm}: beside QQQ, 10bp","VIXM","VIXM","QQQ",r,0.001,b="2026-12-31",split=True)
    table(f"T3 {nm}: VIXY in place of VIXM beside SPY, 10bp","VIXY","VIXY","SPY",r,0.001,b="2026-12-31",split=True)
    table(f"Attempt A {nm}: hold 2 days, 10bp","VIXM","VIXM","SPY",r,0.001,hold=2,b="2026-12-31")
    table(f"Attempt A {nm}: hold 3 days, 10bp","VIXM","VIXM","SPY",r,0.001,hold=3,b="2026-12-31")
    table(f"Attempt B {nm}: signal on spot VIX, trade VIXM, 10bp","VIX","VIXM","SPY",r,0.001,b="2026-12-31",split=True)
