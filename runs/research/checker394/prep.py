import pandas as pd, numpy as np, sys
R="/home/claude/qlab/"
REF={"EURUSD":1.1,"GBPUSD":1.3,"AUDUSD":0.68,"USDJPY":130,"USDCHF":0.9,"EURGBP":0.86,"EURCHF":1.0,"AUDNZD":1.08}
for p,ref in REF.items():
    parts=[]
    for y in range(2020,2027):
        b=pd.read_csv(f"{R}data_dukas/{p}_{y}_1m.csv.gz"); a=pd.read_csv(f"{R}data_dukas_ask/{p}_{y}_1m.csv.gz")
        sb=100.0 if b.close.median()/ref>10 else 1.0; sa=100.0 if a.close.median()/ref>10 else 1.0
        for c in("open","high","low","close"): b[c]/=sb; a[c]/=sa
        m=b.merge(a,on="ts",suffixes=("_b","_a"))
        print(p,y,"scale",sb,sa,"rows b/a/merged",len(b),len(a),len(m),"med",round(b.close.median(),4),"medspr",round((m.close_a-m.close_b).median()/(0.01 if p=="USDJPY" else 0.0001),2),"negspr%",round(((m.close_a-m.close_b)<0).mean()*100,3),flush=True)
        parts.append(m)
    m=pd.concat(parts); m["ts"]=pd.to_datetime(m.ts,utc=True); m=m.drop_duplicates("ts").sort_values("ts")
    out={"ts":m.ts.values.astype("datetime64[s]").astype("int64")}
    for c in("open","high","low","close"): out["m"+c[0]]=((m[c+"_a"]+m[c+"_b"])/2).values
    out["spr"]=(m.close_a-m.close_b).clip(lower=0).values
    np.savez(f"{p}.npz",**out)
