import pandas as pd,numpy as np
d=pd.read_excel('/home/claude/qlab/data_macro/finra_margin_statistics.xlsx')
d.columns=['ym','debit','fcc','fcm']
print('dups',d.ym.duplicated().sum(),'n',len(d))
d['p']=pd.PeriodIndex(d.ym,freq='M');d=d.sort_values('p').reset_index(drop=True)
print('gaps',(d.p.diff().dropna().apply(lambda x:x.n)!=1).sum(), d.p.min(),d.p.max())
print(d.debit.describe()); print('mom outliers',d.debit.pct_change().abs().sort_values().tail(4).values)
d['c3']=d.debit/d.debit.shift(3)-1
s=pd.read_csv('/home/claude/qlab/data_daily/SPX.csv',index_col=0)
s.index=pd.to_datetime(s.index.astype(str).str[:10]);c=s.close
print('spx dups',s.index.duplicated().sum(),'nan',c.isna().sum(),'maxabs ret',np.log(c).diff().abs().max())
g=c.index.to_series().diff().dt.days;print('gaps>5d',g[g>5].to_dict())
ev=[];last=None
for i,r in d.iterrows():
    if r.c3<=-0.10 and (last is None or (r.p-last).n>6): ev.append(r.p);last=r.p
print('events',[(str(e),round(float(d.loc[d.p==e,'c3'].iloc[0])*100,1)) for e in ev])
print('all c3<=-10%:',[str(x) for x in d[d.c3<=-.1].p])
idx=c.index;lc=np.log(c.values);H=126;cost=5e-4
ent=[]
for e in ev:
    m=e+1;days=idx[(idx.year==m.year)&(idx.month==m.month)]
    if len(days)==0: print('no spx',m);continue
    i=idx.get_loc(days[-1])
    if i+H>=len(idx): print('skip',m);continue
    ent.append((idx[i],i,lc[i+H]-lc[i]-cost))
tr=[x for x in ent]
for x in ent:print(x[0].date(),round(x[2]*1e4,1))
def st(v):
    v=np.array(v);n=len(v)
    if n==0:return 'n=0'
    t=v.mean()/(v.std(ddof=1)/np.sqrt(n)) if n>1 else np.nan
    return f'n={n} mean={v.mean()*1e4:.0f}bp hit={np.mean(v>0):.2f} worst={v.min()*1e4:.0f}bp t={t:.2f}'
n=len(idx);allr=np.full(n,np.nan);allr[:n-H]=lc[H:]-lc[:n-H]-cost
sp={'TRAIN':(pd.Timestamp('2000-01-01'),pd.Timestamp('2012-12-31')),'TEST':(pd.Timestamp('2013-01-01'),pd.Timestamp('2026-12-03'))}
for k,(a,b) in sp.items():
    es=[x for x in ent if a<=x[0]<=b]
    print(k,st([x[2] for x in es]))
    m=(idx>=a)&(idx<=b)&~np.isnan(allr);print(' uncond',st(allr[m])[:30], 'mean',round(allr[m].mean()*1e4,1))
    for sh in(-H,H):
        v=[allr[x[1]+sh] for x in es if 0<=x[1]+sh<n and not np.isnan(allr[x[1]+sh])]
        print(' placebo',sh,st(v))
