import pandas as pd, numpy as np, sys
R="/home/claude/qlab/"; p=sys.argv[1]
B=[];A=[]
for y in range(2012,2027):
    b=pd.read_csv(f"{R}data_dukas/{p}_{y}_1m.csv.gz",usecols=["ts"]); a=pd.read_csv(f"{R}data_dukas_ask/{p}_{y}_1m.csv.gz",usecols=["ts"])
    B.append(b.ts.str[:10]); A.append(a.ts.str[:10])
b=pd.concat(B).value_counts(); a=pd.concat(A).value_counts()
bd=[str(d.date()) for d in pd.bdate_range("2012-01-02","2026-12-11")]
mb=[d for d in bd if d not in b.index]; ma=[d for d in bd if d not in a.index]; both=set(mb)&set(ma)
print(p,"weekdays",len(bd),"missing in bid",len(mb),"missing in ask",len(ma),"missing in both",len(both),"missing in either",len(set(mb)|set(ma)))
for nm,m in (("bid",mb),("ask",ma)):
    s=pd.Series(1,index=pd.to_datetime(m)); print(" ",nm,"missing by year",s.groupby(s.index.year).sum().to_dict())
print("  typical minutes on a present weekday: bid",b[b.index.isin(bd)].median(),"ask",a[a.index.isin(bd)].median())
