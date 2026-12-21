# union of bid and ask minutes; mid from both sides when present, else single side +/- half the year's median spread
import sys, numpy as np, pandas as pd
R="/home/claude/qlab/"
for p in sys.argv[1:]:
    parts=[]
    for y in range(2012,2027):
        b=pd.read_csv(f"{R}data_dukas/{p}_{y}_1m.csv.gz").drop(columns="vol"); a=pd.read_csv(f"{R}data_dukas_ask/{p}_{y}_1m.csv.gz").drop(columns="vol")
        m=b.merge(a,on="ts",how="outer",suffixes=("_b","_a")); h=(m.close_a-m.close_b).median()
        for f in ("open","high","low","close"):
            m[f+"_a"]=m[f+"_a"].fillna(m[f+"_b"]+h); m[f+"_b"]=m[f+"_b"].fillna(m[f+"_a"]-h)
        parts.append(m)
    m=pd.concat(parts); ts=pd.to_datetime(m.ts,utc=True); k=~ts.duplicated().values; m=m[k]; ts=pd.DatetimeIndex(ts[k]); o=np.argsort(ts.values); m=m.iloc[o]; ts=ts[o]
    out={"utc":ts.tz_localize(None).values.astype("datetime64[m]").astype(np.int64),"ny":ts.tz_convert("America/New_York").tz_localize(None).values.astype("datetime64[m]").astype(np.int64)}
    for f in ("open","high","low","close"): out["b"+f[0]]=m[f+"_b"].values/100; out["a"+f[0]]=m[f+"_a"].values/100
    np.savez(f"{p}_U.npz",**out); print(p,"union rows",len(m))
