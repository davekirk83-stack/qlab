from eng import *
SP={"AUDCAD":1.5,"NZDCAD":3.5,"AUDNZD":2.5,"EURCHF":2.0,"EURGBP":0.9}
allz={};allc={}
for suf in ("","_U"):
    print("=== dataset","inner-join" if suf=="" else "UNION (gap-filled)","===")
    pz=[];pc=[]
    for p in SP:
        D=load(p+suf)
        z=sim(D,spread=0,fin=0,mode="1m"); c=sim(D,spread=SP[p],mode="1m"); z["p"]=p;c["p"]=p; pz.append(z); pc.append(c)
        stats(z,f"{p} zero cost"); stats(c,f"{p} {SP[p]}pip+fin")
        if p=="AUDCAD" and suf=="_U":
            stats(c,"AUDCAD union detail",True)
            stats(sim(D,spread=1.5,mode="4h"),"AUDCAD union 4h-bar exits")
            for sp in (2.0,2.5,3.0,4.0,5.0,6.0): stats(sim(D,mode="1m",spread=sp),f"  union spread {sp}")
            stats(sim(D,mode="1m",slip=0.5),"  union 1.5 + 0.5 slip stops"); stats(sim(D,mode="1m",spread=2.5,slip=0.5,rollmult=3),"  union 2.5,x3 roll,0.5 slip")
            for n in (15,20,25):
                for k in (1.5,2.0,2.5): stats(sim(D,mode="1m",n=n,k=k),f"  union BB {n}/{k}")
            for a in (("ny",17),("ny",19),("ny",16),("utc",0),("utc",1),("utc",3)): stats(sim(D,mode="1m",anchor=a),f"  union anchor {a}")
            stats(sim(D,mode="1m",delay=75),"  union delay 75m")
            y=c.tin.dt.year; print("  union split 2012-19 %+.1f | 2020-26 %+.1f"%(c.r[y<=2019].sum(),c.r[y>=2020].sum()))
            r=np.sort(c.r.values); print("  union drop top10/20/50",[round(r[:-k].sum(),1) for k in (10,20,50)])
        if p!="AUDCAD" and suf=="_U":
            v=[sim(D,spread=SP[p],mode="1m",n=n,k=k).r.sum() for n in (15,20,25) for k in (1.5,2.0,2.5)]; print("   BB grid totals",np.round(v,1))
            v0=[sim(D,spread=0,fin=0,mode="1m",anchor=a).r.sum() for a in (("ny",18),("ny",17),("ny",19),("ny",16),("utc",0),("utc",1))]; print("   zero-cost by anchor",np.round(v0,1))
        if p=="AUDCAD" and suf=="_U":
            v0=[sim(D,spread=0,fin=0,mode="1m",anchor=a).r.sum() for a in (("ny",18),("ny",17),("ny",19),("ny",16),("utc",0),("utc",1))]; print("   zero-cost by anchor",np.round(v0,1))
        del D
    stats(pd.concat(pz),"POOLED zero cost"); stats(pd.concat(pc),"POOLED after costs")
