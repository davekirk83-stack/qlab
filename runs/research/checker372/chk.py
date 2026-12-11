import pandas as pd, numpy as np
def load(m):
    d=pd.read_csv(f'/home/claude/qlab/data_daily/{m}.csv',index_col=0)
    d.index=pd.to_datetime(d.index,utc=True).tz_localize(None).normalize()
    d=d[~d.index.duplicated(keep='last')].sort_index()
    return d[d.index<=pd.Timestamp('2026-12-03')].dropna(subset=['close'])
def run(m,shift=0):
    d=load(m); c=d.close; r=np.log(c).diff()
    sig=np.sqrt(252)*r.rolling(21).std(); w=np.minimum(2,0.10/sig); F=w.diff()
    Fv=F.values; n=len(F); hi=np.full(n,np.nan); lo=np.full(n,np.nan)
    for i in range(n):
        h=Fv[:i]; h=h[~np.isnan(h)]
        if len(h)>=500: hi[i]=np.quantile(h,.8); lo[i]=np.quantile(h,.2)
    buy=Fv>=hi; sell=Fv<=lo; ok=~np.isnan(hi)
    idx=d.index; nights=pd.Series(idx[1:]-idx[:-1],index=idx[:-1]).dt.days
    # entry at t+shift, exit t+shift+1
    ret=(c.shift(-1)/c-1)*1e4
    nt=nights.reindex(idx)
    long_net=ret-1.5-nt*700/365; short_net=-ret-1.5
    def sh(s): return pd.Series(s,index=idx).shift(shift).fillna(False).astype(bool).values
    ok2=sh(ok)&~np.isnan(long_net.values)
    return pd.DataFrame({'uncond':np.where(ok2,long_net,np.nan),'buy':np.where(ok2&sh(buy),long_net,np.nan),
        'sell':np.where(ok2&sh(sell),short_net,np.nan)},index=idx), d
def st(x):
    x=x.dropna()
    if len(x)<2: return (len(x),np.nan,np.nan,np.nan)
    return len(x),x.mean(),x.mean()/(x.std()/np.sqrt(len(x))),(x>0).mean()*100
S={'TRAIN':('2000','2012-12-31'),'TEST':('2013','2026-12-03'),'T13-19':('2013','2019-12-31'),'T20-26':('2020','2026-12-03'),'ALL':('2000','2026-12-03')}
for shift in (0,1):
    t,d=run('SPX',shift); print('SPX shift',shift)
    for k,(a,b) in S.items():
        s=t.loc[a:b]; print(k,*[ '%s n=%d m=%.2f t=%.2f h=%.1f'%((c,)+st(s[c])) for c in s])
gaps=pd.Series(d.index).diff().dt.days; print('gaps>4d',(gaps>4).sum(),'max',gaps.max(),'dupes handled; rows',len(d))
for m in ['NDX','DJI','RUT','DAX','FTSE','CAC','N225']:
    for shift in (0,1):
        t,_=run(m,shift); a=st(t.uncond); b=st(t.buy); s=st(t.sell)
        print(m,shift,'uncond %.2f buy n=%d %.2f diff %.2f | sell n=%d %.2f'%(a[1],b[0],b[1],b[1]-a[1],s[0],s[1]))
