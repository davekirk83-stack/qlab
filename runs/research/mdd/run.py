import sys, io, contextlib, numpy as np, pandas as pd
sys.argv=["x"]
with contextlib.redirect_stdout(io.StringIO()):
    src=open("src/research/connors_stack.py").read(); exec(src[:src.index("res = {}")])
    res={}; cols={}
    for nm,f in (("NDX","NDX"),("SPX","SPX")):
        d=load(f)
        for s,(e,x) in strategies(d).items():
            if s.startswith("IBS"): continue
            cols[f"{s}|{nm}"],_=sleeve_daily(d,e,x,1.0)
    CON=pd.DataFrame(cols).fillna(0.0)
def mdd(d,n_of=(4,5),ma200=True,exit_="ma5"):
    c=d.close; dn=(c<c.shift(1)).astype(int).rolling(n_of[1]).sum()>=n_of[0]; e=dn&(c<c.rolling(5).mean())
    if ma200: e=e&(c>c.rolling(200).mean())
    if exit_=="ma5": x=c>c.rolling(5).mean()
    elif exit_=="yh": x=c>d.high.shift(1)
    else: x=None
    return e,x
def tr(d,e,x,hold=None):
    c=d.close.values; n=len(c); out=[]; i=0; ev=e.values; xv=x.values if x is not None else None
    while i<n-1:
        if ev[i]:
            j=i+1
            while j<n-1 and not ((xv is not None and xv[j]) or (hold and j-i>=hold)): j+=1
            out.append((d.index[i],d.index[j],(c[j]/c[i]-1)*1e4-1.0-1.9*(j-i),j-i)); i=j
        else: i+=1
    return pd.DataFrame(out,columns=["t0","t1","bp","n"])
def st(T):
    if len(T)<5: return f"n {len(T)}"
    w=T.bp[T.bp>0].sum(); l=-T.bp[T.bp<=0].sum()
    return f"n {len(T):3d} {T.bp.mean():+6.1f}bp t {T.bp.mean()/T.bp.std()*np.sqrt(len(T)):+4.1f} win {(T.bp>0).mean():.0%} PF {w/l if l>0 else 9.9:.2f}"
def rep(lab,d,**kw):
    hold=kw.pop("hold",None); e,x=mdd(d,**kw); T=tr(d,e,x,hold); y=pd.DatetimeIndex(T.t0).year
    print(f"  {lab:34s} all {st(T)} | 2000-08 {st(T[y<2009])} | 2009-26 {st(T[y>=2009])} | 2019-26 {st(T[y>=2019])} | per yr {len(T)/27:.1f} | sum {T.bp.sum()/100:+.0f}%"); return T
D={f:load(f) for f in ("SPX","NDX","DJI","RUT","DAX","FTSE","N225")}
print("T1 source settings"); TT={}
for f in D: TT[f]=rep(f,D[f])
print("Attempt A"); 
for f in ("SPX","NDX"): rep(f+" no 200-day filter",D[f],ma200=False); rep(f+" 3 of last 4",D[f],n_of=(3,4))
print("Attempt B")
for f in ("SPX","NDX"): rep(f+" exit close > yesterday's high",D[f],exit_="yh"); rep(f+" exit after 5 days",D[f],exit_="none",hold=5)
print("T2 beside CON (2016-2026 daily returns; CON sleeves at 0.25 size)")
conb=CON.sum(axis=1)
for f in ("SPX","NDX"):
    d=D[f]; T=TT[f]; r=d.close.pct_change().fillna(0); s=pd.Series(0.0,index=d.index); inpos=pd.Series(False,index=d.index)
    for _,w in T.iterrows():
        i=d.index.get_loc(w.t0); j=d.index.get_loc(w.t1); s.iloc[i+1:j+1]+=r.iloc[i+1:j+1].values; inpos.iloc[i+1:j+1]=True
    a=s["2016":]; b=conb.reindex(a.index).fillna(0); conin=(CON[[c for c in CON.columns if c.endswith(f)]].abs().sum(axis=1)>0).reindex(d.index).fillna(False)
    flat_at_entry=[not conin.loc[w.t0:w.t1].iloc[1:].any() if len(conin.loc[w.t0:w.t1])>1 else True for _,w in T.iterrows()]
    part=[conin.loc[w.t0:w.t1].iloc[1:].mean() if len(conin.loc[w.t0:w.t1])>1 else 0 for _,w in T.iterrows()]
    T2=T.assign(flat=flat_at_entry,part=part); y=pd.DatetimeIndex(T2.t0).year; Q=T2[y>=2016]
    print(f"  {f}: corr with CON book {a.corr(b):+.2f}; MDD days on which CON ({f} sleeves) is flat: {(inpos['2016':]&~conin['2016':]).sum()/max(1,inpos['2016':].sum()):.0%}; trades 2016-26 with CON flat throughout: {st(Q[Q.flat])} | with CON in for part or all: {st(Q[~Q.flat])}")
