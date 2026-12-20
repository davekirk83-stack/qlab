import pandas as pd, numpy as np, sys
D="/home/claude/qlab/data_fxmacro/"
A="AU CA CH DE GB JP NO NZ SE".split()
x=pd.read_csv(D+"BIS_WS_XRU.csv.gz"); x=x[(x.FREQ=="D")&(x.COLLECTION=="A")&x.REF_AREA.isin(A)]
x["v"]=pd.to_numeric(x.OBS_VALUE,errors="coerce")
fx=x.pivot(index="TIME_PERIOD",columns="REF_AREA",values="v"); fx.index=pd.to_datetime(fx.index); fx=fx.sort_index()
c=pd.read_csv(D+"BIS_WS_CBPOL.csv.gz"); c=c[c.FREQ=="D"]; c["v"]=pd.to_numeric(c.OBS_VALUE,errors="coerce")
r=c.pivot(index="TIME_PERIOD",columns="REF_AREA",values="v"); r.index=pd.to_datetime(r.index); r=r.sort_index()
r=r[A+["US","XM"]].copy()
FF=int(sys.argv[1]) if len(sys.argv)>1 else 40
rf=r.ffill(limit=FF)
rf["DE"]=rf["DE"].where(rf.index<"1999-01-01",rf["XM"])
# month-end: last valid obs in each month
fxm=fx.resample("ME").last()   # last non-NaN in month
rm=rf.resample("ME").last()
fxm=fxm[:"2026-11-30"]; rm=rm[:"2026-11-30"]
lf=np.log(fxm)
gap=(rm[A].sub(rm["US"],axis=0))/100
ret=-(lf.diff())+gap.shift(1)/12   # return in month t uses rate at t-1
ret=ret["1976-01":]
avail=ret.notna()
FIN=0.01/12;TC=0.0002
def stats(w,name,show=True):
    # w: weights decided at end t-1 applied to month t (already shifted)
    w=w.reindex(ret.index).fillna(0)
    g=(w*ret.fillna(0)).sum(axis=1)
    to=w.diff().abs().sum(axis=1); to.iloc[0]=w.iloc[0].abs().sum()
    n=g-FIN*w.abs().sum(axis=1)-TC*to
    out={}
    for lab,a,b in [("IN","1976-01","2009-12"),("OUT","2010-01","2026-11"),("O1","2010-01","2017-12"),("O2","2018-01","2026-11")]:
        gg=g[a:b];nn=n[a:b]
        out[lab]=(gg.mean()*12*100,nn.mean()*12*100,nn.mean()/nn.std()*np.sqrt(12),nn.mean()/nn.std()*np.sqrt(len(nn)))
    if show: print(name+" | "+" | ".join(f"{k} g{v[0]:+.1f} n{v[1]:+.1f} S{v[2]:+.2f} t{v[3]:+.1f}" for k,v in out.items()))
    return g,n
def norm(w): return w.div(w.abs().sum(axis=1).replace(0,np.nan),axis=0).fillna(0)
# signals at month end s, position for s+1 requires ret available at s+1 -> need fx at s and rate at s
ok=(lf.notna()&gap.notna())   # known at s
ok=ok["1975-01":]
g_=gap.where(ok)
# L1
sgn=np.sign(g_.mean(axis=1))
w1=norm(ok.astype(float)).mul(sgn,axis=0).shift(1)
stats(w1,"L1 dollar carry")
def rank_ls(sig,k=3):
    w=pd.DataFrame(0.0,index=sig.index,columns=sig.columns)
    for d,row in sig.iterrows():
        s=row.dropna()
        kk=k if len(s)>=8 else 2
        if len(s)<2*kk: continue
        o=s.sort_values(kind="mergesort")
        w.loc[d,o.index[-kk:]]=0.5/kk; w.loc[d,o.index[:kk]]=-0.5/kk
    return w
w2=rank_ls(g_).shift(1); stats(w2,"L2 carry rank")
w3=rank_ls(g_.diff().where(ok)).shift(1); stats(w3,"L3 rate change")
# L4 trend 12m
full=-(lf.diff())+gap.shift(1)/12
m12=full.rolling(12).sum()
w4=norm(np.sign(m12).where(ok).fillna(0)).shift(1); stats(w4,"L4 trend 12m")
# L5
bask=full["1976-01":].mean(axis=1); idx=bask.cumsum()
s5=np.sign(idx-idx.rolling(10).mean())
w5=norm(ok.astype(float)).mul(s5.reindex(ok.index),axis=0).shift(1); stats(w5,"L5 regime")
# L6 value
e=pd.read_csv(D+"BIS_WS_EER.csv.gz"); e=e[(e.EER_TYPE=="R")&(e.EER_BASKET=="N")]; e["v"]=pd.to_numeric(e.OBS_VALUE,errors="coerce")
q=e.pivot_table(index="TIME_PERIOD",columns="REF_AREA",values="v"); q.index=pd.to_datetime(q.index)+pd.offsets.MonthEnd(0)
q["DE"]=q["XM"].where(q["XM"].notna(),q["DE"])
v=-(np.log(q[A])-np.log(q[A].shift(60)))
for lag in (0,1): stats(rank_ls(v.reindex(ok.index).shift(lag).where(ok)).shift(1),f"L6 value (REER lag {lag})")
print("--- variants")
# look-ahead test: same-month signal
stats(norm(ok.astype(float)).mul(sgn,axis=0),"L1 LOOKAHEAD(no shift)")
stats(rank_ls(g_),"L2 LOOKAHEAD")
# spot only vs carry part
# subsets
for sub in (["DE","GB","JP"],["DE","GB","JP","CH"],["AU","CA","NZ","NO","SE"]):
    o=ok[sub]; gs=g_[sub]
    stats(norm(o.astype(float)).mul(np.sign(gs.mean(axis=1)),axis=0).shift(1),"L1 sub "+",".join(sub))
    stats(norm(np.sign(m12[sub]).where(o).fillna(0)).shift(1),"L4 sub "+",".join(sub))
stats(rank_ls(g_[["DE","GB","JP","CH","AU","CA"]],2).shift(1),"L2 six, 2v2")
stats(norm(g_.apply(np.sign).fillna(0)).shift(1),"per-ccy carry sign (each vs USD)")
print("avail count by date:",ok.sum(axis=1)["1976-01"].iloc[0],ok.sum(axis=1)["1986-06"].iloc[0]); print(ok.idxmax())
print("L1 sign OUT: share long foreign",(sgn["2009-12":"2026-10"]>0).mean()); print(sgn["2009-12":"2026-10"].diff().abs().gt(0).sum(),"flips")
print("rate staleness: days since last raw obs at month ends (max per ccy since 1976)")
last=r.apply(lambda s:pd.Series(np.where(s.notna(),s.index,pd.NaT),index=s.index).ffill())
