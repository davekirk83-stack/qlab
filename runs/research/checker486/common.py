import pandas as pd, numpy as np
ROOT='/home/claude/qlab/'
def load_tn():
    d=pd.read_csv(ROOT+'data_daily/TNOTE.csv',index_col=0)
    d.index=pd.to_datetime(d.index,utc=True).tz_convert(None).normalize()
    d=d[~d.index.duplicated()].sort_index().dropna(subset=['close'])
    return d
def load_etf(s):
    d=pd.read_csv(ROOT+f'data_alpaca/{s}_1day.csv.gz')
    d.index=pd.to_datetime(d['ts'],utc=True).dt.tz_convert(None).dt.normalize()
    return d[~d.index.duplicated()].sort_index()
def blocks(close,k=3,off=0,drop_incomplete=True):
    """long from close k+off sessions before month end to close off sessions before month end.
    returns DataFrame indexed by month-end date: ret (simple, bp), entry, exit dates"""
    c=close.dropna(); ym=c.index.to_period('M')
    pos=np.arange(len(c)); rows=[]
    last=pd.Series(pos,index=c.index).groupby(ym).max()
    months=list(last.index)
    for m in months:
        e=last[m]-off; s=e-k
        if s<0: continue
        rows.append((m,c.index[s],c.index[e],(c.iloc[e]/c.iloc[s]-1)*1e4))
    r=pd.DataFrame(rows,columns=['m','entry','exit','bp']).set_index('m')
    if drop_incomplete:
        # drop final month if data ends before a true month end (last obs not within 4 cal days of month end)
        lastd=c.index[-1]
        if (lastd+pd.offsets.BMonthEnd(0))!=lastd: r=r.iloc[:-1]
    return r
def st(x):
    x=np.asarray(x,float); n=len(x); m=x.mean(); s=x.std(ddof=1)
    return m, m/(s/np.sqrt(n)) if n>1 else np.nan, n
