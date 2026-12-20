import pandas as pd, numpy as np, pickle
from eng import *
print('1-min bid behaviour around 17:00 New York (pips; FX3 data x100 so pip=0.01; USDJPY pip=0.01). ref = close of 16:59 NY. drop = ref - min low 17:00-17:09; rise = max high 17:00-17:09 - ref; rec = close 17:30 - ref. Control: same at 15:00 NY')
for s in ['GBPUSD','EURUSD','AUDUSD','USDJPY']:
    m=pd.read_pickle(D+f'm1_{s}.pkl'); m=m[m.index.dayofweek<4]
    ny=m.index.tz_localize('UTC').tz_convert('America/New_York')
    m=m.assign(d=ny.date,hm=ny.hour*60+ny.minute)
    for H in (17,15):
        ref=m[m.hm==H*60-1].groupby('d').close.last()
        w=m[(m.hm>=H*60)&(m.hm<H*60+10)].groupby('d').agg(lo=('low','min'),hi=('high','max'))
        c30=m[m.hm==H*60+30].groupby('d').close.last()
        x=pd.concat([ref.rename('ref'),w,c30.rename('c30')],axis=1).dropna()
        drop=(x.ref-x.lo)/0.01; rise=(x.hi-x.ref)/0.01; rec=(x.c30-x.ref)/0.01
        print(f"{s} {H}:00 NY n={len(x)} drop mean {drop.mean():.1f} med {drop.median():.1f} p90 {drop.quantile(.9):.1f} | rise mean {rise.mean():.1f} med {rise.median():.1f} p90 {rise.quantile(.9):.1f} | close17:30-ref mean {rec.mean():+.2f}")
S=pickle.load(open(D+'stress.pkl','rb'))
print('\nShare of long P&L from episodes whose first fill is in the 17:00 NY bar (spec spreads / corrected)')
for lab in ('base','basec'):
    for s in ['GBPUSD','EURUSD','AUDUSD','USDJPY']:
        d=S[lab][s]; ny=d.open.dt.tz_localize('UTC').dt.tz_convert('America/New_York'); r=(ny.dt.hour==17)&(ny.dt.minute==0)
        for sd in 'LS':
            k=d.side==sd
            print(f"{lab} {s} {sd}: in-17:00NY n={int((r&k).sum())} sum {d[r&k].res.sum():+.1f} | other n={int((~r&k).sum())} sum {d[~r&k].res.sum():+.1f}")
