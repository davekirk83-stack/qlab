from eng import *
D=load("AUDCAD")
for mode in ("4h","1m"):
    t=sim(D,spread=0,fin=0,mode=mode); stats(t,f"AUDCAD zero cost {mode}",True)
    t=sim(D,mode=mode); stats(t,f"AUDCAD 1.5pip+fin {mode}",True); t.to_csv(f"audcad_{mode}.csv",index=False)
