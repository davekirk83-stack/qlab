import numpy as np, pandas as pd, itertools
from lib497 import *
coins = {s: Coin(s) for s in MAIN}
print('OWNER: RUN 1960 trades 28% win +0.41R gross +0.26R net; to2023 +385 / 2024-26 +121; t 1.9; BTC +0.26 ETH +0.31 SOL +0.11 XRP +0.35')
print('OWNER: 2:1  2418 trades 30.3% hit +0.07 gross -0.05 net\n')
print('--- reading variants (pooled 4 coins) ---')
for var, newonly, armc in itertools.product(['from1', 'skipday', 'cross'], [0, 1], [0, 1]):
    ts = []; t2 = []
    for s, C in coins.items():
        b, st, rp, _ = C.pivot_stops(C.first_close_above(C.R1, var))
        ts.append(C.sim(b, st, mode=0, newonly=newonly, arm_close=armc))
        if newonly == 0 and armc == 0: t2.append(C.sim(b, st, mode=1))
    print(line(f'RUN {var} newonly={newonly} armclose={armc}', pd.concat(ts)))
    if t2:
        t = pd.concat(t2); print(line(f'2:1 {var}', t), f' target hit={(t.etype==1).mean()*100:.1f}%')

print('\n--- BASELINE reading: first bar (not bar 0) closing above R1; trail armed when a HIGH reaches +1R; any latest known 4h swing low ---')
ts = []
for s, C in coins.items():
    b, st, rp, below = C.pivot_stops(C.first_close_above(C.R1))
    t = C.sim(b, st); ts.append(t)
    print(line(s, t), f' signals={len(b)} stop=P in {below.mean()*100:.0f}%')
T = pd.concat(ts); print(line('POOLED', T)); T.to_csv('trades_RUN.csv', index=False)
print('exit types: stop %.1f%%, time %.1f%%, data end %.1f%%; median bars held %d, mean %.0f' % ((T.etype==0).mean()*100, (T.etype==2).mean()*100, (T.etype==3).mean()*100, T.bars.median(), T.bars.mean()))
print('\nby year (pooled):')
for y, g in T.groupby(T.et.dt.year): print(f'  {y} n={len(g):4d} win={(g.Rn>0).mean()*100:4.1f}% gross={g.Rg.mean():+.3f} net={g.Rn.mean():+.3f} tot={g.Rn.sum():+7.1f}R')
print('\nby coin x year total net R:'); print(T.pivot_table(index=T.et.dt.year, columns='sym', values='Rn', aggfunc='sum').round(1).to_string())
print('\n2:1 target variants (pooled):')
for mb, tc in [(2880, 0), (2880, 1), (96, 0), (672, 0)]:
    t = pd.concat([C.sim(*C.pivot_stops(C.first_close_above(C.R1))[:2], mode=1, maxbars=mb, tgt_cost=tc) for C in coins.values()])
    print(line(f'2:1 maxbars={mb} tgtcost={tc}', t), f' hit={(t.etype==1).mean()*100:.1f}%')
