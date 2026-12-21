from sim import *
X={k:ind(bars(k,"1h")) for k in COST}
def pool(line,side="both",**kw):
    out=[]
    for k,x in X.items():
        ls,lx,ss,sx,st,mb=rules(x,line)
        st=kw.pop("k_",st) if "k_" in kw else st
        hf=kw.get("cash")
        kk={a:b for a,b in kw.items() if a not in("cash",)}
        if hf:
            hr=np.roll(x.index.hour.values,-1)  # hour of entry bar
            m=(hr>=14)&(hr<=19) if k!="DAX" else (hr>=8)&(hr<=15)
            ls=ls&m; ss=ss&m
        if side in("both","L"): out.append(sim(x,k,ls,lx,1,st,mb,**kk).assign(mk=k))
        if side in("both","S"): out.append(sim(x,k,ss,sx,-1,st,mb,**kk).assign(mk=k))
    return pd.concat(out)
for line in ("K1","K2","K3"):
    print("==",line)
    print("base        ",summ(pool(line)))
    print("entry@close ",summ(pool(line,entry="close")))
    print("exit@close  ",summ(pool(line,exit_at="close")))
    print("both@close  ",summ(pool(line,entry="close",exit_at="close")))
    for k_ in (1,3,5,0): print(f"stop {k_}      ",summ(pool(line,k_=k_)))
    print("half spread ",summ(pool(line,spread=None)) if 0 else "")
    for s in ("L","S"):
        print("cash",s,"     ",summ(pool(line,side=s,cash=True)))
    d=pool(line,side="L",cash=True)
    for k in COST: print("  cash L",k,summ(d[d.mk==k]))
    d=pool(line,side="L",entry="close",exit_at="close",k_=0)
    print("L no-stop both@close",summ(d))
