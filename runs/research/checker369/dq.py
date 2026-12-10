import pandas as pd, numpy as np, sys
S=sys.argv[1]
d=pd.read_csv(S+"/SPX_refreshed.csv",index_col=0); d.index=pd.to_datetime(d.index,utc=True)
print(len(d), d.index[0], d.index[-1]); print("times", pd.Series(d.index.strftime("%H:%M")).value_counts().to_dict())
d.index=d.index.tz_convert(None).normalize()
print("dups",d.index.duplicated().sum(),"monotonic",d.index.is_monotonic_increasing,"nan",d.isna().sum().to_dict())
print("weekend bars",(d.index.dayofweek>=5).sum())
gap=pd.Series(d.index[1:]-d.index[:-1],index=d.index[1:]).dt.days; print("gaps>4d:\n",gap[gap>4])
bd=pd.bdate_range(d.index[0],d.index[-1]); miss=bd.difference(d.index); print("missing bdays",len(miss),"per yr",pd.Series(miss.year).value_counts().sort_index().to_dict())
print("bars per yr",pd.Series(d.index.year).value_counts().sort_index().to_dict())
bad=d[(d.high<d[['open','close']].max(axis=1)-1e-6)|(d.low>d[['open','close']].min(axis=1)+1e-6)|(d.high<d.low)]; print("OHLC inconsistent",len(bad)); print(bad.head(10))
print("high==low",(d.high==d.low).sum(), "open==prevclose", (d.open==d.close.shift()).sum(), pd.Series(d.index[d.open==d.close.shift()].year).value_counts().sort_index().to_dict())
r=d.close.pct_change(); print("biggest moves\n",r[abs(r)>0.07])
print("range/close >10%:\n",((d.high-d.low)/d.close)[((d.high-d.low)/d.close)>0.09])
# compare against data_hist/SPX_yahoo.csv
h=pd.read_csv("data_hist/SPX_yahoo.csv",index_col=0,parse_dates=True); j=d.join(h[['Close','High','Low','Open']],how='inner')
print("overlap",len(j),"max abs close diff",(j.close-j.Close).abs().max(),"high",(j.high-j.High).abs().max(),"low",(j.low-j.Low).abs().max(), "in d not h", len(d.index.difference(h.index)), d.index.difference(h.index)[:5], "in h not d", len(h.index[h.index>=d.index[0]].difference(d.index)))
print("monday count",(d.index.dayofweek==0).sum()); print(d.tail(3))
