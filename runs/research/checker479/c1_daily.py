# checker 479 - own rebuild of IBS (daily) on Asian indices. Independent code.
import numpy as np, pandas as pd, sys
ASIA=["N225","HSI","KOSPI"]; ALL11=["CAC","STOXX50","AEX","IBEX","SMI","DAX","FTSE","N225","HSI","KOSPI","TSX"]
PER=[("2001-09","2001-01-01","2010-01-01"),("2010-18","2010-01-01","2019-01-01"),("2019-26","2019-01-01","2027-01-01")]
def load(n):
    d=pd.read_csv(f"data_daily/{n}.csv",index_col=0); d.index=pd.to_datetime(d.index,utc=True).tz_localize(None).normalize()
    d=d[["open","high","low","close"]]; d=d[~d.index.duplicated()].dropna(); return d[d.close>0]
def feats(d):
    d=d.copy(); pc=d.close.shift(1)
    tr=pd.concat([d.high-d.low,(d.high-pc).abs(),(d.low-pc).abs()],axis=1).max(axis=1); tr[pc.isna()]=np.nan
    d["atr"]=tr.rolling(20).mean(); rng=d.high-d.low
    d["ibs"]=np.where(rng>0,(d.close-d.low)/rng.replace(0,np.nan),0.5)
    v=d.atr/d.close; d["v"]=v; d["hv"]=(v>v.rolling(252).median().shift(1)).where(v.rolling(252).median().shift(1).notna())
    d["hv_lag"]=d.hv.shift(1)   # state known the day before (strictly no same-day info)
    return d
def ibs_trades(d,thr=0.2,start=210,cost=0.04,night=0.025,maxd=5,stopk=5.0):
    o,h,l,c,a,ib=(d[k].values for k in ("open","high","low","close","atr","ibs")); idx=d.index; n=len(d); out=[]; i=start
    while i<n-14:
        if not (ib[i]<thr) or np.isnan(a[i]): i+=1; continue
        e=c[i]; st=e-stopk*a[i]; j=i+1; held=0; x=None; why=""
        while j<n:
            if o[j]<=st: x=o[j]; why="gap"; break
            if l[j]<=st: x=st; why="stop"; break
            held+=1
            if c[j]>h[j-1]: x=c[j]; why="exit"; break
            if held>=maxd: x=c[j]; why="time"; break
            j+=1
        if x is None: break
        nights=(idx[j]-idx[i]).days
        out.append((idx[i],idx[j],100*(x/e-1),100*(x/e-1)-cost-night*nights,nights,held,why,d.hv.iloc[i],d.hv_lag.iloc[i]))
        i=j+1
    return pd.DataFrame(out,columns=["t","tx","gross","net","nights","held","why","hv","hv_lag"])
def tstat(x): x=np.asarray(x,float); return x.mean()/x.std(ddof=1)*np.sqrt(len(x)) if len(x)>5 else np.nan
def tclust(T):   # cluster by calendar month of entry (trades in 3 markets overlap in time)
    g=T.groupby(T.t.dt.to_period("M")).net.agg(["sum","count"]); G=len(g); m=T.net.mean(); u=g["sum"]-m*g["count"]
    se=np.sqrt(G/(G-1)*(u**2).sum())/len(T); return m/se
def line(g):
    return " | ".join(f"{nm} n {len(x):4d} {x.net.mean():+.3f}" for nm,a,z in PER for x in [g[(g.t>=a)&(g.t<z)]])+f" | all n {len(g):4d} {g.net.mean():+.3f} t {tstat(g.net):+.1f} tc {tclust(g):+.1f}"
if __name__=="__main__":
    P=print
    P("=== (a) REBUILD, own code. net % a trade ===")
    R={}
    for m in ASIA:
        d=feats(load(m))
        for thr in (0.2,0.1):
            T=ibs_trades(d,thr); T["m"]=m; R[(m,thr)]=T[T.t>="2001-01-01"]
    for lab,thr,state in (("IBS base HIGH vol",0.2,1),("IBS base LOW vol",0.2,0),("IBS 10% HIGH vol",0.1,1),("IBS 10% LOW vol",0.1,0),("IBS base ALL",0.2,None)):
        P(lab)
        X=pd.concat([R[(m,thr)] for m in ASIA]); X=X if state is None else X[X.hv==state]
        for m in ASIA: P(f"  {m:6s} "+line(X[X.m==m]))
        P(f"  POOLED "+line(X))
    P("\n=== (b) look-ahead: same rule with the volatility state taken from the PREVIOUS day (hv_lag) ===")
    for thr in (0.2,0.1):
        X=pd.concat([R[(m,thr)] for m in ASIA]); P(f"  thr {thr} HIGH(lag) "+line(X[X.hv_lag==1])); P(f"  thr {thr} LOW(lag)  "+line(X[X.hv_lag==0]))
    P("\n=== eleven non-US indices, base IBS, 2010-26 (data from 2008-06 as the script) ===")
    L=[]
    for m in ALL11:
        d=feats(load(m).loc["2008-06-01":]); T=ibs_trades(d,0.2); T["m"]=m; L.append(T[T.t>="2010-01-01"])
    X=pd.concat(L); P(f"  all n {len(X)} net {X.net.mean():+.3f} t {tstat(X.net):+.1f} tc {tclust(X):+.1f}; HV n {int((X.hv==1).sum())} {X[X.hv==1].net.mean():+.3f}")
    P("  HV by market: "+", ".join(f"{m} {g.net.mean():+.2f}({len(g)})" for m,g in X[X.hv==1].groupby("m")))
    P("\n=== (c) DATA QUALITY of the Yahoo files ===")
    for m in ASIA:
        d=load(m)
        for nm,a,z in [("2000-04","2000","2004"),("2005-09","2005","2009"),("2010-18","2010","2018"),("2019-26","2019","2026")]:
            x=d.loc[a:z]; r=x.close.pct_change(); bd=pd.bdate_range(x.index[0],x.index[-1]); gaps=pd.Series(x.index[1:]-x.index[:-1]).dt.days
            P(f"  {m:6s}{nm}: bars {len(x)} ({len(x)/(len(bd))*100:.0f}% of weekdays), high==low {int((x.high==x.low).sum())}, O=H=L=C {int(((x.open==x.high)&(x.high==x.low)&(x.low==x.close)).sum())}, range<0.15% {int(((x.high-x.low)/x.close<0.0015).sum())}, close==prev {int((r==0).sum())}, close outside H/L {int(((x.close>x.high*1.00001)|(x.close<x.low*0.99999)).sum())}, open outside H/L {int(((x.open>x.high*1.00001)|(x.open<x.low*0.99999)).sum())}, open==prev close {100*(x.open==x.close.shift()).mean():.1f}%, open==high or low {100*((x.open==x.high)|(x.open==x.low)).mean():.0f}%, |ret|>8% {int((r.abs()>0.08).sum())}, gaps>5d {int((gaps>5).sum())}, weekend bars {int((x.index.dayofweek>4).sum())}")
    P("  IBS distribution check (share of days IBS<0.2 / <0.1 / exactly 0):")
    for m in ASIA:
        d=feats(load(m))
        for a,z in (("2001","2009"),("2010","2026")):
            x=d.loc[a:z]; P(f"    {m} {a}-{z}: <0.2 {100*(x.ibs<0.2).mean():.1f}%  <0.1 {100*(x.ibs<0.1).mean():.1f}%  ==0 {100*(x.ibs==0).mean():.2f}%  ==1 {100*(x.ibs==1).mean():.2f}%")
    P("  Re-run after DROPPING suspicious bars (range<0.15% of close, or close outside high/low, or |ret|>12%) before anything is computed:")
    for thr in (0.2,0.1):
        L=[]
        for m in ASIA:
            d=load(m); bad=((d.high-d.low)/d.close<0.0015)|(d.close>d.high*1.00001)|(d.close<d.low*0.99999)|(d.close.pct_change().abs()>0.12)
            T=ibs_trades(feats(d[~bad]),thr); T["m"]=m; L.append(T[T.t>="2001-01-01"])
        X=pd.concat(L); P(f"    thr {thr} HIGH "+line(X[X.hv==1]))
    P("  Entries where close == low exactly (IBS=0; cannot tell a real close-on-low from a bad bar), HIGH vol base:")
    X=pd.concat([R[(m,0.2)] for m in ASIA]); X=X[X.hv==1]
    for m in ASIA:
        d=feats(load(m)); g=X[X.m==m]; z0=d.ibs.reindex(g.t).values==0; P(f"    {m}: n {int(z0.sum())} of {len(g)}, net on those {g.net[z0].mean() if z0.sum() else float('nan'):+.3f}, on the rest {g.net[~z0].mean():+.3f}")
    P("\n=== (e) CONCENTRATION: base HIGH vol pooled, by year (n, sum %, mean) ===")
    for lab,thr in (("base",0.2),("10%",0.1)):
        X=pd.concat([R[(m,thr)] for m in ASIA]); X=X[X.hv==1]; y=X.groupby(X.t.dt.year).net.agg(["count","sum","mean"])
        P(f" {lab}: "+"; ".join(f"{k} n{int(r['count'])} {r['sum']:+.1f}" for k,r in y.iterrows()))
        P(f"   total sum {X.net.sum():+.1f}; years positive {int((y['sum']>0).sum())} of {len(y)}; best 3 years {list(y['sum'].nlargest(3).round(1).items())}")
        best=y["sum"].nlargest(3).index; Z=X[~X.t.dt.year.isin(best)]; P(f"   without best 3 years: n {len(Z)} net {Z.net.mean():+.3f} t {tstat(Z.net):+.1f}; without worst 3 too: {X[~X.t.dt.year.isin(list(best)+list(y['sum'].nsmallest(3).index))].net.mean():+.3f}")
        crash=X.t.dt.year.isin([2008,2011,2015,2016,2020])|((X.t>="2024-07-15")&(X.t<"2024-09-15")); P(f"   crash episodes (2008, 2011, 2015-16, 2020, Aug 2024): n {int(crash.sum())} net {X[crash].net.mean():+.3f} sum {X[crash].net.sum():+.1f} | everything else: n {int((~crash).sum())} net {X[~crash].net.mean():+.3f} sum {X[~crash].net.sum():+.1f} t {tstat(X[~crash].net):+.1f}")
        top=X.net.nlargest(max(1,len(X)//100)); P(f"   top 1% of trades ({len(top)}) sum {top.sum():+.1f}; without them net {X.drop(top.index).net.mean():+.3f}; median trade {X.net.median():+.3f}; win rate {100*(X.net>0).mean():.0f}%; worst trade {X.net.min():+.1f}")
        for m in ASIA:
            g=X[X.m==m]; yy=g.groupby(g.t.dt.year).net.sum(); b=yy.nlargest(3).index; P(f"   {m}: sum {g.net.sum():+.1f}, best 3 yrs {list(yy.nlargest(3).round(1).items())}, without them net {g[~g.t.dt.year.isin(b)].net.mean():+.3f}")
    P("\n=== BENCHMARK: is it just being long in high volatility? mean net of buying EVERY close in the same state and holding the same nights (matched by hold length) ===")
    for thr in (0.2,0.1):
      tot=[]
      for m in ASIA:
        d=feats(load(m)); g=R[(m,thr)]; g=g[g.hv==1]; c=d.close
        for nm,a,z in PER:
            gg=g[(g.t>=a)&(g.t<z)]; dd=d.loc[a:z]; el=dd.index[dd.hv==1]; b=[]
            for hld,k in gg.held.value_counts().items():
                hld=max(int(hld),1); fr=(c.shift(-hld)/c-1).reindex(el).dropna()*100; nn=(pd.Series(d.index,index=d.index).shift(-hld)-pd.Series(d.index,index=d.index)).dt.days.reindex(fr.index)
                b+= [ (fr-0.04-0.025*nn).mean() ]*k
            tot.append((m,nm,len(gg),gg.net.mean(),np.mean(b)))
      B=pd.DataFrame(tot,columns=["m","per","n","trade","bench"]); 
      for nm,_,_ in PER:
          x=B[B.per==nm]; P(f"  thr {thr} {nm}: trades {np.average(x.trade,weights=x.n):+.3f} v random-in-high-vol {np.average(x.bench,weights=x.n):+.3f}")
      P(f"  thr {thr} all: trades {np.average(B.trade,weights=B.n):+.3f} v benchmark {np.average(B.bench,weights=B.n):+.3f}")
    X=pd.concat([R[(m,0.2)] for m in ASIA]); X=X[X.hv==1]; X.to_csv("runs/research/checker479/ibs_hv_trades.csv",index=False)
    P("\n=== exits / holding: base HIGH: "+str(X.why.value_counts().to_dict())+f" mean nights {X.nights.mean():.1f}; gross {X.gross.mean():+.3f} net {X.net.mean():+.3f}")
    P("  2001-09 alone (the 'unseen' test): pooled t %.2f, month-clustered t %.2f; base LOW-vol 2001-09 %+.3f; HIGH minus LOW 2001-09 %+.3f"%(tstat(X[X.t<"2010"].net),tclust(X[X.t<"2010"]),pd.concat([R[(m,0.2)] for m in ASIA]).query("hv==0 and t<'2010'").net.mean(),X[X.t<"2010"].net.mean()-pd.concat([R[(m,0.2)] for m in ASIA]).query("hv==0 and t<'2010'").net.mean()))
    A=pd.concat([R[(m,0.2)] for m in ASIA]).dropna(subset=["hv"]); h,l=A[A.hv==1].net,A[A.hv==0].net; P(f"  HIGH minus LOW all years: {h.mean()-l.mean():+.3f}, Welch t {(h.mean()-l.mean())/np.sqrt(h.var()/len(h)+l.var()/len(l)):+.2f}")
    P("  cost sensitivity base HIGH pooled: gross %+.3f; at 0.04+0.025/night %+.3f; at 0.03+0.012/night %+.3f; at 0.06+0.025 %+.3f"%(X.gross.mean(),X.net.mean(),(X.gross-0.03-0.012*X.nights).mean(),(X.gross-0.06-0.025*X.nights).mean()))
