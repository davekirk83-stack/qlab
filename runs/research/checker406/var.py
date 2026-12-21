import warnings; warnings.filterwarnings("ignore")
from base import *
import itertools
def al(s): return s.reindex(bc.index.union(s.index)).ffill().reindex(bc.index)
nd=ndx.close; ndraw=tri(nd>nd.rolling(200).mean(),nd<=nd.rolling(200).mean()); vr=vix.close
fopts={"f7same":f7same,"f7lag1":f7same.shift(1),"f21obs":al(fu.f.rolling(21).mean().resample("1D").last()),"f3d":fu.f.resample("1D").mean().rolling(3).mean().reindex(bc.index)}
res=[]
for (fn,fx),ns,vs,vth in itertools.product(fopts.items(),(0,1),(0,1),((30,20),(25,15),(30,15))):
    Bx=pd.DataFrame(index=bc.index); Bx["r"]=B.rsi14_rev; Bx["f"]=tri(fx<0,fx>0.0003).where(fx.notna(),0); Bx["n"]=al(ndraw.shift(ns)); v=al(vr.shift(vs)); Bx["v"]=tri(v>vth[0],v<vth[1])
    S=Bx.sum(axis=1); (g,dd),_,inv=follow(S,bc,"2017","2026",365); (g2,dd2),_,inv2=follow(S,bc,"2022","2026",365); b,t=nwt(S.loc["2017":"2026"],fb.loc["2017":"2026"],28)
    res.append((fn,ns,vs,vth,round(t,2),round(100*inv),round(100*g,1),round(100*dd),round(100*g2,1),round(100*dd2)))
d=pd.DataFrame(res,columns="fund ndxlag vixlag vixth t in% g17 dd17 g22 dd22".split()); print(d.to_string())
