import pandas as pd, numpy as np
R="/home/claude/qlab/"
for p,y in(("GBPUSD",2021),("EURUSD",2021),("USDJPY",2025)):
    b=pd.read_csv(f"{R}data_dukas/{p}_{y}_1m.csv.gz"); a=pd.read_csv(f"{R}data_dukas_ask/{p}_{y}_1m.csv.gz")
    print(p,y,"bid rows",len(b),"ask rows",len(a),"bid dup",b.ts.duplicated().sum(),"ask dup",a.ts.duplicated().sum())
    ex=a[~a.ts.isin(b.ts)].copy(); ex["t"]=pd.to_datetime(ex.ts,utc=True)
    print(" ask-not-in-bid",len(ex)," by month",ex.t.dt.month.value_counts().sort_index().to_dict())
    print(" by NY hour",ex.t.dt.tz_convert("America/New_York").dt.hour.value_counts().sort_index().to_dict())
    print(" flat bar share in extra",(ex.high==ex.low).mean().round(3),"vol0",(ex.vol==0).mean().round(3))
    print(ex.head(5).to_string()); print(b.head(3).to_string()); print(b[b.ts>=ex.ts.iloc[0]].head(3).to_string())
    print(" bid flat share",(b.high==b.low).mean().round(3),"ask flat share",(a.high==a.low).mean().round(3))
