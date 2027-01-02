import pandas as pd, numpy as np, os, sys
def ld_h(n):
    d=pd.read_csv(f"data_hist/{n}_yahoo.csv",index_col=0); d=d[pd.to_datetime(d.index,errors="coerce").notna()]; d.index=pd.to_datetime(d.index)
    return pd.to_numeric(d["Adj Close"] if "Adj Close" in d else d["Close"],errors="coerce").dropna()
def ld_d(n):
    d=pd.read_csv(f"data_daily/{n}.csv"); c=[x for x in d.columns if x.lower() in("date","datetime","time")] or [d.columns[0]]
    d.index=pd.to_datetime(d[c[0]],utc=True,errors="coerce").dt.tz_convert(None).dt.normalize(); k=[x for x in d.columns if x.lower()=="close"][0]
    return pd.to_numeric(d[k],errors="coerce").dropna()
def st(r,label=""):
    r=r.fillna(0); e=(1+r).cumprod(); y=len(r)/252
    if r.std()==0: return "n/a"
    return f"{(e.iloc[-1]**(1/y)-1)*100:+5.2f}%/yr Sh {r.mean()/r.std()*np.sqrt(252):.2f} DD {(e/e.cummax()-1).min()*100:5.1f}%"
def legs(P,bench=None,cost=0.0,lo1=-10,lo2=-5,name=""):
    P=P.dropna(how="all"); R=P.pct_change(); idx=P.index
    per=idx.to_period("M"); g=pd.Series(np.arange(len(idx)),index=idx).groupby(per)
    dplus=g.cumcount()+1; n_in=g.transform("count"); dminus=dplus-n_in-1      # D+1.. ; D-1 = last day => dminus=-1
    mom=P/P.shift(252)-1
    last=(dminus==-1)
    rank_at=mom[last.values]                                               # rows at month-ends
    W=pd.DataFrame(0.0,index=idx,columns=P.columns)
    prev=None; cur=None
    out={k:pd.Series(0.0,index=idx) for k in ("L1","L2","L3")}; outS={k:pd.Series(0.0,index=idx) for k in ("L1","L2","L3")}
    me=list(rank_at.index)
    rk={}
    for t in me:
        m=rank_at.loc[t].dropna()
        if len(m)<6: continue
        s=m.sort_values(); rk[t]=(list(s.index[-3:]),list(s.index[:3]))
    meS=pd.Series(me)
    pos=pd.Series(idx.get_indexer(me),index=me)
    for t in me:
        if t not in rk: continue
        win,los=rk[t]; i=pos[t]
        # month following t: days i+1.. until next month end
        nxt=[x for x in me if x>t]; j=pos[nxt[0]] if nxt else len(idx)-1
        days=idx[i+1:j+1]; n=len(days)
        def sp(d): return R.loc[d,win].mean()-R.loc[d,los].mean()
        def sb(d): return R.loc[d,win].mean()-(bench.pct_change().get(d,np.nan) if bench is not None else 0)
        c2=2*cost  # two sides (long basket + short basket), entered and exited => 2 changes x 2 legs x cost, spread over the leg once
        if n>=1: out["L1"][days[0]]=sp(days[0])-2*c2; outS["L1"][days[0]]=sb(days[0])-2*c2
        for k in (1,2):
            if n>k: out["L2"][days[k]]=-sp(days[k])-(2*c2 if k==1 else 0); outS["L2"][days[k]]=-sb(days[k])-(2*c2 if k==1 else 0)
        # leg 3: hold from close of D(lo1) to close of D(lo2): days with dminus in (lo1, lo2]
        first=True
        for q in range(n):
            dm=q-n                                  # last day => -1
            if lo1<dm<=lo2:
                out["L3"][days[q]]=sp(days[q])-(2*c2 if first else 0); outS["L3"][days[q]]=sb(days[q])-(2*c2 if first else 0); first=False
    C=out["L1"]+out["L2"]+out["L3"]; CS=outS["L1"]+outS["L2"]+outS["L3"]
    return out,C,outS,CS
def report(title,P,bench,cost,a=None,b=None,splits=()):
    out,C,outS,CS=legs(P,bench,cost)
    sl=slice(a,b); print("\n"+title)
    for k in ("L1","L2","L3"): print(f"  {k}: long-short {st(out[k][sl])}" + (f" | v benchmark {st(outS[k][sl])}" if bench is not None else ""))
    print(f"  COMPOSITE long-short {st(C[sl])}" + (f" | v benchmark {st(CS[sl])}" if bench is not None else ""))
    for x,y in splits: print(f"    {x[:4]}-{y[:4]}: composite {st(C[x:y])} | L1 {out['L1'][x:y].sum()/((pd.Timestamp(y)-pd.Timestamp(x)).days/365.25)*100:+.2f} L2 {out['L2'][x:y].sum()/((pd.Timestamp(y)-pd.Timestamp(x)).days/365.25)*100:+.2f} L3 {out['L3'][x:y].sum()/((pd.Timestamp(y)-pd.Timestamp(x)).days/365.25)*100:+.2f} %/yr")
    return C
if __name__=="__main__":
    S=["XLB","XLE","XLF","XLI","XLK","XLP","XLU","XLV","XLY"]
    if all(os.path.exists(f"data_hist/{s}_yahoo.csv") for s in S):
        P=pd.DataFrame({s:ld_h(s) for s in S}); spy=ld_h("SPY")
        report("T1 sectors, source settings, no cost, Dec 1998-Jun 2026",P,spy,0.0,"1998-12-22","2026-06-30")
        C=report("T2 sectors, 5bp a side, to Dec 2026",P,spy,0.0005,"1998-12-22","2026-12-31",splits=(("1999-01-01","2012-12-31"),("2013-01-01","2026-12-31"),("2019-01-01","2026-12-31"),("2026-09-01","2026-12-31")))
        C.to_csv("runs/research/intramonth/sector_composite_5bp.csv")
    else: print("sector data not in yet")
    for nm,I,c in (("majors",["SPX","NDX","DJI","RUT","DAX","FTSE","N225"],0.00015),("wide",["SPX","NDX","DJI","RUT","DAX","FTSE","N225","CAC","STOXX50","AEX","SMI","IBEX","ASX","HSI"],0.0003)):
        P=pd.DataFrame({s:ld_d(s) for s in I}).ffill(limit=3)
        report(f"Attempt A indexes ({nm}), no cost",P,None,0.0,"2000-01-01","2026-12-31")
        report(f"Attempt A indexes ({nm}), {c*1e4:.1f}bp a side",P,None,c,"2000-01-01","2026-12-31",splits=(("2000-01-01","2012-12-31"),("2013-01-01","2026-12-31")))
