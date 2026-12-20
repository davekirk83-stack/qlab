import pandas as pd
D="/home/claude/qlab/data_fxmacro/"
x=pd.read_csv(D+"BIS_WS_XRU.csv.gz"); print(x.groupby(["FREQ","COLLECTION"]).size())
x=x[(x.FREQ=="D")&(x.COLLECTION=="A")]
x["v"]=pd.to_numeric(x.OBS_VALUE,errors="coerce")
print(x.groupby(["REF_AREA","CURRENCY"]).agg(a=("TIME_PERIOD","min"),b=("TIME_PERIOD","max"),n=("v","count"),nan=("v",lambda s:s.isna().sum())))
c=pd.read_csv(D+"BIS_WS_CBPOL.csv.gz"); print(c.FREQ.value_counts())
c["v"]=pd.to_numeric(c.OBS_VALUE,errors="coerce")
d=c[c.FREQ=="D"]
print(d[d.REF_AREA.isin("AU CA CH DE GB JP NO NZ SE US XM".split())].groupby("REF_AREA").agg(a=("TIME_PERIOD","min"),b=("TIME_PERIOD","max"),n=("v","count"),nan=("v",lambda s:s.isna().sum()),mn=("v","min")))
e=pd.read_csv(D+"BIS_WS_EER.csv.gz"); e=e[(e.EER_TYPE=="R")&(e.EER_BASKET=="N")]
print(e.groupby("REF_AREA").TIME_PERIOD.agg(["min","max"]).T.to_string())
de=x[x.REF_AREA=="DE"].set_index("TIME_PERIOD").v
print(de["1998-12-20":"1999-01-10"]); print(de.tail(8))
