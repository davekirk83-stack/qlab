import pandas as pd, numpy as np
B='/home/claude/qlab/'
cb=pd.read_csv(B+'data_long/btc_cb_1h_2018_2020.csv',index_col=0); cb.index=pd.to_datetime(cb.index,utc=True)
print('cb dups',cb.index.duplicated().sum(),'range',cb.index.min(),cb.index.max())
bn=pd.read_csv(B+'data_binance/BTCUSDT_5m.csv.gz')
bn.index=pd.to_datetime(bn.t.astype('int64'),unit='ms',utc=True)
print('bn dups',bn.index.duplicated().sum(),'range',bn.index.min(),bn.index.max())
bn=bn[~bn.index.duplicated()].sort_index()
bh=bn.o.resample('1h').first().dropna()
cbo=cb.open[cb.index<'2020-01-01']
cbo=cbo[~cbo.index.duplicated()]
bo=bh[bh.index>='2020-01-01']
btc=pd.concat([cbo,bo]).sort_index()
# gaps
full=pd.date_range(btc.index.min(),btc.index.max(),freq='1h')
miss=full.difference(btc.index); print('missing hours',len(miss), 'by year',pd.Series(miss.year).value_counts().sort_index().to_dict())
# splice
print(cb.open.loc['2019-12-31 22:00':].head(3).to_dict() if False else '')
print('cb last',cb.close[cb.index<'2020-01-01'].iloc[-1],'bn first open',bo.iloc[0])
print('cb2020 vs bn2020 overlap median rel diff',((cb.open.reindex(bh.index).dropna()/bh.reindex(cb.open.reindex(bh.index).dropna().index))-1).abs().median())
cfg={'NDX':(13,1.5),'SPX':(13,1.5),'DAX':(6,2.0)}
def stats(t,name):
    if len(t)==0: return f'{name}: n=0'
    return f"{name}: n={len(t)} win={np.mean(t.net>0)*100:.1f}% mean={t.net.mean():.1f}bp total={t.net.sum()/100:.1f}%"
for k,(h,c) in cfg.items():
    d=pd.read_csv(B+f'data_daily/{k}.csv',index_col=0); d.index=pd.to_datetime(d.index,utc=True).normalize().tz_localize(None)
    d=d[~d.index.duplicated()]
    rows=[];allr=[]
    prev=d.shift(1); pidx=pd.Series(d.index,index=d.index).shift(1)
    for dt in d.index:
        if dt.weekday()!=0 or dt<pd.Timestamp('2018-01-08'): continue
        p=pidx[dt]
        if pd.isna(p) or (dt-p).days>4: continue
        t0=pd.Timestamp(dt-pd.Timedelta(days=3)).tz_localize('UTC')+pd.Timedelta(hours=21)
        t1=pd.Timestamp(dt).tz_localize('UTC')+pd.Timedelta(hours=h)
        if t0 not in btc.index or t1 not in btc.index: continue
        S=btc[t1]/btc[t0]-1
        o,cl=d.open[dt],d.close[dt]; pc=d.close[p]
        allr.append((dt,S,o/pc-1,cl/o-1))
        if abs(S)>=0.015:
            sg=1 if S>0 else -1
            rows.append((dt,sg*(cl/o-1)*1e4-c))
    a=pd.DataFrame(allr,columns=['d','S','gap','oc']).set_index('d')
    t=pd.DataFrame(rows,columns=['d','net']).set_index('d')
    print('\n==',k,'Mondays',len(a),'corr(S,gap)=%.3f corr(S,oc)=%.3f'%(a.S.corr(a.gap),a.S.corr(a.oc)))
    for nm,(s,e) in {'2018-22':(2018,2022),'2023-26':(2023,2026),'2023-24':(2023,2024),'2025-26':(2025,2026)}.items():
        print(stats(t[(t.index.year>=s)&(t.index.year<=e)],nm))
    print('by-year bp',t.net.groupby(t.index.year).sum().round(0).to_dict())
