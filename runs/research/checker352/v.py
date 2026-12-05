import pandas as pd, numpy as np, warnings
warnings.filterwarnings('ignore')
from ck import *
m=load_1m(); D1=load_true()
months=lambda a,b:[p.strftime('%Y_%m') for p in pd.period_range(a,b,freq='M')]
D3=load_old(months('2023-12','2025-12')); D4=load_old(months('2020-01','2024-01'))
C={'1':(D1,True,None,None,'2026-04-01','2026-11-20'),'2':(D1,False,None,None,'2026-04-01','2026-11-20'),
   '3':(D3,False,'2024-01-01','2025-12-01','2024-01-01','2025-11-30'),'4':(D4,False,'2020-01-01','2024-01-01','2020-01-01','2023-12-31')}
def go(k,label,**kw):
    D,ud,cf,ct,s,e=C[k]
    t,b,info=run(D,m,ud,count_from=cf,count_to=ct,**kw)
    return rep(t,'CASE %s %s'%(k,label),s,e,full=False)
for k in '1234':
    t=go(k,'base')
    miss=(t.mins+1-t.nbars)
    print('  trades with >=1 missing 1m bar during life:',(miss>0).sum(),' with >=5 missing:',(miss>=5).sum(),' gross pts of those(>=5):',t[miss>=5].pts.sum().round(1))
    go(k,'float32 indicators',f32=True)
    go(k,'bar-direction ordering (up-minute O-L-H-C, down-minute O-H-L-C)',mode='dir')
    go(k,'skip signals whose first 1m bar is >5 min late',maxdelay=5)
ex=[(np.datetime64('2026-06-12T00:00'),np.datetime64('2026-06-23T00:00')),(np.datetime64('2026-09-11T00:00'),np.datetime64('2026-09-23T00:00'))]
for k in '12':
    go(k,'excluding signals 12-22 Jun and 11-22 Sep 2026 (roll windows)',excl=ex)
    t=go(k,'base'); 
    for a,b in ex:
        s=t[(t.sig>=a)&(t.sig<b)]; print('   in window',a,b,'n',len(s),'gross',s.pts.sum().round(1),'net',s.net.sum().round(1))
# case 3: with costs doubled and fav first
D,ud,cf,ct,s,e=C['3']
t,b,info=run(D,m,ud,count_from=cf,count_to=ct,fav_first=True); rep(t,'CASE 3 fav-first, costs doubled',s,e,costmult=2.0,full=False)
# signal counts
for k in '1234':
    D,ud,cf,ct,s,e=C[k]; L,S,atr,info=signals(D,ud); L2,S2,_,_=signals(D,ud,True)
    print(k,'filtered setups long',L.sum(),'short',S.sum(),' float32 diff',(L!=L2).sum()+(S!=S2).sum(),' median ATR20',np.median(atr).round(2),' median target pts',np.median(atr*40).round(0))
