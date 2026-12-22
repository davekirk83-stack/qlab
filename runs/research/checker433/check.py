import numpy as np, pandas as pd
np.random.seed(433)
START="2006-05-01"; END="2026-12-22"
def load(f):
    d=pd.read_csv(f"data_commod/{f}.csv",parse_dates=["Date"]).set_index("Date").sort_index()
    d=d[d.index<END]
    d=d[(d[["Adj Close","Close","Open"]]>0).all(axis=1)].copy()
    k=d["Adj Close"]/d["Close"]
    return pd.DataFrame({"o":d["Open"]*k,"c":d["Adj Close"],"rawc":d["Close"]})
def per(y): return "2006-12" if y<=2012 else "2013-19" if y<=2019 else "2020-26"
def tyr(r):
    ya=r.groupby(r.index.year).mean(); return ya.mean()/(ya.std()/len(ya)**.5), (ya>0).sum(), len(ya)
def bp(x): return f"{1e4*x:+.1f}bp"
def summ(lab,r):
    r=r.dropna(); t,p,n=tyr(r); pp=r.groupby(r.index.year.map(per)).mean()
    print(f"{lab:46s} n {len(r):5d} mean {bp(r.mean()):>9s} med {bp(r.median()):>8s} win {100*(r>0).mean():3.0f}% t_yr {t:+5.2f} yrs+ {p}/{n} | "+" ".join(f"{k} {bp(v)}" for k,v in pp.items()))
D={k:load(v) for k,v in dict(USO="ETF_USO",BNO="ETF_BNO",DBO="ETF_DBO",GLD="ETF_GLD",WTI="WTI",BRENT="BRENT").items()}
spx=pd.read_csv("data_daily/SPX.csv",index_col=0); spx.index=pd.to_datetime(spx.index,utc=True).tz_localize(None).normalize(); spx=spx[spx.index<END]
D["SPX"]=pd.DataFrame({"o":spx.open,"c":spx.close,"rawc":spx.close})
R={}
for k,d in D.items():
    r=d.c.pct_change(); R[k]=r[r.index>=START]
for k in D: print(k, D[k].index[0].date(), D[k].index[-1].date(), len(D[k]))
mon=lambda r:r[r.index.dayofweek==0]
print("\n=== 1 Monday close-to-close, LONG gross")
for k in ["USO","BNO"]: summ(k+" Monday",mon(R[k]))
# strict Fri->Mon (prev trading day is the Friday 3 days before)
for k in ["USO","BNO"]:
    d=D[k]; prev=pd.Series(d.index,index=d.index).shift(1); r=R[k]; strict=r[(r.index.dayofweek==0)&((r.index-prev.reindex(r.index))==pd.Timedelta(days=3))]
    summ(k+" strict Fri->Mon",strict)
print("\n=== 1 SHORT net")
for k in ["USO","BNO"]:
    m=mon(R[k]).dropna()
    for lab,cost in [("4bp, zero financing",0.0004),("4bp + 3x2.5bp financing",0.0004+0.00075)]:
        s=-m-cost; t,p,n=tyr(s); ys=s.groupby(s.index.year).sum(); cum=s.cumsum(); dd=(cum-cum.cummax()).min()
        tt=ys.mean()/(ys.std()/len(ys)**.5)
        pp=s.groupby(s.index.year.map(per)).mean()
        print(f"{k} short {lab:26s} per trade {bp(s.mean())} per yr {100*ys.mean():+.1f}% t_yr(mean) {t:+.2f} t_yr(sum) {tt:+.2f} yrs+ {(ys>0).sum()}/{len(ys)} | "+" ".join(f"{a} {bp(b)}" for a,b in pp.items())+f" | worst Monday {100*s.min():+.1f}% ({s.idxmin().date()}) maxDD {100*dd:+.1f}% | sd/trade {100*s.std():.2f}%")
        if k=="USO" and cost>0.0005:
            print("   worst 5 short Mondays:", [(i.date().isoformat(),round(100*v,1)) for i,v in s.nsmallest(5).items()])
            e=cum-cum.cummax(); tr=e.idxmin(); pk=cum[:tr].idxmax(); print("   DD from",pk.date(),"to",tr.date())
print("\n=== 2 fund or commodity")
for k in ["USO","BNO","DBO","WTI","BRENT"]:
    r=R[k]; summ(k+" Monday",mon(r)); 
    oth=r[r.index.dayofweek!=0]; wd=r.groupby(r.index.dayofweek).mean()
    print("     weekday means Mon..Fri:"," ".join(bp(x) for x in wd.values),"| other-4 avg",bp(wd[1:].mean()),"| Mon minus others",bp(wd[0]-wd[1:].mean()))
    m=mon(r).dropna(); o=oth.dropna(); se=(m.var()/len(m)+o.var()/len(o))**.5; print(f"     Welch t Mon vs other days {(m.mean()-o.mean())/se:+.2f}")
# same dates as BNO start for USO/WTI
b0=R["BNO"].dropna().index[0]; print("from BNO start",b0.date())
for k in ["USO","WTI","BRENT","BNO"]: summ(k+" Monday since BNO start",mon(R[k][R[k].index>=b0]))
# roll days in futures: fut return minus fund return large
for f,e in [("WTI","USO"),("BRENT","BNO")]:
    ix=R[f].index.intersection(R[e].index); diff=(R[f].reindex(ix)-R[e].reindex(ix)).dropna()
    roll=diff[diff.abs()>0.015]; cnt=roll.groupby(roll.index.dayofweek).size(); allc=diff.groupby(diff.index.dayofweek).size()
    print(f"{f}: days where future-fund return gap >1.5%: {len(roll)}; by weekday Mon..Fri {cnt.reindex(range(5),fill_value=0).values} ({100*cnt.get(0,0)/len(roll):.0f}% Mondays v {100*allc[0]/len(diff):.0f}% of all days)")
    mm=mon(R[f]); summ(f+" Monday excl gap days",mm[~mm.index.isin(roll.index)])
    print(f"     mean fut-minus-fund diff on Mondays {bp(diff[diff.index.dayofweek==0].mean())}, other days {bp(diff[diff.index.dayofweek!=0].mean())}")
# WTI expiry window: calendar days 17-25 excluded
mm=mon(R["WTI"]); summ("WTI Monday excl calendar day 17-25",mm[~((mm.index.day>=17)&(mm.index.day<=25))])
# business day of month
for k in ["USO","BNO","WTI"]:
    idx=D[k].index; bd=pd.Series(1,index=idx).groupby(idx.to_period("M")).cumsum(); m=mon(R[k]); b=bd.reindex(m.index)
    summ(k+" Monday, business day >10",m[b>10]); summ(k+" Monday, business day <=10",m[b<=10]); summ(k+" Monday, business day 5-10",m[(b>=5)&(b<=10)])
print("--- weekend gap v Monday session")
for k in ["USO","BNO","DBO","WTI","BRENT"]:
    d=D[k]; gap=(d.o/d.c.shift(1)-1); ses=(d.c/d.o-1); gap=gap[gap.index>=START]; ses=ses[ses.index>=START]
    summ(k+" Fri close->Mon open",mon(gap)); summ(k+" Mon open->Mon close",mon(ses))
    print("     all-day avg: night",bp(gap.mean()),"day",bp(ses.mean()),"| Tue-Fri night",bp(gap[gap.index.dayofweek!=0].mean()),"Tue-Fri day",bp(ses[ses.index.dayofweek!=0].mean()))
print("\n=== 3 general Monday effect (USO Monday dates)")
u=mon(R["USO"]).dropna()
for k in ["SPX","GLD"]:
    summ(k+" Monday (own)",mon(R[k])); summ(k+" on USO Mondays",R[k].reindex(u.index))
s=R["SPX"].reindex(u.index)
summ("USO Monday, SPX down",u[s<0]); summ("USO Monday, SPX up",u[s>0])
print("  corr USO,SPX Mondays",round(u.corr(s),2),"| all days",round(R["USO"].corr(R["SPX"]),2))
for dw,nm in enumerate("Mon Tue Wed Thu Fri".split()):
    x=R["USO"][R["USO"].index.dayofweek==dw]; ss=R["SPX"].reindex(x.index); print(f"  {nm}: USO when SPX down {bp(x[ss<0].mean())} (n {int((ss<0).sum())}), up {bp(x[ss>0].mean())} (n {int((ss>0).sum())}); SPX mean {bp(ss.mean())}; share SPX down {100*(ss<0).mean():.0f}%")
# beta-adjusted Monday
import numpy.linalg as la
x=R["USO"].dropna(); ss=R["SPX"].reindex(x.index); ok=ss.notna(); beta=np.cov(x[ok],ss[ok])[0,1]/ss[ok].var(); res=x[ok]-beta*ss[ok]
summ(f"USO Monday minus {beta:.2f}xSPX",mon(res))
print("\n=== 4 robustness")
for k in ["USO","BNO"]:
    m=mon(R[k]).dropna(); print(k,"by year:"," ".join(f"{y}:{n}/{1e4*v:+.0f}" for y,(n,v) in m.groupby(m.index.year).agg(["size","mean"]).iterrows()))
    summ(k+" last 5y (2022-26)",m[m.index>="2021-12-22"]); summ(k+" last 2y",m[m.index>="2024-12-22"])
    w=m.nsmallest(10); print("   10 worst:",[(i.date().isoformat(),round(100*v,1)) for i,v in w.items()])
    summ(k+" excl 10 worst",m.drop(w.index)); b=m.nlargest(10); summ(k+" excl 10 worst and 10 best",m.drop(w.index).drop(b.index))
    lo,hi=m.quantile([.01,.99]); summ(k+" winsorised 1/99",m.clip(lo,hi))
    r=R[k].dropna(); lo,hi=r.quantile([.01,.99]); rw=r.clip(lo,hi); wd=rw.groupby(rw.index.dayofweek).mean(); print("   winsorised(all days) weekday means:"," ".join(bp(v) for v in wd.values))
    wdm=r.groupby(r.index.dayofweek).median(); print("   weekday medians:"," ".join(bp(v) for v in wdm.values))
    # worst weekday by period
    tab=r.groupby([r.index.year.map(per),r.index.dayofweek]).mean().unstack(); print("   weekday mean by period (bp):"); print((1e4*tab).round(1).to_string())
    # shuffle within week
    wk=r.index.to_period("W").astype(str).values; vals=r.values; dw=r.index.dayofweek.values; yrs=r.index.year.values
    order=np.argsort(wk,kind="stable"); 
    grp=pd.Series(np.arange(len(r))).groupby(wk).apply(lambda s:s.values).tolist()
    act=vals[dw==0].mean(); actt=tyr(mon(r))[0]; actmin=min(vals[dw==j].mean() for j in range(5))
    cnt=cmin=ct=0; N=1000
    for _ in range(N):
        v=vals.copy()
        for g in grp: v[g]=vals[np.random.permutation(g)]
        mm=v[dw==0].mean()
        if mm<=act: cnt+=1
        if min(v[dw==j].mean() for j in range(5))<=act: cmin+=1
        sm=pd.Series(v[dw==0]).groupby(yrs[dw==0]).mean(); 
        if sm.mean()/(sm.std()/len(sm)**.5)<=actt: ct+=1
    print(f"   shuffle within week x{N}: P(Monday mean <= actual {bp(act)}) = {cnt/N:.3f}; P(any weekday that bad) = {cmin/N:.3f}; P(t_yr <= {actt:.2f}) = {ct/N:.3f}")
print("\n=== 5 holidays / first trading day of week")
for k in ["USO","BNO","WTI"]:
    r=R[k].dropna(); wk=r.index.to_period("W"); first=~pd.Series(wk,index=r.index).duplicated()
    f=r[first.values]; summ(k+" first trading day of week",f); summ(k+"   of which not Monday",f[f.index.dayofweek!=0]); 
    tue=r[r.index.dayofweek==1]; summ(k+" ordinary Tuesdays (Mon traded)",tue[~tue.index.isin(f.index)])
print("\n=== 6 gold")
g=D["GLD"]; night=(g.o/g.c.shift(1)-1); day=(g.c/g.o-1); cc=g.c.pct_change()
for st in ["2004-11-01",START]:
    n=night[night.index>=st].dropna(); dy=day[day.index>=st]; print("from",st)
    summ("GLD close->open",n); summ("GLD open->close",dy); summ("GLD close->close",cc[cc.index>=st])
n=night[night.index>=START].dropna()
for c in [0.0001,0.0002]:
    s=n-c; ys=s.groupby(s.index.year).sum(); cum=s.cumsum(); summ(f"GLD overnight net {1e4*c:.0f}bp",s); print(f"     per year {100*ys.mean():+.1f}% yrs+ {(ys>0).sum()}/{len(ys)} maxDD {100*(cum-cum.cummax()).min():+.1f}% | buy&hold per yr {100*cc[cc.index>=START].groupby(cc[cc.index>=START].index.year).sum().mean():+.1f}%")
print("   overnight by year (bp):"," ".join(f"{y}:{1e4*v:+.1f}" for y,v in n.groupby(n.index.year).mean().items()))
print("   night by weekday:"," ".join(bp(v) for v in n.groupby(n.index.dayofweek).mean().values))
# raw (unadjusted) check and GOLD futures
raw=pd.read_csv("data_commod/ETF_GLD.csv",parse_dates=["Date"]).set_index("Date"); raw=raw[(raw.index<END)&(raw.index>=START)]
print("   GLD adj==close always?",bool(((raw["Adj Close"]/raw["Close"]-1).abs()<1e-6).all()), "| open==prev close share", round(float((raw.Open==raw.Close.shift(1)).mean()),3))
