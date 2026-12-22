import pandas as pd, numpy as np
SCR='/tmp/claude-0/-home-claude/6103913e-5d93-5930-ba67-b97312457994/scratchpad'
U=pd.read_csv('/home/claude/qlab/runs/research/value_history_panel.csv.gz',parse_dates=['date','avail','fy_end'])
P=pd.read_pickle(f'{SCR}/my_panel.pkl')
# reference market values, $bn, from memory (approximate, year-end)
REF={'AAPL':{2015:584,2020:2250,2023:2990},'MSFT':{2015:440,2020:1680,2023:2790},'XOM':{2015:325,2020:175,2023:400},
'GOOGL':{2013:375,2015:528,2020:1190,2023:1760},'NVDA':{2015:17.7,2020:323,2023:1220},'TSLA':{2015:31.5,2020:669,2023:790},
'AMZN':{2015:317,2020:1630,2023:1570},'META':{2015:296,2020:778,2023:910},'JPM':{2015:243,2020:387,2023:492},
'WMT':{2015:196,2020:408,2023:424},'JNJ':{2015:284,2020:414,2023:377},'BRK-B':{2015:325,2020:544,2023:777},'V':{2015:188,2020:480,2023:530}}
out=[]
for tk,d in REF.items():
    for y,ref in d.items():
        dt=pd.Timestamp(f'{y}-12-31')
        u=U[(U.ticker==tk)&(U.date==dt)]; p=P[(P.ticker==tk)&(P.date==dt)]
        hu=u.mcap.iloc[0]/1e9 if len(u) else np.nan; mp=p.mcap.iloc[0]/1e9 if len(p) else np.nan
        out.append((tk,y,ref,round(hu,1),round(hu/ref-1,3) if hu==hu else np.nan,round(mp,1), p.sh.iloc[0]/1e6 if len(p) else np.nan, p.splitf.iloc[0] if len(p) else np.nan, round(p.px.iloc[0],2) if len(p) else np.nan))
O=pd.DataFrame(out,columns=['ticker','year','ref_bn','his_bn','his_vs_ref','mine_bn','filed_sh_m','splitf','px'])
print(O.to_string(index=False))
# systematic: his mcap v today's snapshot market cap at the last date
snap=pd.read_csv('/home/claude/qlab/data_fund/yf/snapshot.csv').set_index('ticker')
L=U[U.date==U.date.max()].set_index('ticker'); px=P[P.date==U.date.max()].set_index('ticker').px
import glob,os
last={}
for tk in L.index:
    x=pd.read_csv(f'/home/claude/qlab/data_fund/px/{tk}.csv.gz'); last[tk]=x.Close.iloc[-1]
r=(L.mcap/px.reindex(L.index))*pd.Series(last)/snap.marketCap.reindex(L.index)
r=r.dropna(); lr=np.log(r)
print('his implied share count x latest price v snapshot market cap, n',len(r),'median ratio',round(r.median(),3),'within 10%',round((lr.abs()<0.1).mean(),3),'off >20%',int((lr.abs()>0.182).sum()))
print(r[lr.abs()>0.182].sort_values().round(2).to_dict())
# big jumps in his implied share count month to month (split handling faults)
U=U.sort_values(['ticker','date']); 
pxall=P.set_index(['ticker','date']).px
U['px']=pxall.reindex(pd.MultiIndex.from_frame(U[['ticker','date']])).values
U['ish']=U.mcap/U.px; U['j']=U.groupby('ticker').ish.pct_change()
j=U[(U.j.abs()>0.4)]
print('month-to-month jumps >40% in his implied share count:',len(j)); print(j[['date','ticker','avail','fy_end','j']].to_string())
