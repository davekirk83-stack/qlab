# checker 479 - IBS rebuilt on Dukascopy 1-minute index CFDs, decision N minutes before the cash close. Own code.
import numpy as np, pandas as pd, glob, sys
sys.path.insert(0,"runs/research/checker479"); from c1_daily import load, feats, ibs_trades, tstat
def mins(pat):
    d=pd.concat([pd.read_csv(f,usecols=["ts","open","high","low","close"]) for f in sorted(glob.glob(pat))]); d["ts"]=pd.to_datetime(d.ts,utc=True).dt.tz_localize(None)
    return d.drop_duplicates("ts").sort_values("ts").reset_index(drop=True)
CFG={"N225":dict(pat="data_dukas/JPNIDXJPY_*1m.csv.gz",start=lambda day:(0,0),close=lambda day:(6,30) if day>=pd.Timestamp("2024-11-05") else (6,0)),
     "HSI":dict(pat="data_dukas/HKGIDXHKD_*1m.csv.gz",start=lambda day:(1,30),close=lambda day:(8,0))}
def build(m,off):
    cf=CFG[m]; M=mins(cf["pat"]); ts=M.ts.values.astype("datetime64[m]").astype("int64"); O,H,L,C=(M[k].values for k in ("open","high","low","close"))
    Y=feats(load(m)); rows=[]
    for day in Y.index[Y.index>="2020-01-01"]:
        base=int(day.value//60_000_000_000); s=base+cf["start"](day)[0]*60+cf["start"](day)[1]; c=base+cf["close"](day)[0]*60+cf["close"](day)[1]; dec=c-off
        a,b,z=np.searchsorted(ts,s),np.searchsorted(ts,dec),np.searchsorted(ts,c)
        if b-a<120 or b>=len(ts) or ts[b-1]<dec-3 : continue      # need a real session and a print within 3 min of the decision
        p=C[b-1]; hi_d=max(H[a:b].max(),p); lo_d=min(L[a:b].min(),p)
        zz=max(z,b); pc=C[zz-1] if ts[zz-1]>=c-5 else np.nan
        rows.append((day,b-1,p,hi_d,lo_d,max(H[a:zz].max(),p),min(L[a:zz].min(),p),pc,M.open.values[a]))
    D=pd.DataFrame(rows,columns=["day","k","p","hi_d","lo_d","hi_s","lo_s","pc","o_s"]).set_index("day")
    D["ibs"]=np.where(D.hi_d>D.lo_d,(D.p-D.lo_d)/(D.hi_d-D.lo_d),0.5)
    cl=D.pc.fillna(D.p); pcl=cl.shift(1); tr=pd.concat([D.hi_s-D.lo_s,(D.hi_s-pcl).abs(),(D.lo_s-pcl).abs()],axis=1).max(axis=1); D["atr_prev"]=tr.rolling(20).mean().shift(1)
    D["hv"]=Y.hv_lag.reindex(D.index); D["hv_same"]=Y.hv.reindex(D.index); D["yclose"]=Y.close.reindex(D.index); D["yibs"]=Y.ibs.reindex(D.index); D["yhigh"]=Y.high.reindex(D.index); D["ylow"]=Y.low.reindex(D.index)
    return D,(ts,O,H,L,C)
def trades(D,mk,thr=0.2,sig="ibs",cost=0.04,night=0.025):
    ts,O,H,L,C=mk; idx=D.index; p=D.p.values; k=D.k.values; his=D.hi_s.values; s=D[sig].values; atr=D.atr_prev.values; out=[]; i=21; n=len(D)
    while i<n-7:
        if not s[i]<thr or np.isnan(atr[i]): i+=1; continue
        e=p[i]; st=e-5*atr[i]; j=i+1; held=0; x=None
        while j<n:
            a,b=k[j-1]+1,k[j]+1; lo=L[a:b]
            if lo.min()<=st:
                q=a+int(np.argmax(lo<=st)); x=O[q] if O[q]<=st else st; why="stop"; break
            held+=1
            if p[j]>his[j-1] or held>=5: x=p[j]; why="exit"; break
            j+=1
        if x is None: break
        ng=(idx[j]-idx[i]).days; out.append((idx[i],100*(x/e-1),100*(x/e-1)-cost-night*ng,ng,why,D.hv.iloc[i],D.hv_same.iloc[i])); i=j+1
    return pd.DataFrame(out,columns=["t","gross","net","nights","why","hv","hv_same"])
def show(lab,T):
    f=lambda g: f"n {len(g):3d} net {g.net.mean():+.3f} (gross {g.gross.mean():+.3f}, t {tstat(g.net):+.1f})" if len(g)>5 else f"n {len(g)}"
    print(f"  {lab:46s} ALL {f(T)} | HIGH vol {f(T[T.hv==1])} | LOW vol {f(T[T.hv==0])}")
for m in ("N225","HSI"):
    print(f"\n===== {m}: Dukascopy 1-minute CFD, 2020-01 to 2026-11 =====")
    Y=feats(load(m)); T=ibs_trades(Y,0.2); T=T[(T.t>="2020-02-01")&(T.t<"2026-11-20")]; T["hv"]=T.hv_lag; show("Yahoo cash bars, buy the cash close (claim), 20%",T)
    T1=ibs_trades(Y,0.1); T1=T1[(T1.t>="2020-02-01")&(T1.t<"2026-11-20")]; T1["hv"]=T1.hv_lag; show("Yahoo cash bars, buy the cash close (claim), 10%",T1)
    for off in (0,10,15,20,30):
        D,mk=build(m,off)
        if off==0:
            print(f"  [data] CFD days {len(D)}; CFD price at cash close v Yahoo close: median |diff| {100*(D.pc/D.yclose-1).abs().median():.3f}%, 95th pct {100*(D.pc/D.yclose-1).abs().quantile(.95):.3f}%; CFD session range / Yahoo range median {((D.hi_s-D.lo_s)/(D.yhigh-D.ylow)).median():.2f}; corr of IBS (CFD at close v Yahoo) {D.ibs.corr(D.yibs):.2f}")
            print(f"  [data] Yahoo IBS<0.2 days {int((D.yibs<0.2).sum())}; CFD-at-close IBS<0.2 days {int((D.ibs<0.2).sum())}; both {int(((D.yibs<0.2)&(D.ibs<0.2)).sum())}")
            show("Yahoo signal (cash IBS), dealt at CFD close price",trades(D,mk,0.2,"yibs"))
        else:
            D0,_=build(m,0); j=D.join(D0[["p"]].rename(columns={"p":"pclose"}),how="inner"); s=j[j.ibs<0.2]
            print(f"  [last {off} min] on CFD signal days (IBS<0.2 at -{off}m): move from decision to cash close mean {100*(s.pclose/s.p-1).mean():+.3f}%; on Yahoo-signal days {100*(j[j.yibs<0.2].pclose/j[j.yibs<0.2].p-1).mean():+.3f}%; share of Yahoo-signal days already a signal at -{off}m {100*(j[j.yibs<0.2].ibs<0.2).mean():.0f}%; share of -{off}m signals that are Yahoo signals {100*(s.yibs<0.2).mean():.0f}%")
        for thr in (0.2,0.1):
            X=trades(D,mk,thr); show(f"CFD, decision {off:2d} min before cash close, {int(thr*100)}%",X)
            if off==15 and thr==0.2:
                X.assign(m=m).to_csv(f"runs/research/checker479/intraday_{m}_15m.csv",index=False); h=X[X.hv==1]; print("      high-vol by year: "+", ".join(f"{y} n{len(g)} {g.net.sum():+.1f}" for y,g in h.groupby(h.t.dt.year)))
