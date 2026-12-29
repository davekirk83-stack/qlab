import sys; sys.path.insert(0,"/home/claude/qlab/runs/research/checker514"); from lib import *
RES=pickle.load(open(f"{HERE}/cache/controls.pkl","rb")); o=[]
def pr(*a):
    s=" ".join(str(x) for x in a); print(s,flush=True); o.append(s)
def line(T,M,mask,lab):
    r=T.R.values[mask]; cm=M[:,mask].mean(axis=1); return f"   {lab:44s} n {mask.sum():4d} | real {r.mean():+.3f}R | control {cm.mean():+.3f}R | real beats {(cm<r.mean()).mean():.1%}"
pr("EXTRA 1: daily-trend split against the matched control (market + quarter + trend state). Post-hoc split, not a claim.")
for nm in ("slow15","fast"):
    T,M=RES[(nm,"qt")]; up=T.up.values; late=(T.t>="2024").values; b=(T.set=="build").values; u=~b; cr=(T.grp=="crypto").values
    for lab,m in (("build uptrend",b&up),("build uptrend 2024-26",b&up&late),("build downtrend",b&~up),("unseen uptrend",u&up),("unseen uptrend 2024-26",u&up&late),("unseen downtrend",u&~up),("ten coins all",cr),("ten coins 2024-26",cr&late),("ten coins uptrend",cr&up),("ten coins uptrend 2024-26",cr&up&late),("non-crypto all",~cr),("non-crypto 2024-26",~cr&late)):
        pr(nm,line(T,M,m,lab))
pr("\nEXTRA 2: cost stress (extra cost per side added to every trade), mean R build / unseen")
for nm in ("slow15","fast"):
    T=pd.read_pickle(f"{HERE}/cache/T_{nm}.pkl")
    for g in ("crypto","index","metals/oil"):
        x=T[(T.grp==g)]; base={"crypto":0.0014,"index":0.0001,"metals/oil":0.0003}[g]
        pr(f"  {nm} {g}: as claimed {x[x.set=='build'].R.mean():+.3f} / {x[x.set=='unseen'].R.mean() if (x.set=='unseen').any() else float('nan'):+.3f}; costs doubled {(x[x.set=='build'].R-2*base/x[x.set=='build'].sf).mean():+.3f}; costs x3 {(x[x.set=='build'].R-4*base/x[x.set=='build'].sf).mean():+.3f}; average stop distance {x.sf.mean()*100:.2f}%, round-trip cost as a share of 1R {2*base/x.sf.mean():.1%}")
pr("\nEXTRA 3: months positive, counted over each window's own months")
for nm in ("slow15","fast"):
    T=pd.read_pickle(f"{HERE}/cache/T_{nm}.pkl"); T["ym"]=T.t.dt.tz_localize(None).dt.to_period("M")
    for lab,x,a,b in (("build 2020-23",T[(T.set=="build")&(T.t<"2024")],"2020-03","2023-12"),("build 2024-26",T[(T.set=="build")&(T.t>="2024")],"2024-01","2026-11"),("ten coins 2024-26",T[(T.grp=="crypto")&(T.t>="2024")],"2024-01","2026-11"),("unseen 2024-26",T[(T.set=="unseen")&(T.t>="2024")],"2024-01","2026-11")):
        m=x.groupby("ym").R.sum().reindex(pd.period_range(a,b,freq="M"),fill_value=0); pr(f"  {nm} {lab}: months positive {(m>0).mean():.0%} of {len(m)}; worst month {m.min():+.1f}R; total {m.sum():+.1f}R")
open(f"{HERE}/out_h_extra.txt","w").write("\n".join(o))
