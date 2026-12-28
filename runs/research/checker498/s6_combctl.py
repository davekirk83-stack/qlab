"""Random control for the COMBINED all-levers book: per coin, as many random bars a year as the real book had orders,
TREND and BIAS true at the bar, stop size drawn from that coin-year's real stops, same entry mechanics, same exit, one at a time."""
import sys, numpy as np, pandas as pd, warnings
warnings.filterwarnings('ignore')
sys.path.insert(0, '/home/claude/qlab/runs/research/checker498')
from lib498 import *
from lib498 import sim
NP = int(sys.argv[1]); rng = np.random.default_rng(6)
C = {s: Coin(s) for s in ALL}; FULL = dict(trend=True, bias=True, wide=True)
def raw(c, b, lim, st, emode):
    out = np.zeros((max(len(b), 1), 11))
    n = sim(c.o, c.h, c.l, c.c, c.TL, np.ascontiguousarray(b, np.int64), np.ascontiguousarray(lim), np.ascontiguousarray(st), emode, 0.0, 4,
            0.0 if emode == 2 else COST, COST, 2880, 1, 0.0, 1.0, out)
    r = out[:n]; return r[r[:, 6] == 1]
def agg(c, r):
    y = c.year[r[:, 0].astype(np.int64)]
    return np.array([len(r), r[:, 7].sum(), (y >= 2024).sum(), r[y >= 2024, 7].sum()] + [r[y == k, 7].sum() for k in range(2020, 2027)])
for emode, nm in [(2, 'owner mechanics (touch, free entry)'), (1, 'market at next open, 0.14% each way')]:
    real = {}; res = {s: np.zeros((NP, 11)) for s in ALL}
    for s in ALL:
        c = C[s]; rows = []
        for pr, su in enumerate(['PDH', 'R1', 'RET']):
            b, lim, st, rp = c.orders(su, **FULL); rows.append(pd.DataFrame(dict(b=b, lim=lim, st=st, rp=rp, pr=pr)))
        o = pd.concat(rows).sort_values(['b', 'pr']).drop_duplicates('b')
        rr = raw(c, o.b.values, o.lim.values, o.st.values, emode); real[s] = agg(c, rr)
        # the control gets as many ORDERS as the real book had TRADES (one-at-a-time makes most extra real orders void)
        tb = rr[:, 0].astype(np.int64); ty = c.year[tb]; trp = (rr[:, 3] - rr[:, 4]) / rr[:, 3]
        el = c.ok[c.dayid] & (np.arange(c.N) >= c.first_ok) & (c.pos >= 1) & c.trend[c.dayid] & c.bias & (np.arange(c.N) < c.N - 10)
        pools = {y: np.flatnonzero(el & (c.year == y)) for y in np.unique(ty)}
        for p in range(NP):
            bb = []; rs = []
            for y, pool in pools.items():
                n = int((ty == y).sum()) 
                if len(pool) == 0: continue
                ch = rng.choice(pool, size=min(int(n * 1.25), len(pool)), replace=False); ch = ch[np.unique(c.dayid[ch], return_index=True)[1]]
                bb.append(ch); rs.append(rng.choice(trp[ty == y], size=len(ch)))
            bb = np.concatenate(bb); rs = np.concatenate(rs); k = np.argsort(bb); bb = bb[k]; rs = rs[k]
            E = c.c[bb]; res[s][p] = agg(c, raw(c, bb, E, E - rs * np.abs(E), emode))
    print(f'\n=== combined book vs random filtered longs: {nm}; {NP} portfolios ===')
    for gn, syms in [('main 4', MAIN), ('unseen 6', UNSEEN), ('ten', ALL)]:
        R = sum(real[s] for s in syms); X = sum(res[s] for s in syms); m = X[:, 1] / X[:, 0]; m2 = X[:, 3] / X[:, 2]
        print(f'  {gn:<9} REAL n={int(R[0])} net {R[1]/R[0]:+.3f}R tot {R[1]:+.0f}R | control n~{X[:,0].mean():.0f} avg {m.mean():+.3f}R (5-95% {np.percentile(m,5):+.3f}..{np.percentile(m,95):+.3f}) tot {X[:,1].mean():+.0f}R; real pctile on R/trade {(m < R[1]/R[0]).mean()*100:.1f}, on total {(X[:,1] < R[1]).mean()*100:.1f}')
        print(f'            2024-26 REAL n={int(R[2])} net {R[3]/R[2]:+.3f}R tot {R[3]:+.0f}R | control avg {m2.mean():+.3f}R ({np.percentile(m2,5):+.3f}..{np.percentile(m2,95):+.3f}) tot {X[:,3].mean():+.0f}R; real pctile {(m2 < R[3]/R[2]).mean()*100:.1f}, on total {(X[:,3] < R[3]).mean()*100:.1f}')
        print('            by year real total / control total: ' + ' | '.join(f'{2020+k} {R[4+k]:+.0f}/{X[:,4+k].mean():+.0f}' for k in range(7)))
