import sys; sys.path.insert(0,"/home/claude/qlab/runs/research/checker514"); from lib import *
P=load_all(list(ALL)); o=[]
def pr(*a):
    s=" ".join(str(x) for x in a); print(s,flush=True); o.append(s)
TS=pd.read_pickle(f"{HERE}/cache/T_slow15.pkl"); TF=pd.read_pickle(f"{HERE}/cache/T_fast.pkl")
for T in (TS,TF): T["ym"]=T.t.dt.tz_localize(None).dt.to_period("M"); T["yr"]=T.t.dt.year
def dd_of(x): c=x.cumsum(); return (c-np.maximum(c.cummax(),0)).min()
# ---------------- D
pr("D. SLOW v FAST, same footing (same files, both simulated on 15m bars, same costs, same exit)")
for st in ("build","unseen"):
    a=TS[TS.set==st].sort_values("t"); b=TF[TF.set==st].sort_values("t")
    for lab,x in (("slow",a),("fast",b)):
        l=x[x.t>="2024"]; pr(f"  {st} {lab}: n {len(x)} | total {x.R.sum():+.1f}R | mean {x.R.mean():+.3f}R | sum % of position {x.pct.sum():+.0f}% (mean {x.pct.mean():+.2f}%) | worst fall {dd_of(x.R):+.1f}R / {dd_of(x.pct):+.0f}% | 2024-26 total {l.R.sum():+.1f}R mean {l.R.mean():+.3f}R sum% {l.pct.sum():+.0f}% | avg stop distance {x.sf.mean()*100:.2f}% of price")
    pr("    by year (R, slow | fast): "+", ".join(f"{y} {a[a.yr==y].R.sum():+.0f} | {b[b.yr==y].R.sum():+.0f}" for y in range(2020,2027)))
    pr("    by year (sum % of position, slow | fast): "+", ".join(f"{y} {a[a.yr==y].pct.sum():+.0f} | {b[b.yr==y].pct.sum():+.0f}" for y in range(2020,2027)))
    months=pd.period_range("2020-01","2026-12",freq="M"); rng=np.random.default_rng(9)
    for col in ("R","pct"):
        ma=a.groupby("ym")[col].sum().reindex(months,fill_value=0).values; mb=b.groupby("ym")[col].sum().reindex(months,fill_value=0).values; d=mb-ma
        bs=np.array([d[rng.integers(0,len(d),len(d))].sum() for _ in range(5000)])
        late=np.array([m.year>=2024 for m in months]); dl=d[late]; bl=np.array([dl[rng.integers(0,len(dl),len(dl))].sum() for _ in range(5000)])
        pr(f"    month bootstrap, fast minus slow, total {col}: {d.sum():+.1f} (90% interval {np.percentile(bs,5):+.1f} to {np.percentile(bs,95):+.1f}; P(fast>slow) {(bs>0).mean():.0%}); 2024-26: {dl.sum():+.1f} ({np.percentile(bl,5):+.1f} to {np.percentile(bl,95):+.1f}; P {(bl>0).mean():.0%}); monthly correlation slow/fast {np.corrcoef(ma,mb)[0,1]:.2f}")
    # per-trade mean R difference by month-block bootstrap
    bsd=[]
    ia={m:g.R.values for m,g in a.groupby("ym")}; ib={m:g.R.values for m,g in b.groupby("ym")}
    for _ in range(3000):
        ms=months[rng.integers(0,len(months),len(months))]; xa=np.concatenate([ia.get(m,np.empty(0)) for m in ms]); xb=np.concatenate([ib.get(m,np.empty(0)) for m in ms])
        if len(xa) and len(xb): bsd.append(xb.mean()-xa.mean())
    bsd=np.array(bsd); pr(f"    mean R per trade, fast minus slow: {b.R.mean()-a.R.mean():+.3f} (90% interval {np.percentile(bsd,5):+.2f} to {np.percentile(bsd,95):+.2f})")
    # is each trade's own mean R different from zero? month-block bootstrap
    for lab,ix in (("slow",ia),("fast",ib)):
        bm=[]; bl_=[]
        for _ in range(3000):
            ms=months[rng.integers(0,len(months),len(months))]; x=np.concatenate([ix.get(m,np.empty(0)) for m in ms]); bm.append(x.sum())
        bm=np.array(bm); pr(f"    {lab} total R month-bootstrap 90% interval {np.percentile(bm,5):+.0f} to {np.percentile(bm,95):+.0f}; P(total<=0) {(bm<=0).mean():.1%}")
# how many fast trades are the same break as a slow trade?
x=TF[TF.set=="build"]; y=TS[TS.set=="build"]; key=set(zip(y.mkt,y.RH.round(8),y.RL.round(8))); sh=np.mean([(m,round(h,8),l_) in key for m,h,l_ in zip(x.mkt,x.RH,x.RL.round(8))])
pr(f"  fast build trades taken on a range that the slow trade also traded: {sh:.0%}; fast trades on ranges that never confirmed up (slow never bought): {1-sh:.0%}, their mean R {x[[ (m,round(h,8),round(l_,8)) not in key for m,h,l_ in zip(x.mkt,x.RH,x.RL)]].R.mean():+.2f}, the others {x[[ (m,round(h,8),round(l_,8)) in key for m,h,l_ in zip(x.mkt,x.RH,x.RL)]].R.mean():+.2f}")
# ---------------- F
pr("\nF. CONCENTRATION, LOSING RUNS, MONTHS (build markets; then all 24)")
def conc(x,lab):
    x=x.sort_values("t"); r=np.sort(x.R.values)[::-1]; run=mx=0
    for v in x.R.values:
        run=run+1 if v<=0 else 0; mx=max(mx,run)
    m=x.groupby("ym").R.sum().reindex(pd.period_range("2020-01","2026-11",freq="M"),fill_value=0)
    pr(f"  {lab}: total {r.sum():+.1f}R; without best 5 {r[5:].sum():+.1f}, best 10 {r[10:].sum():+.1f}, best 20 {r[20:].sum():+.1f}, best 5% of trades {r[int(len(r)*.05):].sum():+.1f}; biggest trade {r[0]:+.1f}R; median trade {np.median(r):+.2f}R; longest losing run {mx}; months positive {(m>0).mean():.0%} (months with no trade {(m==0).mean():.0%}); worst month {m.min():+.1f}R; share of markets positive {(x.groupby('mkt').R.sum()>0).mean():.0%}")
for lab,T in (("slow",TS),("fast",TF)):
    conc(T[T.set=="build"],f"{lab} build"); conc(T[(T.set=="build")&(T.t>="2024")],f"{lab} build 2024-26"); conc(T,f"{lab} all 24"); conc(T[T.grp=="crypto"],f"{lab} ten coins")
    pr("    by market total R (n): "+", ".join(f"{m[:7]} {g.R.sum():+.0f} ({len(g)})" for m,g in T.groupby("mkt")))
# ---------------- E: breakout paper book, own implementation of src/breakout_paper.py rule on the ten coins
COINS=[c for c in ALL if ALL[c]=="crypto"]; CST=0.0014
def book(p):
    d=p["d"]; O,H,L,C=p["O"],p["H"],p["L"],p["C"]; U=d.index; day=U.normalize(); N=len(C)
    pc=np.r_[C[0],C[:-1]]; atr=pd.Series(np.maximum(H-L,np.maximum(abs(H-pc),abs(L-pc)))).rolling(14).mean().values
    dl=d.resample("1D").agg({"high":"max","low":"min","close":"last"}).dropna(); q=dl.close.shift(); tr=np.maximum(dl.high-dl.low,np.maximum((dl.high-q).abs(),(dl.low-q).abs()))
    datr=(tr.rolling(14).mean()/dl.close).shift(1).reindex(day).values; up=(dl.close>dl.close.rolling(50).mean()).shift(1).reindex(day).fillna(False).values.astype(bool); pdh=dl.high.shift(1).reindex(day).values
    g=d.resample("4h").agg({"high":"max","low":"min"}).dropna()
    h1=g.high.where(g.high==g.high.rolling(5,center=True).max()).shift(3).ffill(); l1=g.low.where(g.low==g.low.rolling(5,center=True).min()).shift(3).ffill()
    def prev(s): x=s.dropna(); ch=x[x!=x.shift()]; return ch.shift(1).reindex(s.index,method="ffill")
    bull=((h1>prev(h1))&(l1>prev(l1))).reindex(U,method="ffill").fillna(False).values.astype(bool); t4l=l1.reindex(U,method="ffill").values
    starts=np.r_[0,np.nonzero(np.diff(day.asi8))[0]+1,N]; rows=[]; busy=-1
    for a,b in zip(starts[:-1],starts[1:]):
        if not np.isfinite(pdh[a]): continue
        w=np.nonzero(C[a:b]>pdh[a])[0]
        if not len(w): continue
        k=a+w[0]
        if not np.isfinite(atr[k]) or k<=busy or k+1>=N or not (up[k] and bull[k]) or not np.isfinite(datr[k]): continue
        c=C[k]; stop=c-max(c-(pdh[a]-atr[k]),0.35*datr[k]*c); e=O[k+1]; risk=e-stop
        if not (0.003<=(c-stop)/c<=0.06) or risk<=0: continue
        up1=False; x=None; end=min(k+1+2880,N)
        for kx in range(k+1,end):
            if kx>k+1 and O[kx]<=stop: x=O[kx]; break
            if L[kx]<=stop: x=stop; break
            if H[kx]>=e+risk: up1=True
            if up1 and np.isfinite(t4l[kx]) and stop<t4l[kx]*0.999<C[kx]: stop=t4l[kx]*0.999
        if x is None: x=C[kx]
        busy=kx; rows.append(dict(mkt=p["n"],t=U[k]+pd.Timedelta(minutes=15),tx=U[kx]+pd.Timedelta(minutes=15),R=(x-e)/risk-CST*(e+x)/risk,pct=(x/e-1-2*CST)*100,sf=risk/e))
    return rows
B=pd.DataFrame([r for c in COINS for r in book(P[c])]); B["ym"]=B.t.dt.tz_localize(None).dt.to_period("M"); B.to_pickle(f"{HERE}/cache/T_book.pkl")
yrs=(B.t.max()-B.t.min()).days/365.25
pr(f"\nE. OVERLAP WITH THE BREAKOUT PAPER BOOK (own implementation of the book's rule, ten coins)\n  book record: {len(B)} trades ({len(B)/yrs:.0f} a year), won {(B.R>0).mean():.0%}, {B.R.mean():+.2f}R, total {B.R.sum():+.0f}R; 2024-26 {B[B.t>='2024'].R.mean():+.2f}R ({(B.t>='2024').sum()})   [its own header says about 207 a year, 23% won, +0.35R, +0.21R in 2024-26]")
months=pd.period_range("2020-03","2026-11",freq="M"); mb=B.groupby("ym").R.sum().reindex(months,fill_value=0)
for lab,T in (("slow",TS),("fast",TF)):
    X=T[T.grp=="crypto"].copy(); near=[]; inpos=[]
    for r in X.itertuples():
        b=B[B.mkt==r.mkt]; dt=(b.t-r.t).abs(); near.append(bool((dt<=pd.Timedelta(hours=24)).any())); inpos.append(bool(((b.t<=r.t)&(b.tx>r.t)).any()))
    X["near"]=near; X["inpos"]=inpos; mx=X.groupby("ym").R.sum().reindex(months,fill_value=0)
    pr(f"  {lab} on ten coins: {len(X)} trades, {X.R.mean():+.2f}R, total {X.R.sum():+.0f}R (2024-26 {X[X.t>='2024'].R.mean():+.2f}R, n {(X.t>='2024').sum()})")
    pr(f"     entries within 24h of a book entry on the same coin: {X.near.mean():.0%}; entered while the book already holds that coin: {X.inpos.mean():.0%}; either: {(X.near|X.inpos).mean():.0%}")
    a=X[X.near|X.inpos]; n_=X[~(X.near|X.inpos)]; pr(f"     overlapping trades {len(a)}: {a.R.mean():+.2f}R (total {a.R.sum():+.0f}); NOT overlapping {len(n_)}: {n_.R.mean():+.2f}R (total {n_.R.sum():+.0f}; 2024-26 {n_[n_.t>='2024'].R.mean():+.2f}R, n {(n_.t>='2024').sum()})")
    c=np.corrcoef(mb.values,mx.values)[0,1]; be=np.polyfit(mb.values,mx.values,1); res=mx.values-np.polyval(be,mb.values); se=res.std(ddof=2)/np.sqrt(len(res))
    mn=n_.groupby("ym").R.sum().reindex(months,fill_value=0)
    def sh(v): return v.mean()/v.std()*np.sqrt(12)
    comb=mb.values+mx.values; comb2=mb.values+mn.values
    pr(f"     monthly R correlation with the book {c:+.2f}; regression: range-break month = {be[1]:+.2f}R + {be[0]:.2f} x book month (alpha t-stat {be[1]/se:.1f})")
    pr(f"     monthly R, annualised mean/sd: book {sh(mb.values):.2f}; range-break {sh(mx.values):.2f}; book + range-break {sh(comb):.2f}; book + non-overlapping range-break only {sh(comb2):.2f}; worst fall in R (monthly): book {dd_of(mb):+.0f}, book + range-break {dd_of(pd.Series(comb)):+.0f}")
    l=np.array([m.year>=2024 for m in months]); pr(f"     2024-26: book {mb.values[l].sum():+.0f}R (ann. mean/sd {sh(mb.values[l]):.2f}); range-break {mx.values[l].sum():+.0f}R ({sh(mx.values[l]):.2f}); together {sh(comb[l]):.2f}; correlation {np.corrcoef(mb.values[l],mx.values[l])[0,1]:+.2f}")
# ---------------- G: Revolut X spot, ten coins, 1% risk, one position per coin, no leverage
pr("\nG. HONEST SIZE ON REVOLUT X SPOT: ten coins, 1% of equity risked a trade, one position per coin, no borrowing (position capped by free cash), 0.14% each side, marked to market daily")
days=pd.date_range("2020-01-01","2026-11-30",freq="D",tz="UTC"); CL=pd.DataFrame({c:P[c]["dd"].close.reindex(days).ffill() for c in COINS})
def equity(T,risk=0.01):
    T=T[T.grp=="crypto"].sort_values("t").reset_index(drop=True); ev=sorted([(r.t,1,i) for i,r in enumerate(T.itertuples())]+[(r.tx,0,i) for i,r in enumerate(T.itertuples())]); cash=1.0; pos={}; book_=0.0; eq=[]; ei=0; capped=0; expo=[]
    xp=(T.e*(1+T.pct/100+2*CST)).values   # exit price before costs
    for dday in days:
        lim=dday+pd.Timedelta(days=1)
        while ei<len(ev) and ev[ei][0]<=lim:
            tt,typ,i=ev[ei]; ei+=1
            if typ==0:
                if i in pos: u,nt=pos.pop(i); cash+=u*xp[i]*(1-CST); book_-=nt
            else:
                eqs=cash+book_; want=risk*eqs/T.sf[i]; nt=min(want,cash/(1+CST))
                if nt<want*0.999: capped+=1
                if nt<=1e-9: continue
                cash-=nt*(1+CST); pos[i]=(nt/T.e[i],nt); book_+=nt
        mtm=cash+sum(u*CL.at[dday,T.mkt[i]] for i,(u,nt) in pos.items()); eq.append(mtm); expo.append(1-cash/mtm)
    return pd.Series(eq,index=days),capped/len(T),np.mean(expo),len(T)
def stats(E,a,b):
    x=E[(E.index>=a)&(E.index<=b)]; yrs=(x.index[-1]-x.index[0]).days/365.25; return f"{((x.iloc[-1]/x.iloc[0])**(1/yrs)-1)*100:+.1f}% a year, worst drawdown {((x/x.cummax()-1).min())*100:.1f}%"
for lab,T in (("slow",TS),("fast",TF),("book (for scale)",B.assign(grp="crypto",e=1.0))):
    if lab.startswith("book"): T=T.copy(); T["e"]=[P[m]["O"][min(P[m]["t"].searchsorted(t_),len(P[m]["O"])-1)] for m,t_ in zip(T.mkt,T.t)]
    E,cp,ex,n=equity(T); pr(f"  {lab}: {n} trades; 2021-26 {stats(E,'2021-01-01','2026-11-30')}; 2024-26 {stats(E,'2024-01-01','2026-11-30')}; 2020 alone {stats(E,'2020-01-01','2020-12-31')}; average share of the account invested {ex:.0%}; entries cut down for lack of cash {cp:.0%}; average stop distance {T[T.grp=='crypto'].sf.mean()*100:.1f}% so a 1% risk is a position of about {1/T[T.grp=='crypto'].sf.median():.0f}% of the account")
    E.to_pickle(f"{HERE}/cache/eq_{lab[:4]}.pkl")
    if lab=="slow": ES=E
    if lab=="fast": EF=E
# buy and hold of an equal-weight basket for scale
bh=(CL/CL.bfill().iloc[0]).mean(axis=1); pr(f"  for scale, equal-weight buy-and-hold of the ten coins: 2021-26 {stats(bh,'2021-01-01','2026-11-30')}; 2024-26 {stats(bh,'2024-01-01','2026-11-30')}")
for lab,E in (("slow",ES),("fast",EF)): pr(f"  {lab} by year: "+", ".join(f"{y} {(E[E.index.year==y].iloc[-1]/E[E.index.year==y].iloc[0]-1)*100:+.0f}%" for y in range(2020,2027)))
open(f"{HERE}/out_d_to_g.txt","w").write("\n".join(o))
