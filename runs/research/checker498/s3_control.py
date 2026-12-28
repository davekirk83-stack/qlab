"""Drift control: random long entries, same filters, same maker mechanics, same stop sizes (same coin & year), same exit.
usage: s3_control.py long|short NPORT"""
import sys, time, numpy as np, pandas as pd
sys.path.insert(0, '/home/claude/qlab/runs/research/checker498')
from lib498 import *
from lib498 import sim
side = sys.argv[1]; NP = int(sys.argv[2]); t0 = time.time()
C = {s: Coin(s, short=(side == 'short')) for s in ALL}
PICK = dict(PDH=dict(vol=True), R1=dict(), RET=dict(vol=True))
FULL = dict(trend=True, bias=True, wide=True)
rng = np.random.default_rng(498)
def raw(c, b, lim, st, emode=2):
    out = np.zeros((max(len(b), 1), 11))
    n = sim(c.o, c.h, c.l, c.c, c.TL, np.ascontiguousarray(b, np.int64), np.ascontiguousarray(lim), np.ascontiguousarray(st), emode, 0.0, 4,
            0.0 if emode == 2 else COST, COST, 2880, 1, 0.0, 1.0, out)
    r = out[:n]; return r[r[:, 6] == 1]
def agg(c, r):
    y = c.year[r[:, 0].astype(np.int64)] >= 2024
    return np.array([len(r), r[:, 7].sum(), y.sum(), r[y, 7].sum()])
def pct(x, v): return (x < v).mean() * 100
print(f'SIDE {side}   portfolios {NP}   (percentile = share of random portfolios the real result beats; net R per filled trade)')
for vn, KW in [('PICKED', PICK), ('ALL-LEVERS', FULL)]:
    for setup in ['PDH', 'R1', 'RET']:
        kw = KW[setup] if vn == 'PICKED' else KW
        ctrls = ['same filters, same year'] + (['+VOL>=1.5 on the random bar'] if kw.get('vol') else []) + ['SAME DAYS as the signals (biased)']
        real = {}; res = {k: {s: np.zeros((NP, 4)) for s in ALL} for k in ctrls}
        for s in ALL:
            c = C[s]; b, lim, st, rp = c.orders(setup, **kw); real[s] = agg(c, raw(c, b, lim, st))
            base = c.ok[c.dayid] & (np.arange(c.N) >= c.first_ok) & (c.pos >= 1) & (np.arange(c.N) < c.N - 10)
            if kw.get('trend'): base &= c.trend[c.dayid]
            if kw.get('bias'): base &= c.bias
            yrs = c.year[b]
            for k in ctrls:
                if k.startswith('+VOL'): el = base & (c.volr >= 1.5)
                elif k.startswith('SAME'):
                    dm = np.zeros(c.nd, bool); dm[c.dayid[b]] = True; el = c.ok[c.dayid] & dm[c.dayid] & (c.pos >= 1)
                else: el = base
                pools = {y: np.flatnonzero(el & (c.year == y)) for y in np.unique(yrs)}
                rps = {y: rp[yrs == y] for y in np.unique(yrs)}
                for p in range(NP):
                    bb = []; rr = []
                    for y in pools:
                        n = int((yrs == y).sum()); pool = pools[y]
                        if len(pool) == 0: continue
                        ch = rng.choice(pool, size=min(n, len(pool)), replace=False)
                        # one per day
                        ch = ch[np.unique(c.dayid[ch], return_index=True)[1]]
                        bb.append(ch); rr.append(rng.choice(rps[y], size=len(ch)))
                    bb = np.concatenate(bb); rr = np.concatenate(rr); o = np.argsort(bb); bb = bb[o]; rr = rr[o]
                    E = c.c[bb]; res[k][s][p] = agg(c, raw(c, bb, E, E - rr * np.abs(E)))
        print(f'\n=== {setup} {vn} ({side}) ===')
        for gn, syms in [('main 4', MAIN), ('unseen 6', UNSEEN), ('ten', ALL)]:
            R = sum(real[s] for s in syms)
            print(f'  REAL {gn:<9} n={int(R[0]):5d} net {R[1]/R[0]:+.3f}R tot {R[1]:+6.0f}R | 2024-26 n={int(R[2]):4d} net {R[3]/max(R[2],1):+.3f}R tot {R[3]:+5.0f}R')
            for k in ctrls:
                X = sum(res[k][s] for s in syms); m = X[:, 1] / X[:, 0]; m2 = X[:, 3] / np.maximum(X[:, 2], 1)
                print(f'     control [{k:<34}] avg {m.mean():+.3f}R (5-95% {np.percentile(m,5):+.3f}..{np.percentile(m,95):+.3f}; n~{X[:,0].mean():.0f}) real pctile {pct(m, R[1]/R[0]):5.1f}'
                      f' | 2024-26 avg {m2.mean():+.3f}R ({np.percentile(m2,5):+.3f}..{np.percentile(m2,95):+.3f}) real pctile {pct(m2, R[3]/max(R[2],1)):5.1f}'
                      f' | excess total {R[1]-X[:,1].mean():+.0f}R, 2024-26 {R[3]-X[:,3].mean():+.0f}R')
        if vn == 'ALL-LEVERS' or True:
            print('  per coin pctile vs first control (all / 2024-26): ' + ' '.join(
                f"{s[:-4]} {pct(res[ctrls[0]][s][:,1]/np.maximum(res[ctrls[0]][s][:,0],1), real[s][1]/max(real[s][0],1)):.0f}/{pct(res[ctrls[0]][s][:,3]/np.maximum(res[ctrls[0]][s][:,2],1), real[s][3]/max(real[s][2],1)):.0f}" for s in ALL))
        sys.stdout.flush()
print('done', round(time.time() - t0), 's')
