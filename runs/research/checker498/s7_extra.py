"""(i) maker on RANDOM bars: fill rate and what the lever is worth there; (ii) stop slippage stress on the picked versions."""
import sys, numpy as np, pandas as pd, warnings
warnings.filterwarnings('ignore')
sys.path.insert(0, '/home/claude/qlab/runs/research/checker498')
from lib498 import *
C = {s: Coin(s) for s in ALL}; rng = np.random.default_rng(7)
PICK = dict(PDH=dict(vol=True), R1=dict(), RET=dict(vol=True)); FULL = dict(trend=True, bias=True, wide=True)
print('(i) RANDOM bars, ten coins, 40 portfolios each: same number of orders per coin-year, stop sizes from the real orders')
for vn, setup, kw in [('PDH picked stops, no filter', 'PDH', dict(vol=True)), ('PDH all-levers stops, TREND+BIAS bars', 'PDH', FULL)]:
    acc = {k: [] for k in ['mkt', 'touch', 'thr5']}; fills = {k: [] for k in ['touch', 'thr5']}
    for p in range(40):
        fr = {k: [] for k in acc}
        for s in ALL:
            c = C[s]; b, lim, st, rp = c.orders(setup, **kw); yrs = c.year[b]
            el = c.ok[c.dayid] & (np.arange(c.N) >= c.first_ok) & (c.pos >= 1) & (np.arange(c.N) < c.N - 10)
            if kw.get('trend'): el &= c.trend[c.dayid] & c.bias
            bb = []; rr = []
            for y in np.unique(yrs):
                pool = np.flatnonzero(el & (c.year == y))
                if len(pool) == 0: continue
                ch = rng.choice(pool, size=min(int((yrs == y).sum()), len(pool)), replace=False); ch = ch[np.unique(c.dayid[ch], return_index=True)[1]]
                bb.append(ch); rr.append(rng.choice(rp[yrs == y], size=len(ch)))
            bb = np.concatenate(bb); rr = np.concatenate(rr); k = np.argsort(bb); bb = bb[k]; rr = rr[k]; E = c.c[bb]; S = E - rr * E
            fr['mkt'].append(c.run(bb, E, S, emode=0)); fr['touch'].append(c.run(bb, E, S, emode=2)); fr['thr5'].append(c.run(bb, E, S, emode=2, thr=0.0005))
        for k in acc:
            t = pd.concat(fr[k]); f = t[t.filled == 1]; acc[k].append(f.Rn.mean())
            if k != 'mkt': fills[k].append(len(f) / len(t))
    print(f"  {vn}: market at close {np.mean(acc['mkt']):+.3f}R | resting order, touch {np.mean(acc['touch']):+.3f}R (fill {np.mean(fills['touch'])*100:.1f}%) | through 0.05% {np.mean(acc['thr5']):+.3f}R (fill {np.mean(fills['thr5'])*100:.1f}%)"
          f"  -> 'maker' adds {np.mean(acc['touch'])-np.mean(acc['mkt']):+.3f}R on random bars too")
print('\n(ii) stop slippage stress, owner mechanics otherwise (exit cost 0.14% -> 0.19% / 0.24%), net R: main all, main 2024-26, unseen all, unseen 2024-26')
for vn, KW in [('PICKED', PICK), ('ALL-LEVERS', FULL)]:
    for setup in ['PDH', 'R1', 'RET']:
        kw = KW[setup] if vn == 'PICKED' else KW; row = []
        for cout in [0.0014, 0.0019, 0.0024]:
            v = []
            for syms in [MAIN, UNSEEN]:
                t = pd.concat([C[s].run(*C[s].orders(setup, **kw)[:3], emode=2, cout=cout) for s in syms]); f = t[t.filled == 1]
                v += [f.Rn.mean(), f[f.st >= '2024-01-01'].Rn.mean()]
            row.append(f"exit {cout*100:.2f}%: " + ' '.join(f'{x:+.2f}' for x in v))
        print(f'  {setup} {vn:<10} ' + ' | '.join(row))
