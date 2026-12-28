import time; t0 = time.time()
from lib495 import *
d = load15(); S = Setup(d)
print('bars', S.N, d.index[0], d.index[-1])
V = {}
def go(name, p, **kw):
    t = S.entry(p, **kw); V[name] = t; print(line(name, summ(t)), '' if not kw else '', flush=True); return t
print('--- fixed targets (skip fill-bar stops, as the rule text) ---')
for R in [1, 2, 3, 5, 8]:
    go(f'target {R}R (7-day limit)', mkP(mode=2, tgtR=R, use_trail=0, maxbars=672, armR=1e9))
for R in [1, 2, 3, 5, 8]:
    go(f'target {R}R (30-day limit)', mkP(mode=2, tgtR=R, use_trail=0, maxbars=2880, armR=1e9))
print('--- claimed exits ---')
t = go('TRAIL4H', mkP()); print('   counts', t.attrs)
go('TRAIL4H only swing lows new after 1R', mkP(newonly=1))
t2 = go('TRAIL4H fill-bar stops COUNTED as losses', mkP(), skip_fillstop=False)
go('BE+RUN', mkP(be=1))
go('BE+RUN new-only', mkP(be=1, newonly=1))
go('TIME7', mkP(use_trail=0, maxbars=672, armR=1e9))
go('TRAIL15 (arm 1R)', mkP(), trail=('15m', 5))
go('TRAIL15 (immediate)', mkP(armR=0), trail=('15m', 5))
go('THIRDS', mkP(mode=3, be=1))
print('--- bias ---')
go('TRAIL4H no clear bias', mkP(), bias='none')
go('TRAIL4H against bias (bear)', mkP(), bias='bear')
go('TRAIL4H no bias filter', mkP(), bias='all')
# best point before exit, with a plain fixed stop held 30 days (no trail) = how far it runs before the ORIGINAL stop
m = go('fixed stop only, 30d (for run length)', mkP(use_trail=0, armR=1e9))
x = m.mfeR
print(f'   best point before the stop/30d: median {x.median():.2f}R mean {x.mean():.2f}R; reach 1R {100*(x>=1).mean():.0f}% 2R {100*(x>=2).mean():.0f}% 3R {100*(x>=3).mean():.0f}% '
      f'5R {100*(x>=5).mean():.0f}% 8R {100*(x>=8).mean():.0f}% (coin flip 11%) 20R {100*(x>=20).mean():.1f}% (coin flip 4.8%)')
t = V['TRAIL4H']
print('exit types TRAIL4H (0 stop,2 time,3 end of data):', t.etype.value_counts().to_dict(), 'median bars held', t.bars.median(), 'mean', t.bars.mean())
print('risk% quantiles', t.riskpct.quantile([.1, .25, .5, .75, .9]).round(4).tolist())
print('top 10 trades:'); print(t.nlargest(10, 'Rn')[['et', 'xt', 'entry', 'stop', 'riskpct', 'Rn', 'pct', 'bars']].to_string())
t.to_csv(HERE + 'trades_TRAIL4H.csv', index=False); t2.to_csv(HERE + 'trades_TRAIL4H_fillstops_counted.csv', index=False)
print('--- other coins, TRAIL4H with the bias ---')
pool = [t.assign(sym='BTC')]
for sym in ['ETHUSDT', 'SOLUSDT', 'XRPUSDT', 'LINKUSDT']:
    Sx = Setup(load15(sym)); tx = Sx.entry(mkP()); print(line(sym, summ(tx)), flush=True); pool.append(tx.assign(sym=sym[:-4]))
    tx.to_csv(HERE + f'trades_TRAIL4H_{sym}.csv', index=False)
pp = pd.concat(pool).sort_values('et'); print(line('POOLED 5 coins', summ(pp))); print(line('POOLED 4 alts', summ(pp[pp.sym != 'BTC'])))
print('time', time.time() - t0)
