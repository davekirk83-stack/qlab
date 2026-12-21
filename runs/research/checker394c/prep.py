import sys, glob, numpy as np, pandas as pd
R="/home/claude/qlab/"
for p in sys.argv[1:]:
    parts=[]
    for y in range(2012,2027):
        b=pd.read_csv(f"{R}data_dukas/{p}_{y}_1m.csv.gz"); a=pd.read_csv(f"{R}data_dukas_ask/{p}_{y}_1m.csv.gz")
        nb,na=len(b),len(a)
        m=b.merge(a,on="ts",suffixes=("_b","_a")); parts.append(m.drop(columns=["vol_b","vol_a"]))
        print(p,y,"bid rows",nb,"ask rows",na,"both",len(m),"medclose",b.close.median(),flush=True)
    m=pd.concat(parts); del parts
    ts=pd.to_datetime(m.ts,utc=True); m=m[~ts.duplicated().values]; ts=pd.DatetimeIndex(ts[~ts.duplicated()])
    o=np.argsort(ts.values); m=m.iloc[o]; ts=ts[o]
    ny=ts.tz_convert("America/New_York").tz_localize(None)
    out={"utc":(ts.tz_localize(None).values.astype("datetime64[m]").astype(np.int64)),"ny":ny.values.astype("datetime64[m]").astype(np.int64)}
    sc=100.0 if m.close_b.median()>10 else 1.0
    print(p,"scale",sc,"rows",len(m))
    for f in ("open","high","low","close"):
        out["b"+f[0]]=m[f+"_b"].values/sc; out["a"+f[0]]=m[f+"_a"].values/sc
    np.savez(f"{p}.npz",**out)
