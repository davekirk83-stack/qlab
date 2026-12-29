import sys; sys.path.insert(0,"/home/claude/qlab/runs/research/checker514"); from lib import *
P=load_all(list(ALL)); o=[]
def pr(*a):
    s=" ".join(str(x) for x in a); print(s,flush=True); o.append(s)
for nm,fn in (("slow4",lambda p: slow_trades(p,4)),("slow15",lambda p: slow_trades(p,15)),("fast",fast_trades)):
    T=pd.DataFrame([r for n in ALL for r in fn(P[n])]); T["set"]=np.where(T.mkt.isin(BUILD),"build","unseen"); T.to_pickle(f"{HERE}/cache/T_{nm}.pkl")
    for st in ("build","unseen"):
        x=T[T.set==st]; pr(f"\n{nm} {st}: {summ(x)}")
        for g,y in x.groupby("grp"): pr(f"    {g:10s} {summ(y)}")
        pr("    by year: "+", ".join(f"{y} {z.R.sum():+.1f}R ({len(z)})" for y,z in x.groupby(x.t.dt.year)))
        pr("    by market: "+", ".join(f"{m[:6]} {z.R.mean():+.2f} ({len(z)})" for m,z in x.groupby("mkt")))
    if nm=="fast": pr(f"   fast: mean ext {T.ext.mean():+.3f}; entries where 'hour before' bar is not exactly 1h earlier: {(T.hourgap!=1).mean():.1%}; entry before detection close: {(T.t<=T.det).sum()}")
open(f"{HERE}/out_a_trades.txt","w").write("\n".join(o))
