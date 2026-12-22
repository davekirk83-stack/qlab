import numpy as np, pandas as pd
pd.set_option("display.width",250); pd.set_option("display.max_columns",30)
Z=pd.read_csv("runs/research/value_wide_panel.csv.gz",parse_dates=["date"])
B=["LARGE $10bn+","MID $2-10bn","SMALL $300m-2bn","MICRO $50-300m"]
def st(x):
    x=x.dropna(); return 1200*x.mean(), x.mean()/(x.std()/len(x)**.5)
def sc(Zb,mask,agg="mean",uagg="mean"):
    u=Zb.groupby("date").ret1.agg(uagg); b=Zb[mask].groupby("date").ret1.agg(agg); x=(b-u).dropna()
    a,t=st(x); h1=st(x[x.index.year<=2018])[0]; h2=st(x[x.index.year>=2019])[0]; l5=st(x[x.index>=x.index.max()-pd.DateOffset(years=5)])[0]
    return f"{a:+5.1f} (t {t:+.1f}) n {Zb[mask].groupby('date').size().median():.0f} h1 {h1:+.1f} h2 {h2:+.1f} l5 {l5:+.1f}"
print("== 1 recompute")
for b in B+["ALL"]:
    Zb=Z if b=="ALL" else Z[Z.band==b]
    hi=Zb[Zb.f>=7].groupby("date").ret1.mean(); lo=Zb[Zb.f<=3].groupby("date").ret1.mean(); a,t=st(hi-lo)
    print(b,"| MAGIC5",sc(Zb,Zb.mf_pct<=.2),"| MAGIC10",sc(Zb,Zb.mf_pct<=.1),"| ACQ5",sc(Zb,Zb.acq_pct<=.2),"| F7-9",sc(Zb,Zb.f>=7),f"| F hi-lo {a:+.1f} (t {t:+.1f})")
print("band NaN rows",Z.band.isna().sum(), Z[Z.band.isna()].ticker.unique()[:20], Z[Z.band.isna()].mcap.describe())
print("== 4 returns")
for b in B:
    r=Z[Z.band==b].ret1; print(b, "p1 %.3f p50 %.3f p99 %.3f mean %.4f  >+100%% %.4f%%  <-70%% %.4f%%  ==2.0 n=%d  ==0 %.3f%% <=-0.99 n=%d"%(r.quantile(.01),r.median(),r.quantile(.99),r.mean(),100*(r>1).mean(),100*(r<-.7).mean(),(r>=2).sum(),100*(r==0).mean(),(r<=-.99).sum()))
M=Z[Z.band==B[3]].copy()
print("micro capped rows in F7-9:",((M.ret1>=2)&(M.f>=7)).sum()," >100% in F7-9:",((M.ret1>1)&(M.f>=7)).sum(), "of", (M.f>=7).sum())
g=M.groupby("date").ret1; M["rw"]=M.ret1.clip(g.transform(lambda s:s.quantile(.01)),g.transform(lambda s:s.quantile(.99)),axis=0)
M2=M.assign(ret1=M.rw)
for lab,D,ag,ua in [("base",M,"mean","mean"),("wins1/99",M2,"mean","mean"),("median list v median band",M,"median","median"),("median list v mean band",M,"median","mean")]:
    print(" micro",lab,"| MAGIC5",sc(D,D.mf_pct<=.2,ag,ua),"| MAGIC10",sc(D,D.mf_pct<=.1,ag,ua),"| ACQ5",sc(D,D.acq_pct<=.2,ag,ua),"| F7-9",sc(D,D.f>=7,ag,ua))
print("== 5 survivorship")
Z["yr"]=Z.date.dt.year; c=Z.groupby(["yr","band","date"]).size().groupby(["yr","band"]).mean().unstack().round(0); print(c[B])
first=Z.groupby("ticker").date.min(); print("tickers first seen by year", first.dt.year.value_counts().sort_index().to_dict())
Z["age"]=Z.groupby("ticker").cumcount(); print("mean months-in-panel so far, by band:",Z.groupby("band").age.mean().round(0).to_dict()); print("total months per ticker by modal band:",Z.groupby("ticker").size().groupby(Z.groupby("ticker").band.agg(lambda s:s.mode().iat[0])).mean().round(0).to_dict())
last=Z.groupby("ticker").date.max(); print("tickers whose last panel month is before 2026-06:",(last<"2026-06-30").sum(),"of",len(last))
uni=Z.groupby(["date","band"]).ret1.mean().unstack(); print("band universe by half, %/yr arithmetic:"); print((1200*uni.groupby(uni.index.year<=2018).mean()).round(1)[B])
# micro leavers: where did micro names go next month?
print("== 6 micro F-score robustness")
x=(M[M.f>=7].groupby("date").ret1.mean()-M.groupby("date").ret1.mean()).dropna(); n=M[M.f>=7].groupby("date").size()
print("names/month min/med/max",n.min(),n.median(),n.max(), "distinct tickers",M[M.f>=7].ticker.nunique())
print("by year %:",(100*x.groupby(x.index.year).sum()).round(1).to_dict()); print("years ahead",(x.groupby(x.index.year).sum()>0).sum())
print("best 5 months share:", x.sort_values().tail(5).round(3).to_dict(), "sum all %.3f"%x.sum(), " ex best 5 months: %+.1f t %+.1f"%st(x.sort_values().iloc[:-5]))
L=M[M.f>=7].copy(); L["contrib"]=(L.ret1-L.date.map(M.groupby("date").ret1.mean()))/L.date.map(n); top=L.sort_values("contrib").tail(5); print(top[["date","ticker","mcap","px","dv","ret1","contrib"]])
D=M.drop(top.index); print(" ex top5 stock-months:",sc(D,D.f>=7)); top20=L.sort_values("contrib").tail(20); D=M.drop(top20.index); print(" ex top20 stock-months:",sc(D,D.f>=7))
D=M[M.dv>=5e5]; print(" dv>=500k both:",sc(D,D.f>=7)); D=M[M.dv>=1e6]; print(" dv>=1m both:",sc(D,D.f>=7)); D=M[M.px>=5]; print(" px>=5 both:",sc(D,D.f>=7))
vw=L.groupby("date").apply(lambda d:np.average(d.ret1,weights=d.mcap)); print(" value-weighted list v EW band: %+.1f t %+.1f"%st(vw-M.groupby("date").ret1.mean()), " v VW band: %+.1f t %+.1f"%st(vw-M.groupby("date").apply(lambda d:np.average(d.ret1,weights=d.mcap))))
ds=sorted(M.date.unique()); sets={d:set(s) for d,s in L.groupby("date").ticker}; to=[len(sets[ds[i]]-sets.get(ds[i-1],set()))/len(sets[ds[i]]) for i in range(1,len(ds)) if ds[i] in sets]
to=np.mean(to); print(" one-way monthly turnover %.3f -> cost at 1%% round trip %.2f%%/yr; net %+.1f"%(to,12*to,st(x)[0]-12*to))
# why leave: next month still micro? 
for lab,mask in [("MAGIC5",M.mf_pct<=.2),("ACQ5",M.acq_pct<=.2),("MAGIC10",M.mf_pct<=.1)]:
    s={d:set(v) for d,v in M[mask].groupby("date").ticker}; t=np.mean([len(s[ds[i]]-s.get(ds[i-1],set()))/len(s[ds[i]]) for i in range(1,len(ds)) if ds[i] in s]); xx=(M[mask].groupby("date").ret1.mean()-M.groupby("date").ret1.mean()); print(f" {lab} turnover {t:.3f} cost {12*t:.1f}%/yr net {st(xx)[0]-12*t:+.1f}")
# F-score by f value micro, and monotonicity across bands
print(Z.groupby(["band","f"]).ret1.agg(["mean","count"]).assign(mean=lambda d:1200*d["mean"]).unstack(0).round(1))
# size interaction test: micro excess minus large excess
for lab,col,thr in [("F7-9","f",None),("MAGIC10","mf_pct",.1),("ACQ5","acq_pct",.2)]:
    def ex(b):
        Zb=Z[Z.band==b]; m=(Zb.f>=7) if thr is None else (Zb[col]<=thr); return Zb[m].groupby("date").ret1.mean()-Zb.groupby("date").ret1.mean()
    print(f" {lab}: micro-minus-large edge %+.1f t %+.1f; micro-minus-(avg other 3) %+.1f t %+.1f"%(st(ex(B[3])-ex(B[0]))+st(ex(B[3])-(ex(B[0])+ex(B[1])+ex(B[2]))/3)))
