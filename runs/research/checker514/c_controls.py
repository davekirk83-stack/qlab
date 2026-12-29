import sys; sys.path.insert(0,"/home/claude/qlab/runs/research/checker514"); from lib import *
P=load_all(list(ALL)); o=[]
def pr(*a):
    s=" ".join(str(x) for x in a); print(s,flush=True); o.append(s)
@njit(cache=True)
def draws(O,H,L,C,SL,tns,order,lo,hi,sf,c,f,nsim,seed):
    np.random.seed(seed); nt=len(sf); out=np.empty((nsim,nt)); N=len(C)
    for s in range(nsim):
        for i in range(nt):
            while True:
                k=order[lo[i]+int(np.random.random()*(hi[i]-lo[i]))]
                if k<N-8: break
            e=C[k]; stop=e*(1-sf[i]); pnl,kx=sim(O,H,L,C,SL,k,e,stop,2880)
            days=(tns[kx]-tns[k])/86400e9; out[s,i]=(pnl/e-2*c-f*days)/sf[i]
    return out
def control(T,mode,nsim=500,seed=3):
    """mode 'any': any bar in the market's record; 'q': same market+year-quarter; 'qt': same market+year-quarter+daily trend state. Returns matrix nsim x len(T) aligned to T's order"""
    M=np.empty((nsim,len(T))); T=T.reset_index(drop=True)
    for n,g in T.groupby("mkt"):
        p=P[n]; t=p["t"]; yq=(t.year.values-2019)*4+(t.quarter.values-1); N=len(t)
        key=np.zeros(N,np.int64) if mode=="any" else yq.astype(np.int64) if mode=="q" else (yq*2+p["up15"]).astype(np.int64)
        valid=np.arange(N)>=(200 if mode!="any" else 3000); key=np.where(valid,key,-1)
        order=np.argsort(key,kind="stable").astype(np.int64); ks=key[order]
        tk=key[g.k15.values]; lo=np.searchsorted(ks,tk,"left"); hi=np.searchsorted(ks,tk,"right"); c,f=cost(n)
        M[:,g.index.values]=draws(p["O"],p["H"],p["L"],p["C"],p["SL15"],t.asi8,order,lo.astype(np.int64),hi.astype(np.int64),g.sf.values,c,f,nsim,seed+len(n)+int(g.k15.values[0])%1000)
    return M
def line(T,M,mask,lab):
    if mask.sum()<10: return f"   {lab:34s} too few"
    r=T.R.values[mask]; cm=M[:,mask].mean(axis=1); return f"   {lab:34s} n {mask.sum():4d} | real {r.mean():+.3f}R | control mean {cm.mean():+.3f}R (5-95%: {np.percentile(cm,5):+.2f} to {np.percentile(cm,95):+.2f}) | real beats {(cm<r.mean()).mean():.1%} | excess {r.mean()-cm.mean():+.3f}R"
RES={}
for nm in ("slow15","fast"):
    T=pd.read_pickle(f"{HERE}/cache/T_{nm}.pkl").reset_index(drop=True)
    T["k15"]=T.k.values   # both simulated on 15m bars: k is the 15m entry bar
    for mode,lab in (("qt","MATCHED on market + year-quarter + daily trend state"),("q","matched on market + year-quarter only"),("any","UNMATCHED: any time in the same market's record (the owner's control)")):
        M=control(T,mode); RES[(nm,mode)]=(T,M); pr(f"\n{nm.upper()} trade, control {lab}, 500 portfolios")
        late=(T.t>="2024").values
        for st in ("build","unseen"):
            m=(T.set==st).values; pr(line(T,M,m,f"{st} whole period")); pr(line(T,M,m&late,f"{st} 2024-26")); pr(line(T,M,m&~late,f"{st} 2020-23"))
            for g in ("crypto","index","metals/oil"):
                mg=m&(T.grp==g).values
                if mg.sum(): pr(line(T,M,mg,f"{st} {g}")); pr(line(T,M,mg&late,f"{st} {g} 2024-26"))
        m=np.ones(len(T),bool); pr(line(T,M,m,"all 24 markets")); pr(line(T,M,late,"all 24 markets 2024-26"))
        if mode=="qt":
            up=T.up.values; pr(line(T,M,(T.set=="build").values&up,"build, daily uptrend only")); pr(line(T,M,(T.set=="build").values&~up,"build, daily downtrend only"))
pickle.dump(RES,open(f"{HERE}/cache/controls.pkl","wb"))
# ---- claim 5: decay of the slow entry's timing value: enter d days after the confirming close, same stop distance (fraction of price), same exit
pr("\nCLAIM 5 decay: slow-trade events (build markets, all confirmed up-breaks, no one-position rule), entry delayed by d days, same stop fraction and exit; mean R")
T=pd.read_pickle(f"{HERE}/cache/T_slow15.pkl"); rows=[]
for n in BUILD:
    p=P[n]; t=p["t"]; c,f=cost(n)
    for r in p["cl"]:
        if r["exit"]!=1: continue
        j=r["end"]; w=r["RH"]-r["RL"]; e0=p["C4"][j]; sf=(e0-(r["RH"]-0.1*w))/e0; k0=int(p["last15"][j])
        for d in (0,0.25,0.5,1,2,4,8,16):
            k=k0 if d==0 else int(np.searchsorted(t.asi8,(t[k0]+pd.Timedelta(days=d)).value))
            if k+2900>=len(t): continue
            e=p["C"][k]; pnl,kx=sim(p["O"],p["H"],p["L"],p["C"],p["SL15"],k,e,e*(1-sf),2880); days=(t[kx]-t[k]).total_seconds()/86400
            rows.append(dict(grp=p["grp"],d=d,R=(pnl/e-2*c-f*days)/sf,late=t[k0]>=pd.Timestamp("2024",tz="UTC")))
D=pd.DataFrame(rows); pv=D.pivot_table(index="grp",columns="d",values="R",aggfunc="mean"); pr(pv.round(2).to_string()); pr("  n per cell: "+str(D[D.d==0].groupby("grp").size().to_dict()))
pv=D[D.late].pivot_table(index="grp",columns="d",values="R",aggfunc="mean"); pr(" 2024-26 only:"); pr(pv.round(2).to_string())
open(f"{HERE}/out_c_controls.txt","w").write("\n".join(o))
