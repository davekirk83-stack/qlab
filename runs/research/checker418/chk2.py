import numpy as np, pandas as pd
from chk import *
P=prep(load('XAUUSD',True)); S=50.0
n=len(P['h']); h,l,c,d,ts=P['h'],P['l'],P['c'],P['d'],P['ts']
def trade(i,L,dr,b,slip=0.325):
    e=min(n-1,i+1440)
    if i+1>n-1: return None
    entry=L+dr*slip
    tgt=L+dr*b; stp=L-dr*b
    end=e
    for_gap=np.nonzero(d[i+2:e+1]>60)[0]
    if len(for_gap): end=i+2+for_gap[0]-1   # last bar before gap
    hh=h[i+1:end+1]; ll=l[i+1:end+1]
    if dr==1: st=ll<=stp; tg=hh>=tgt
    else: st=hh>=stp; tg=ll<=tgt
    if (st|tg).any():
        j=int(np.argmax(st|tg)); ex=stp if st[j] else tgt
    else:
        if end==i: return None
        ex=c[end]
    return dr*(ex-entry)
for K in (1.0,0.5):
    rows=[]
    for off in OFFS:
        for i,L,dr in events(P,S,K,off):
            b=K*P['hrange'][i]; r=trade(i,L,dr,b)
            if r is None: continue
            rows.append((off==0,ts[i]//1440,ts[i]//1440>=pd.Timestamp('2023-01-01').value//6e10//1440,r))
    df=pd.DataFrame(rows,columns=['round','day','late','g'])
    for sp in (0.65,0.0):
        print('K',K,'spread charged',sp)
        for lab,rd in (('ROUND',True),('PLACEBO',False)):
            for hl,m in (('2020-22',~df.late),('2023-26',df.late),('all',df.late|~df.late)):
                q=df[(df['round']==rd)&m]; x=q.g-sp
                mm,t=tstat(x,q.day); print(f'  {lab} {hl}: n={len(q)} mean={mm:+.3f} t={t:+.2f}')
