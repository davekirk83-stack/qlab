import pandas as pd
from chk import load
df=load('USA500IDXUSD',False); df['ny']=df.ts.dt.tz_localize('UTC').dt.tz_convert('America/New_York')
for s in ('2021-11-03','2023-03-22','2026-06-17'):
    q=df[(df.ny>=pd.Timestamp(s+' 13:40',tz='America/New_York'))&(df.ny<=pd.Timestamp(s+' 14:10',tz='America/New_York'))]
    print(s,len(q),q.ny.dt.strftime('%H:%M').tolist()[:40])
