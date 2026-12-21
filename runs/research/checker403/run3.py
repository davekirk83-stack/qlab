from sim import *
import itertools
res=[]
for tf in ("1h","4h","1D"):
    X={k:ind(bars(k,tf)) for k in COST}; mb=20 if tf=="1D" else 48
    vers=[]
    for m,exn,st in itertools.product((1.5,2,2.5),("ma","up"),(2,3,0)): vers.append(("pull",m,exn,st))
    for sq,exn,st in itertools.product((True,False),("ma","e50","lo"),(1.5,3)): vers.append(("brk",sq,exn,st))
    for v in vers:
        out=[]
        for k,x in X.items():
            c=x.close
            if v[0]=="pull":
                sig=(x.tu&(c<x.ma-v[1]*x.sd)).values; ex=(c>=(x.ma if v[2]=="ma" else x.up)).values
            else:
                sig=(x.tu&(c>x.up)&(x.sq if v[1] else True)).values; ex=(c<{"ma":x.ma,"e50":x.e50,"lo":x.lo}[v[2]]).values
            out.append(sim(x,k,sig,ex,1,v[3],mb).assign(mk=k))
        d=pd.concat(out).assign(p=lambda q:per(q.t)); pp=d.groupby("p").net.mean(); mm=d.groupby("mk").net.mean()
        ok=(pp.reindex(["U1","U2","LY"])>0).all() and (mm>0).sum()>=3
        res.append((tf,)+v+(len(d),round(d.net.mean(),3),round(d.gross.mean(),3))+tuple(round(pp.get(p,np.nan),3) for p in ("U1","U2","LY"))+tuple(round(mm.get(k,np.nan),3) for k in COST)+(ok,))
        if tf=="4h" and v==("pull",2,"ma",2):
            for k in COST:
                q=d[d.mk==k]; print("4h K1 long",k,summ(q))
            d["y"]=d.t.dt.year; print(d.groupby("y").net.agg(["count","mean","sum"]).round(3)); print("t-stat net",round(d.net.mean()/d.net.std()*len(d)**.5,2))
r=pd.DataFrame(res,columns=["tf","type","a","exit","stop","n","net","gross","U1","U2","LY","NQ","SP","DJ","DAX","PASS"])
pd.set_option("display.width",250); pd.set_option("display.max_rows",500); print(r.to_string()); print("versions",len(r),"pass",r.PASS.sum(), "all-3-periods-positive",((r.U1>0)&(r.U2>0)&(r.LY>0)).sum())
print(r.groupby(["tf","type"])[["net","gross"]].mean().round(3))
