import sys; sys.path.insert(0, '/home/claude/qlab/runs/research/checker500')
from lib500 import *
for p in FX5 + FX10:
    d = load_fx(p); r = d.close.pct_change().abs(); n = d.groupby(d.index.normalize()).size()
    dl = d.resample('1D').agg(dict(high='max', low='min', close='last')).dropna(); adr = ((dl.high - dl.low) / dl.close)
    yrs = d.groupby(d.index.year).size()
    print(f"{p} {d.index[0]} .. {d.index[-1]} bars {len(d)} | days {len(n)} median bars/day {n.median():.0f}, days<80 bars {(n < 80).sum()} | max 15m move {r.max():.2%} at {r.idxmax()} | median daily range {adr.median():.2%} | first/last close {d.close.iloc[0]:.5g}/{d.close.iloc[-1]:.5g} | by dow {d.groupby(d.index.dayofweek).size().to_dict()}")
    print('   bars by year', yrs.to_dict())
