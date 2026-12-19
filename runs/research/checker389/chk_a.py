import numpy as np, pandas as pd, chk_common as c
from scipy import stats
mem,C,V=c.load()
M=c.member_mask(mem,C.index,C.columns)
lr=np.log(C).diff()
idx=C.index
me=pd.Series(idx,index=idx).groupby([idx.year,idx.month]).max().values
me=[d for d in me if pd.Timestamp('2006-01-01')<=d<=pd.Timestamp('2026-10-31')]
form=[d for d in me if d<=pd.Timestamp('2026-09-30')]
# formation dates 2006-01..2026-09 ; hold to next month end (2026-10 end for last)
Cf=C.ffill()
rows=[];prevQ1=None
for i,f in enumerate(me[:-1]):
    if f>pd.Timestamp('2026-09-30'): break
    nxt=me[i+1]
    pos=idx.get_loc(f)
    if pos<252: continue
    w=lr.iloc[pos-251:pos+1]
    ok=M.loc[f]&C.loc[f].notna()
    cnt=w.notna().sum()
    el=ok&(cnt>=240)
    sd=w.loc[:,el].std()
    n=len(sd); q=max(n//5,5)
    s=sd.sort_values(kind='stable')
    Q1=list(s.index[:q]);Q5=list(s.index[-q:])
    r=(Cf.loc[nxt,sd.index]/C.loc[f,sd.index]-1)
    r=r.dropna()
    Q1s=set(Q1)
    turn=1.0 if prevQ1 is None else len(Q1s-prevQ1)/len(Q1s)
    prevQ1=Q1s
    q1=r.reindex(Q1).mean()-0.002*turn
    rows.append(dict(f=f,Q1=q1,Q5=r.reindex(Q5).mean(),UNI=r.mean(),n=n,turn=turn))
df=pd.DataFrame(rows).set_index('f')
print(len(df),df.index[0],df.index[-1],df.n.mean(),df.turn.mean())
def stat(x):
    if len(x)==0: return (np.nan,np.nan)
    eq=(1+x).cumprod(); ann=eq.iloc[-1]**(12/len(x))-1
    eq0=pd.concat([pd.Series([1.0]),eq.reset_index(drop=True)])
    dd=(eq0/eq0.cummax()-1).min()
    return ann,dd
per={'TRAIN 06-15':('2006','2015'),'TEST 16-26':('2016','2026'),'TESTa 16-20':('2016','2020'),'TESTb 21-26':('2021','2026'),'2008':('2008','2008'),'2022':('2022','2022')}
for k,(a,b) in per.items():
    s=df.loc[a:b]
    print(k,len(s),' '.join(f"{col}: ann {stat(s[col])[0]*100:6.2f}% dd {stat(s[col])[1]*100:6.1f}%" for col in ['Q1','UNI','Q5']))
t=df.loc['2016':'2026']; d=t.Q1-t.UNI
print('t Q1-UNI TEST',d.mean()/d.std(ddof=1)*np.sqrt(len(d)),d.mean()*100)
dd=df.Q1-df.UNI
ys=dd.groupby(dd.index.year).sum()
print('yrs>0',(ys>0).sum(),'of',len(ys))
# sensitivity: no-cost
for lab,sl in [('TEST',slice('2016','2026'))]:
    print('Q1 no-cost ann TEST',stat((df.Q1+0.002*df.turn).loc[sl])[0])
