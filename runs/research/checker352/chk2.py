import pandas as pd, numpy as np, pickle, warnings
warnings.filterwarnings('ignore')
from ck import *
pd.set_option('display.width',250)
m=load_1m(); D1=load_true(); mm=m.set_index('ts')
a=mm.resample('5min').agg({'open':'first','high':'max','low':'min','close':'last'}).dropna()
y=D1.set_index('ts')[['open','high','low','close','vol']].join(a,rsuffix='_m',how='left'); y['basis']=y.close-y.close_m
for t0,t1 in [('2026-06-18 23:40','2026-06-19 00:15'),('2026-09-20 21:50','2026-09-20 22:20'),('2026-06-09 16:25','2026-06-09 16:50'),('2026-05-28 14:00','2026-05-28 14:25'),('2026-04-21 19:55','2026-04-21 20:20'),('2026-06-17 17:50','2026-06-17 18:40')]:
    print(y.loc[t0:t1].round(1).to_string())
# daily median basis around rolls
b=y.basis.resample('D').median().dropna()
print(b['2026-06-05':'2026-06-25'].round(1).to_string()); print(b['2026-09-10':'2026-09-25'].round(1).to_string())
# volume by day around roll
print(y.vol.resample('D').sum()['2026-06-08':'2026-06-24'].to_string())
out=pickle.load(open('trades.pkl','rb'))
for k in ['1','2']:
    t=out[k]
    for d in ['2026-06-19','2026-09-20','2026-06-09','2026-05-28','2026-04-21','2026-06-17','2026-06-18']:
        s=t[(t.sig>=pd.Timestamp(d))&(t.sig<pd.Timestamp(d)+pd.Timedelta(days=1))]
        print(k,d,len(s),s.pts.sum().round(1))
    print(t[(t.sig>=pd.Timestamp('2026-06-18 22:00'))&(t.sig<pd.Timestamp('2026-06-19 03:00'))].to_string())
    print(t[(t.sig>=pd.Timestamp('2026-09-20 21:00'))&(t.sig<pd.Timestamp('2026-09-21 03:00'))].to_string())
