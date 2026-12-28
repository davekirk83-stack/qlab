import pandas as pd, numpy as np
R='/home/claude/qlab/'
def load(s):
    p=pd.read_csv(R+f'data_binance/daily/{s}_1d.csv.gz',parse_dates=['t']).set_index('t')
    o=pd.read_csv(R+f'data_long/metrics/{s}_daily_oi.csv',parse_dates=['date']).set_index('date')
    oi=o['last_sum_open_interest'].astype(float).where(o['n']>=250)
    idx=pd.date_range(min(p.index[0],oi.index[0]),max(p.index[-1],oi.index[-1]))
    oi=oi.reindex(idx); p=p.reindex(idx)
    d=oi/oi.shift(1)-1
    m=d.shift(1).rolling(90,min_periods=70).mean(); sd=d.shift(1).rolling(90,min_periods=70).std()
    z=(d-m)/sd
    return p,z
def trades(s,rule,H=7):
    p,z=load(s); r=p.close/p.open-1
    out=[];last=None
    for t in z.index[z>=2.0]:
        rt=r[t]
        if np.isnan(rt): continue
        if rule=='R1' or rule=='C1': ok=rt>0
        else: ok=rt<0
        if not ok: continue
        sign={'R1':-1,'R2':1,'C1':1,'C2':-1}[rule]
        e=t+pd.Timedelta(days=1); x=t+pd.Timedelta(days=H)
        if x>p.index[-1]: continue
        if last is not None and e<=last: continue
        w=p.loc[e:x]
        if len(w)!=H or w[['open','close']].isna().any().any(): continue
        g=sign*(w.close.iloc[-1]/w.open.iloc[0]-1)*1e4
        out.append((s,e,g,g-20-3.5*H)); last=x
    return pd.DataFrame(out,columns=['s','e','g','n'])
TR=('2020-10-01','2023-06-30');TE=('2023-07-01','2026-12-31');H1=('2023-07-01','2024-12-31');H2=('2025-01-01','2026-12-31')
def sl(d,a): return d[(d.e>=a[0])&(d.e<=a[1])]
def rep(d,name):
    print(name,end=' ')
    for lab,a in [('TR',TR),('TE',TE),('H1',H1),('H2',H2)]:
        x=sl(d,a); print(f"{lab} n{len(x)} net{x.n.mean():.1f} gr{x.g.mean():.1f} hit{(x.n>0).mean():.2f} |",end=' ')
    x=sl(d,TE); 
    if len(x)>1: print('t',round(x.n.mean()/(x.n.std()/np.sqrt(len(x))),2),end='')
    print()
print('BTC');
for r in ['R1','R2']: rep(trades('BTCUSDT',r),r)
p,_=load('BTCUSDT')
for r,sg in [('R1',-1),('R2',1)]:
    g=sg*(p.close.shift(-6)/p.open-1)*1e4  # entry day open, exit close 6 days later = 7 days
    for lab,a in [('TR',TR),('TE',TE)]:
        print(r,'allhold',lab,round(g[a[0]:a[1]].mean(),1))
coins='ETHUSDT SOLUSDT BNBUSDT XRPUSDT DOGEUSDT LINKUSDT ADAUSDT LTCUSDT AVAXUSDT'.split()
for r in ['R1','R2','C1','C2']:
    d=pd.concat([trades(c,r) for c in coins]); rep(d,'POOL '+r)
    pos=sum(sl(d[d.s==c],TE).n.mean()>0 for c in coins); print(' coins pos TE',pos)
    if r=='C1':
        x=sl(d,TE).copy(); x['wk']=x.e.dt.strftime('%G-%V'); m=x.n.mean()
        cs=x.groupby('wk').apply(lambda y:(y.n-m).sum()); print(' wk-cluster t',m*len(x)/np.sqrt((cs**2).sum()),'clusters',len(cs))
b=trades('BTCUSDT','C1');x=sl(b,TE);print('BTC C1 TE n',len(x),'tot',x.n.sum(),'top3',x.n.nlargest(3).tolist(),x.n.nlargest(3).sum()/x.n.sum())
# overlap
B={}
for c in ['BTCUSDT']+coins:
    p,z=load(c); B[c]=set(z.index[z>=2.0])
from collections import Counter
cnt=Counter(d for v in B.values() for d in v)
tot=sum(cnt.values()); print('build days total',tot,'unique',len(cnt),'days with>=3 coins',sum(1 for v in cnt.values() if v>=3),'share of builds on such days',sum(v for v in cnt.values() if v>=3)/tot)
# mean pairwise jaccard-ish: for each coin share of its build days shared with >=1 other
for c,v in B.items(): print(c,len(v),round(np.mean([cnt[d]>1 for d in v]),2),end='; ')
