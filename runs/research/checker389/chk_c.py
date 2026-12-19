import numpy as np, pandas as pd
R='/home/claude/qlab/data_daily/'
def run(name,G):
    d=pd.read_csv(R+name+'.csv',index_col=0)
    d.index=pd.to_datetime(d.index,utc=True).tz_localize(None).normalize()
    c=d.close.dropna(); c=c[~c.index.duplicated()]
    idx=c.index
    exp=set()
    for (y,m),g in pd.Series(idx,index=idx).groupby([idx.year,idx.month]):
        # third friday calendar
        first=pd.Timestamp(y,m,1); off=(4-first.weekday())%7
        tf=first+pd.Timedelta(days=off+14)
        if tf>idx[-1]: continue
        pos=idx.searchsorted(tf,side='right')-1  # tf if trading else prior
        exp.add(idx[pos])
    rows=[]
    v=c.values
    for i in range(1,len(c)):
        X=v[i-1]; K=round(X/G)*G; dr=np.sign(K-X)
        if dr==0: continue
        net=dr*(v[i]/X-1)-0.0003
        rows.append((idx[i],idx[i] in exp,net))
    return pd.DataFrame(rows,columns=['d','exp','net']).set_index('d'),len(exp)
per={'TRAIN 00-12':('2000','2012'),'TEST 13-26':('2013','2026'),'TESTa 13-19':('2013','2019'),'TESTb 20-26':('2020','2026')}
for name,G in [('SPX',50),('NDX',250),('SPX',25),('SPX',100)]:
    df,ne=run(name,G)
    print(f'--- {name} G={G} expiry days {ne}')
    for k,(a,b) in per.items():
        s=df.loc[a:b]; e=s[s.exp].net; p=s[~s.exp].net
        print(f'{k}: n={len(e)} mean={e.mean()*1e4:.1f}bp hit={(e>0).mean()*100:.1f}% t={e.mean()/(e.std(ddof=1)/np.sqrt(len(e))):.2f} | placebo n={len(p)} mean={p.mean()*1e4:.2f}bp')
