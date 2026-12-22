import warnings; warnings.filterwarnings("ignore")
import numpy as np, pandas as pd, sys
sys.argv=[""]; src=open("runs/research/checker430/chk.py").read().split("C={k:Cls")[0]; exec(src)
_load=load
def load(n):
    c=_load(n)
    if n=="OIL": c=c[c>5]   # drop the negative/near-zero April 2020 prints
    if n=="NATGAS":         # remove the roll-day return (2nd-last trading day of month), chain the rest
        r=c.pct_change().fillna(0); rk=r.groupby([r.index.year,r.index.month]).cumcount(ascending=False); r[rk.values==1]=0; c=(1+r).cumprod()*c.iloc[0]
    return c
c=Cls("Metals and energy",CL["Metals and energy"]); out=[]
for h in H:
    x=cells(c.excess(h),c.S,c.yr); lb=label(x)
    for i in range(36):
        if lb[i]!="no edge" or (h,SN[i]) in [("f1","up / neutral / flat week / hard day"),("f5","down / oversold / bad week / hard day"),("f20","down / neutral / strong week / normal day")]:
            out.append(f"{h} {SN[i]} {x['edge'][i]:+.2f}% t{x['t'][i]:+.1f} n{x['n'][i]} {lb[i]}")
print("\n".join(out)); open("runs/research/checker430/cleaned_metals.txt","w").write("\n".join(out))
