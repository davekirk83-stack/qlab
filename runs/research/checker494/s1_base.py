import sys, time
sys.path.insert(0, '/home/claude/qlab/runs/research/checker494')
from lib import *
pd.set_option('display.width', 250); pd.set_option('display.max_columns', 30)
t0 = time.time()
d = load15()
print('bars', len(d), d.index[0], d.index[-1])
res = {}
for e in ['E1', 'E2']:
    for shm in ['latest', 'above', 'inpb']:
        t = run(d, entry=e, sh_mode=shm)
        res[(e, shm)] = t
        print(line(f'BTC {e} 2R sh_mode={shm}', summ(t)), t.attrs)
print('time', time.time() - t0)

# diagnostics on the plain reading
for e in ['E1', 'E2']:
    t = res[(e, 'latest')]
    old = t.sh_idx < t.pb_start
    degenerate = t.level <= t.pb_low
    print(f'\n{e}: swing high formed BEFORE pullback start: {old.mean()*100:.0f}% of trades; '
          f'level at/below the pullback low: {degenerate.mean()*100:.1f}%')
    for nm, m in [('lower high inside pullback', ~old), ('old high (before pullback)', old)]:
        s = t[m]
        print(f'   {nm:<30} n={len(s)} win={(s.etype==1).mean()*100:.1f}% Rg={s.Rg.mean():+.3f} Rn={s.Rn.mean():+.3f}')
    print('   risk% quartiles', t.riskpct.quantile([.1, .25, .5, .75, .9]).round(4).tolist())
    print('   exit types (0 stop,1 target,2 time):', t.etype.value_counts().to_dict(),
          ' stopped on the entry bar:', int(((t.ej == t.xj) & (t.etype == 0)).sum()))
    print('   bars signal->entry median', (t.ej - t.sig).median(), ' bars held median', (t.xj - t.ej).median())
    print('   by year net R:', t.groupby(t.et.dt.year).Rn.agg(['count', 'sum', 'mean']).round(2).to_dict('index'))

# E2 with target allowed on the fill bar when it closes beyond target (optimistic bound)
t = run(d, entry='E2', fillbar_target=True)
print(line('\nBTC E2 2R, fill-bar target allowed', summ(t)))

# 10 example trades, evenly spaced through the E2 list, with all prices
t = res[('E2', 'latest')]
T = d.index
ex = t.iloc[np.linspace(5, len(t) - 6, 10).astype(int)]
print('\n10 EXAMPLE TRADES (E2, 2R target). Times are UTC bar OPEN times; a bar closes 15 min later.')
for _, r in ex.iterrows():
    sh_i = int(r.sh_idx); pb = int(r.pb_start); sg = int(r.sig)
    print(f"pullback starts {T[pb]} (low breaks prior swing low) | pullback low {r.pb_low:.2f} | "
          f"swing high used: bar {T[sh_i]} high {r.level:.2f} ({'inside pullback' if sh_i>=pb else 'BEFORE pullback'}) | "
          f"confirm bar {T[sg]} close {d.close.values[sg]:.2f} | bid filled {r.et} at {r.entry:.2f} | stop {r.stop:.2f} "
          f"risk {r.riskpct*100:.2f}% | target {r.tgt:.2f} | exit {r.xt} at {r['exit']:.2f} "
          f"{['STOP','TARGET','TIME'][int(r.etype)]} | R gross {r.Rg:+.2f} net {r.Rn:+.2f}")
t.to_csv('/home/claude/qlab/runs/research/checker494/trades_E2_2R.csv', index=False)
res[('E1', 'latest')].to_csv('/home/claude/qlab/runs/research/checker494/trades_E1_2R.csv', index=False)
print('time', time.time() - t0)
