import pandas as pd, numpy as np
x=pd.read_csv("data_alpaca/QQQ_1m.csv.gz",index_col=0); x.index=pd.to_datetime(x.index,utc=True,format="ISO8601")
c1=x.close
x5=x.resample("5min",label="left",closed="left").agg({"close":"last"}).dropna()
T=pd.read_csv("runs/research/nm_exit_fixes_base_trades.csv"); T["et"]=pd.to_datetime(T.entry_t,utc=True)
up=(x5.close.diff()>0).astype(int); dn=(x5.close.diff()<0).astype(int)
def run(s):
    g=(s==0).cumsum(); return s.groupby(g).cumsum()
su=run(up); sd=run(dn)
rows=[]
for _,t in T.iterrows():
    e=t.et; b=e-pd.Timedelta(minutes=5)   # entry at the open of bar e = close of 5-min bar starting e-5
    if b not in x5.index: continue
    st=(su if t.side>0 else sd).get(b,0); p0=x5.close.get(b)
    r={"et":e,"side":t.side,"streak":int(st),"y":e.year}
    for D in (5,10,15):
        bb=e+pd.Timedelta(minutes=D-5); p=x5.close.get(bb); r[f"m{D}"]=(p/p0-1)*t.side*1e4 if p is not None and not np.isnan(p) else np.nan
    rows.append(r)
R=pd.DataFrame(rows); R["sb"]=R.streak.clip(upper=5)
def st(v):
    v=v.dropna(); return f"{v.mean():+6.2f}bp t {v.mean()/v.std()*np.sqrt(len(v)):+5.1f} n {len(v):4d}" if len(v)>5 else f"n {len(v)}"
print("entries matched:",len(R)); print("MAP: signed move after entry, by streak at entry")
for k,g in R.groupby("sb"): print(f" streak {k}{'+' if k==5 else ' '}: 5m {st(g.m5)} | 10m {st(g.m10)} | 15m {st(g.m15)}")
print("OVERLAY: gain per delayed trade = -(move over D)")
for K in (3,4,5):
    for D in (5,10,15):
        g=R[R.streak>=K]; v=-g[f"m{D}"]; a=v[g.y<2021]; b=v[g.y>=2021]
        print(f" streak>={K} delay {D:2d}m: build {st(a)} | judged {st(b)} | all {st(v)} | share of trades {len(g)/len(R):.0%}")
