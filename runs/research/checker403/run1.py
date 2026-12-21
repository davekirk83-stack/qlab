from sim import *
import sys
tf=sys.argv[1] if len(sys.argv)>1 else "1h"
X={k:ind(bars(k,tf)) for k in COST}
for line in ("K1","K2","K3"):
    allt=[]
    for k,x in X.items():
        ls,lx,ss,sx,st,mb=rules(x,line)
        L=sim(x,k,ls,lx,1,st,mb); S=sim(x,k,ss,sx,-1,st,mb)
        # one position per market per line: merge chronologically, drop overlaps
        d=pd.concat([L,S]).assign(mk=k); allt.append(d)
        print(line,k,"L",summ(L)); print(line,k,"S",summ(S))
    d=pd.concat(allt); print(line,"POOL",summ(d)); print(line,"POOL L",summ(d[d.side>0])); print(line,"POOL S",summ(d[d.side<0]))
    d.to_pickle(f"tr_{line}_{tf}.pkl")
for k,x in X.items():
    x=x[x.index>="2020-01-01"]; print(k,"spread/ATR median",round(COST[k]/x.atr.median(),3))
