# checker 479 - own rebuild of RSI4 abroad + opens check + benchmark + fair selection test
import numpy as np, pandas as pd, sys, glob
sys.path.insert(0,"runs/research/checker479"); from c1_daily import load, tstat, tclust, PER
MK=["CAC","STOXX50","AEX","IBEX","SMI","DAX","N225","HSI","KOSPI","TSX"]
def feats(d):
    d=d.copy(); pc=d.close.shift(1); tr=pd.concat([d.high-d.low,(d.high-pc).abs(),(d.low-pc).abs()],axis=1).max(axis=1); tr[pc.isna()]=np.nan; d["atr"]=tr.rolling(20).mean(); d["ma"]=d.close.rolling(200).mean()
    ch=d.close.diff(); up=ch.clip(lower=0).ewm(alpha=0.25,adjust=False).mean(); dn=(-ch.clip(upper=0)).ewm(alpha=0.25,adjust=False).mean(); d["rsi"]=100-100/(1+up/dn.replace(0,np.nan)); return d
def rsi_trades(d,lim=25,cost=0.04,night=0.025):
    o,h,l,c,a,r,ma=(d[k].values for k in ("open","high","low","close","atr","rsi","ma")); idx=d.index; n=len(d); out=[]; i=210
    while i<n-14:
        if not (c[i]>ma[i] and r[i]<lim): i+=1; continue
        ent=i+1; e=o[ent]; st=e-3*a[i]; j=ent; held=0; x=None
        while j<n:
            if j>ent:
                if r[j-1]>55 or held>=10: x=o[j]; why="open"; break
                if o[j]<=st: x=o[j]; why="gap"; break
            if l[j]<=st: x=st; why="stop"; break
            held+=1; j+=1
        if x is None: break
        ng=(idx[j]-idx[ent]).days; out.append((idx[ent],idx[j],100*(x/e-1),100*(x/e-1)-cost-night*ng,ng,j-ent,why,ent,j)); i=max(j,i+1)
    return pd.DataFrame(out,columns=["t","tx","gross","net","nights","hold","why","ie","ix"])
def line(g): return " | ".join(f"{nm} n {len(x):3d} {x.net.mean():+.3f}" for nm,a,z in PER for x in [g[(g.t>=a)&(g.t<z)]])+f" | all n {len(g):4d} {g.net.mean():+.3f} t {tstat(g.net):+.1f}"
P=print; R={}; DD={}
P("=== REBUILD RSI4 (<25), net % a trade ===")
for m in MK:
    d=feats(load(m)); DD[m]=d; T=rsi_trades(d); T=T[T.t>="2001-01-01"].assign(m=m); R[m]=T; P(f"  {m:8s} "+line(T)+f"   first bar {d.index[0].date()}")
X=pd.concat(R.values()); P("  POOLED   "+line(X)+f" month-clustered t {tclust(X):+.1f}; exits {X.why.value_counts().to_dict()}; mean nights {X.nights.mean():.1f}; gross {X.gross.mean():+.3f}; median {X.net.median():+.3f}; win {100*(X.net>0).mean():.0f}%")
for nm,a,z in PER: g=X[(X.t>=a)&(X.t<z)]; P(f"    {nm}: n {len(g)} net {g.net.mean():+.3f} t {tstat(g.net):+.2f} tc {tclust(g):+.2f}")
y=X.groupby(X.t.dt.year).net.agg(["count","sum"]); P("  by year: "+"; ".join(f"{k} n{int(r['count'])} {r['sum']:+.0f}" for k,r in y.iterrows()))
b=y["sum"].nlargest(3).index; P(f"  years positive {int((y['sum']>0).sum())} of {len(y)}; best 3 {list(y['sum'].nlargest(3).round(0).items())}; without them net {X[~X.t.dt.year.isin(b)].net.mean():+.3f} t {tstat(X[~X.t.dt.year.isin(b)].net):+.1f}")
P("  RSI<35 version: "+line(pd.concat([rsi_trades(DD[m],35).query("t>='2001-01-01'") for m in MK])))
P("\n=== ARE THE OPENS REAL? Yahoo files ===")
for m in MK+["FTSE"]:
    d=load(m); s=[]
    for a,z in (("2001","2009"),("2010","2018"),("2019","2026")):
        x=d.loc[a:z]
        if len(x)<50: s.append(f"{a}-{z[2:]}: no data"); continue
        g=(x.open/x.close.shift()-1).abs(); s.append(f"{a}-{z[2:]}: open==prev close {100*(x.open==x.close.shift()).mean():4.1f}%, |gap|<0.02% {100*(g<0.0002).mean():4.1f}%, open==high/low {100*((x.open==x.high)|(x.open==x.low)).mean():4.1f}%, gap sd {100*g.std():.2f} v day sd {100*x.close.pct_change().std():.2f}")
    P(f"  {m:8s} "+" | ".join(s))
P("\n=== OPENS v Dukascopy CFD at the cash open (2020-26) and RSI4 dealt at CFD prices ===")
def mins(pat):
    d=pd.concat([pd.read_csv(f,usecols=["ts","open","close"]) for f in sorted(glob.glob(pat))]); d["ts"]=pd.to_datetime(d.ts,utc=True); return d.drop_duplicates("ts").sort_values("ts").set_index("ts")
CF={"DAX":("data_dukas/DEUIDXEUR_*1m.csv.gz","Europe/Berlin","09:00","17:30"),"CAC":("data_dukas/FRAIDXEUR_*1m.csv.gz","Europe/Paris","09:00","17:30"),"HSI":("data_dukas/HKGIDXHKD_*1m.csv.gz","Asia/Hong_Kong","09:30","16:00"),"N225":("data_dukas/JPNIDXJPY_*1m.csv.gz","Asia/Tokyo","09:00","15:00")}
tot=[]
for m,(pat,tz,op,cl) in CF.items():
    M=mins(pat); d=DD[m].loc["2020-01-01":]; days=d.index
    def at(hhmm,plus=0):
        t=pd.DatetimeIndex([pd.Timestamp(f"{x.date()} {hhmm}",tz=tz) for x in days]).tz_convert("UTC")+pd.Timedelta(minutes=plus); k=M.index.searchsorted(t); k=np.clip(k,0,len(M)-1); v=M.open.values[k].astype(float); v[(M.index[k]-t)>pd.Timedelta(minutes=3)]=np.nan; return pd.Series(v,index=days)
    c0=at(op,0); c2=at(op,2); c10=at(op,10); cc=at(cl,0 if m!="N225" else 0)
    yg=d.open/d.close.shift()-1; cg=c0/cc.shift()-1; cg2=c2/cc.shift()-1; ok=yg.notna()&cg.notna()&(cg.abs()<0.08); b=np.polyfit(cg[ok],yg[ok],1)[0]
    P(f"  {m}: days {int(ok.sum())}; Yahoo open gap v CFD gap at the open minute: corr {yg[ok].corr(cg[ok]):.2f}, slope {b:.2f} (1 = Yahoo open is a real, dealable level; below 1 = stale); Yahoo open v CFD at open: median |diff| {100*((d.open/c0-1)-(d.close/cc-1).shift()).abs().median():.3f}% after removing the cash/CFD basis")
    T=R[m][R[m].t>="2020-02-01"].copy(); T=T[T.tx<=days[-1]]; e2=c2.reindex(T.t).values; x2=c2.reindex(T.tx).values; cf=np.where(T.why.values=="open",100*(x2/e2-1),T.gross.values+100*( (d.open.reindex(T.t).values/d.close.shift().reindex(T.t).values) - (e2/cc.shift().reindex(T.t).values)))
    T["cfd_net"]=cf-0.04-0.025*T.nights.values; T["slip"]=100*((e2/cc.shift().reindex(T.t).values)-(d.open.reindex(T.t).values/d.close.shift().reindex(T.t).values)); T=T.dropna(subset=["cfd_net"]); tot.append(T.assign(m=m))
    P(f"     RSI4 2020-26: Yahoo opens n {len(T)} net {T.net.mean():+.3f} | same trades dealt on the CFD 2 min after the cash open net {T.cfd_net.mean():+.3f} (t {tstat(T.cfd_net):+.1f}); entry slippage CFD v Yahoo open {T.slip.mean():+.3f}%")
Z=pd.concat(tot); P(f"  four markets pooled 2020-26: Yahoo opens net {Z.net.mean():+.3f} v CFD-dealt net {Z.cfd_net.mean():+.3f} (n {len(Z)}, t {tstat(Z.cfd_net):+.1f})")
P("\n=== HOW MUCH IS JUST BEING LONG A RISING MARKET? benchmark = buy the open after EVERY day above the 200-day, hold the same number of days, same costs ===")
rows=[]
for m in MK:
    d=DD[m]; T=R[m]; pos=pd.Series(np.arange(len(d)),index=d.index); up=(d.close>d.ma)
    for nm,a,z in PER:
        g=T[(T.t>=a)&(T.t<z)]
        if not len(g): continue
        sig=np.where(up.values[:-1]&(d.index[1:]>=pd.Timestamp(a))&(d.index[1:]<pd.Timestamp(z)))[0]+1; bench=[]
        for hd,k in g.hold.value_counts().items():
            hd=max(int(hd),1); s2=sig[sig+hd<len(d)]; r=100*(d.open.values[s2+hd]/d.open.values[s2]-1)-0.04-0.025*np.asarray((d.index[s2+hd]-d.index[s2]).days); bench+=[r.mean()]*k
        rows.append((m,nm,len(g),g.net.mean(),np.mean(bench)))
B=pd.DataFrame(rows,columns=["m","per","n","trade","bench"])
for nm,_,_ in PER: x=B[B.per==nm]; P(f"  {nm}: RSI4 {np.average(x.trade,weights=x.n):+.3f} v random-above-200-day {np.average(x.bench,weights=x.n):+.3f} -> excess {np.average(x.trade-x.bench,weights=x.n):+.3f}")
P(f"  all: RSI4 {np.average(B.trade,weights=B.n):+.3f} v benchmark {np.average(B.bench,weights=B.n):+.3f} -> excess {np.average(B.trade-B.bench,weights=B.n):+.3f}")
P("  by market (trade / bench): "+", ".join(f"{m} {np.average(x.trade,weights=x.n):+.2f}/{np.average(x.bench,weights=x.n):+.2f}" for m,x in B.groupby("m")))
P("\n=== FAIR SELECTION TEST: pick markets on 2001-2013, test on 2014-2026 ===")
tr=X[X.t<"2014-01-01"]; te=X[X.t>="2014-01-01"]; s=tr.groupby("m").net.agg(["count","mean"]); P("  2001-13 by market: "+", ".join(f"{m} {r['mean']:+.2f}({int(r['count'])})" for m,r in s.iterrows()))
pos=list(s.index[s["mean"]>0]); top4=list(s["mean"].nlargest(4).index); s2=te.groupby("m").net.agg(["count","mean"]); P("  2014-26 by market: "+", ".join(f"{m} {r['mean']:+.2f}({int(r['count'])})" for m,r in s2.iterrows()))
for lab,sel in (("positive in 2001-13",pos),("top 4 in 2001-13",top4),("NOT selected (rest)",[m for m in MK if m not in top4]),("the claimed four CAC/IBEX/HSI/DAX",["CAC","IBEX","HSI","DAX"]),("all ten",MK)):
    g=te[te.m.isin(sel)]; P(f"  {lab:34s} {sel if len(sel)<10 else ''}: 2014-26 n {len(g)} net {g.net.mean():+.3f} t {tstat(g.net):+.1f} tc {tclust(g):+.1f}")
P(f"  rank correlation of market results, 2001-13 v 2014-26: {s['mean'].corr(s2['mean'],method='spearman'):+.2f}")
per=pd.DataFrame({nm:X[(X.t>=a)&(X.t<z)].groupby("m").net.mean() for nm,a,z in PER}); P(f"  markets positive in all three periods: {list(per.index[(per>0).all(axis=1)])}; if each market-period were a coin toss, expected number positive in all three = {10/8:.2f} of 10; rank corr 2001-09 v 2010-18 {per.iloc[:,0].corr(per.iloc[:,1],method='spearman'):+.2f}, 2010-18 v 2019-26 {per.iloc[:,1].corr(per.iloc[:,2],method='spearman'):+.2f}")
X.to_csv("runs/research/checker479/rsi4_trades.csv",index=False)
