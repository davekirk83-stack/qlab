import pandas as pd, numpy as np, os
D='/home/claude/qlab/'
m=pd.read_csv(D+'data_stocks_sp500_membership.csv',parse_dates=['start_date','end_date'])
tick=set(m.ticker); have={f[:-7] for f in os.listdir(D+'data_stocks') if f.endswith('.csv.gz')}
print('membership tickers',len(tick),'with price',len(tick&have),'price files',len(have))
C={};last=None
for t in tick&have:
    d=pd.read_csv(D+f'data_stocks/{t}.csv.gz',parse_dates=['Date']).dropna(subset=['Close']).drop_duplicates('Date').set_index('Date').sort_index()
    C[t]=d.Close
P=pd.DataFrame(C).sort_index()
print('last date',P.index[-1].date(),'first',P.index[0].date())
print('nonpositive',(P<=0).sum().sum())
idx=P.index
mx=P.rolling(252,min_periods=252).max()
nr=P/mx; mo=P.shift(21)/P.shift(252)-1
last_day=pd.Series(idx,index=idx).groupby([idx.year,idx.month]).max()
rows=[]
for t in last_day:
    if t<pd.Timestamp('2006-01-01'): continue
    i=idx.get_loc(t)
    if i+126>=len(idx): continue
    mem=m[(m.start_date<=t)&(m.end_date.isna()|(m.end_date>t))].ticker
    u=[x for x in set(mem) if x in P.columns and not np.isnan(nr.iat[i,P.columns.get_loc(x)]) and not np.isnan(P.iat[i,P.columns.get_loc(x)])]
    f=(P.iloc[i+126][u]/P.iloc[i][u]-1).dropna()
    n=nr.iloc[i][u][f.index].sort_values(); k=max(1,len(n)//10)
    mm=mo.iloc[i][f.index].dropna().sort_values()
    rows.append(dict(t=t,top=f[n.index[-k:]].mean(),bot=f[n.index[:k]].mean(),uni=f.mean(),mom=f[mm.index[-max(1,len(mm)//10):]].mean(),N=len(f)))
R=pd.DataFrame(rows).set_index('t')
for nm,a,b in[('TRAIN','2006','2015'),('TEST','2016','2026')]:
    r=R.loc[a:b]; r=r.assign(d=r.top-r.uni)
    yr=r.groupby(r.index.year).d.mean()
    print(nm,len(r),'top %.4f bot %.4f uni %.4f top-uni %.4f mom %.4f N %.0f yrs>0 %d/%d'%(r.top.mean(),r.bot.mean(),r.uni.mean(),r.d.mean(),r.mom.mean(),r.N.mean(),(yr>0).sum(),len(yr)))
print(R.index[-1])
