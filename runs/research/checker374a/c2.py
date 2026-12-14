import pandas as pd,numpy as np,re,subprocess,json
exec(open('/home/claude/qlab/runs/research/checker374a/chk.py').read().split("P={'TEST'")[0])
aa=fam('10'); print('dup rows:',aa[aa.auctionDate.duplicated(keep=False)].values.tolist())
T=pd.read_csv('/home/claude/qlab/runs/research/checker374a/trades10.csv',parse_dates=['entry','exit','A']); t=T[(T.entry>='2010')&(T.entry<='2026-12-10')]
x=t.net.sort_values().values*1e4
def s(x): return len(x),x.mean(),x.mean()/(x.std(ddof=1)/np.sqrt(len(x)))
print('all',s(x),'drop top5',s(x[:-5]),'top10',s(x[:-10]),'drop worst5',s(x[5:]))
# dedup
td=t.drop_duplicates('A'); print('dedup',s(td.net.values*1e4))
# CPI within A-3..A
for d in cp[:0]:pass
r10=proxy('/home/claude/qlab/data_macro/DGS10.csv','DGS10',10);r=r10;idx=r.index
t2=t[t.A!='2019-06-21']; print('ex TIPS 2019-06-21',s(t2.net.values*1e4)); c=0;cA=0
for A in t.A:
    j=idx.get_loc(A); w=idx[j-3:j+1]
    c+=any(d in cps for d in w[:3]); cA+=(A in cps)
print('cpi in A-3..A-1',c,'cpi on A',cA)
# CPI weekday check
print(pd.Series([d.dayofweek for d in cp]).value_counts().to_dict())
# re-download check
import urllib.request
