import pandas as pd, numpy as np
H=3600*1000; D='/home/claude/qlab/data_binance/'
def pct(prev,x,mode):
    if mode=='le': return (prev<=x).mean()
    return ((prev<x).sum()+0.5*(prev==x).sum())/len(prev)
def run(sym,mode='le'):
    b=pd.read_csv(D+sym+'_5m.csv.gz'); f=pd.read_csv(D+sym+'_fund.csv.gz')
    b['t']=b.t.astype('int64'); f['t']=(f.t.astype('int64')+4*H)//(8*H)*(8*H)
    gaps=(b.t.diff().dropna()!=300000).sum(); fg=(f.t.diff().dropna()!=8*H).sum()
    print(sym,'dup5m',b.t.duplicated().sum(),'dupF',f.t.duplicated().sum(),'5m gaps',gaps,'fund gaps',fg,'fund 8h misalign',(f.t%(8*H)!=0).sum())
    c=b.set_index('t').c; fs=f.set_index('t').f
    P=lambda T: c.get(T-300000,np.nan)
    ts=fs.index.values
    r3=fs.rolling(3).mean()
    rows=[]
    # DAY
    r3v=r3.values; idx={t:i for i,t in enumerate(ts)}
    for T in ts:
        if T%(24*H)!=0: continue
        i=idx[T]
        if i<1 or (T-8*H) not in idx: continue
        j=idx[T-8*H]
        if j<2: continue
        prev=r3v[max(0,j-1095):j]; prev=prev[~np.isnan(prev)]
        if len(prev)<360: continue
        p=pct(prev,r3v[j],mode)
        d=1 if p<=.1 else -1 if p>=.9 else 0
        T1=T+24*H; fl=[fs.get(T+k*8*H,np.nan) for k in range(3)]
        p0,p1=P(T),P(T1)
        ret=(p1/p0-1)*1e4-sum(fl)*1e4  # long incl funding
        rows.append(dict(sym=sym,kind='DAY',T=T,d=d,long=ret,bp=d*ret if d else np.nan))
        # note: d*((p1/p0-1)-sum f) = formula in spec
    # PRE
    for T in ts:
        if (T-8*H) not in idx: continue
        j=idx[T-8*H]
        prev=fs.values[max(0,j-270):j]
        if len(prev)<90: continue
        p=pct(prev,fs.values[j],mode)
        d=-1 if p>=.9 else 1 if p<=.1 else 0
        if not d: continue
        a,bb=P(T-1800000),P(T)
        rows.append(dict(sym=sym,kind='PRE',T=T,d=d,bp=d*(bb/a-1)*1e4))
    return pd.DataFrame(rows)
def rep(df):
    df=df.copy(); df['dt']=pd.to_datetime(df['T'],unit='ms'); y=df.dt.dt.year
    per={'2020-23':y<=2023,'2024-Nov26':y>=2024}
    for mode_name,sub in [('DAY',df[df.kind=='DAY']),('PRE',df[df.kind=='PRE'])]:
        for pn,m in per.items():
            s=sub[m.reindex(sub.index)]
            for sy in ['BTCUSDT','ETHUSDT','POOL']:
                q=s if sy=='POOL' else s[s.sym==sy]
                if mode_name=='DAY':
                    out=[f'{mode_name} {pn} {sy}:']
                    a=q[q.d!=0]
                    out.append(f'all n{len(a)} mean{a.bp.mean():.1f} hit{(a.bp>0).mean():.2f}')
                    for nm,dd in [('LOW',1),('HIGH',-1)]:
                        l=q[q.d==dd]; out.append(f'{nm} n{len(l)} mean{l.bp.mean():.1f} hit{(l.bp>0).mean():.2f}')
                    out.append(f'uncond long24h n{len(q)} mean{q.long.mean():.1f}')
                    print(' | '.join(out))
                else:
                    print(f'PRE {pn} {sy}: n{len(q)} mean{q.bp.mean():.2f} hit{(q.bp>0).mean():.3f}')
    low=df[(df.kind=='DAY')&(df.d==1)]
    print(low.groupby(['sym',low.dt.dt.year]).bp.agg(['count','mean']).round(1).unstack(0))
    print(low.groupby(low.dt.dt.year).bp.agg(['count','mean']).round(1).T)
for mode in ['le','mid']:
    print('=== pct mode',mode)
    df=pd.concat([run(s,mode) for s in ['BTCUSDT','ETHUSDT']],ignore_index=True)
    rep(df)
