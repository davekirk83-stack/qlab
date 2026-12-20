import pandas as pd, numpy as np
R="/home/claude/qlab/"
for p,y in(("GBPUSD",2021),("AUDUSD",2024),("USDJPY",2025),("EURUSD",2020)):
    b=pd.read_csv(f"{R}data_dukas/{p}_{y}_1m.csv.gz",usecols=["ts","close"]); a=pd.read_csv(f"{R}data_dukas_ask/{p}_{y}_1m.csv.gz",usecols=["ts","close"])
    miss=b[~b.ts.isin(a.ts)].copy(); miss["ts"]=pd.to_datetime(miss.ts,utc=True)
    d=miss.ts.dt.date.value_counts()
    print(p,y,"missing min",len(miss),"days affected",len(d),"days with >1000 missing",(d>1000).sum(), "extra in ask",(~a.ts.isin(b.ts)).sum())
    print(" by month",miss.ts.dt.month.value_counts().sort_index().to_dict())
    print(" by NY hour",miss.ts.dt.tz_convert("America/New_York").dt.hour.value_counts().sort_index().to_dict())
    m=b.merge(a,on="ts"); s=(m.close_y-m.close_x)/(1 if p=="USDJPY" else 100)/(0.01 if p=="USDJPY" else 0.0001); print(" spread pips med/mean/neg%",s.median().round(2),s.mean().round(2),(s<0).mean().round(4))
