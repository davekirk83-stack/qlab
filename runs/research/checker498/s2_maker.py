import sys, time, numpy as np, pandas as pd
sys.path.insert(0, '/home/claude/qlab/runs/research/checker498')
from lib498 import *
t0 = time.time()
C = {s: Coin(s) for s in ALL}
PICK = dict(PDH=dict(vol=True), R1=dict(), RET=dict(vol=True))
FULL = dict(trend=True, bias=True, wide=True)
def book(setup, syms, emode=2, thr=0.0, one=1, kw={}, **rk):
    fr = []
    for s in syms:
        b, lim, st, rp = C[s].orders(setup, **kw)
        fr.append(C[s].run(b, lim, st, emode=emode, thr=thr, one=one, **rk))
    return pd.concat(fr, ignore_index=True)
def ln(t):
    f = t[t.filled == 1]; b = f[f.st >= '2024-01-01']
    return f"orders {len(t):5d} fill {len(f)/max(len(t),1)*100:5.1f}% | net {f.Rn.mean():+.3f}R tot {f.Rn.sum():+7.0f}R win {(f.Rn>0).mean()*100:4.1f}% | 2024-26 {b.Rn.mean():+.3f}R ({len(b)}) tot {b.Rn.sum():+6.0f}R | %/trade {f.pct.mean():+.3f}"
for vn, KW in [('PICKED', PICK), ('ALL-LEVERS', FULL)]:
    for setup in ['PDH', 'R1', 'RET']:
        kw = KW[setup] if vn == 'PICKED' else KW
        for nm, syms in [('main', MAIN), ('unseen', UNSEEN)]:
            print(f'\n--- {setup} {vn} {nm} ---')
            print('  (d) market at signal close, 0.14% in    ', ln(book(setup, syms, emode=0, kw=kw)))
            print('  (d) market at next open,   0.14% in     ', ln(book(setup, syms, emode=1, kw=kw)))
            print('      market at next open,   FREE entry   ', ln(book(setup, syms, emode=1, kw=kw, cin=0.0)))
            t = book(setup, syms, kw=kw); f = t[t.filled == 1]
            print('  maker, touch                            ', ln(t), f'| filled on 1st bar {((f.ej - f.s) == 1).mean()*100:.0f}%')
            for thr in [0.0002, 0.0005, 0.001, 0.002]:
                t = book(setup, syms, thr=thr, kw=kw); f = t[t.filled == 1]
                print(f'  (b) maker, through {thr*100:.2f}%                ', ln(t), f'| filled on 1st bar {((f.ej - f.s) == 1).mean()*100:.0f}%')
                if thr in (0.0002, 0.0005):
                    # (c) the never-filled: independent sims (one=0) so that fills and non-fills are comparable
                    t0_ = book(setup, syms, thr=thr, kw=kw, one=0); un = t0_[t0_.filled == 0]
                    m = book(setup, syms, emode=0, kw=kw, one=0).set_index(['sym', 's'])
                    ix = pd.MultiIndex.from_frame(un[['sym', 's']]); mu = m.loc[m.index.intersection(ix)]
                    fi = t0_[t0_.filled == 1]; mf = m.loc[m.index.intersection(pd.MultiIndex.from_frame(fi[['sym', 's']]))]
                    print(f'      (c) never filled: {len(un)} ({len(un)/len(t0_)*100:.0f}%); bought at market at the signal close they make {mu.Rn.mean():+.3f}R net ({mu.Rg.mean():+.3f} gross), '
                          f'tot {mu.Rn.sum():+.0f}R; the filled ones at market: {mf.Rn.mean():+.3f}R net ({mf.Rg.mean():+.3f} gross); 2024-26 unfilled {mu[mu.st>="2024-01-01"].Rn.mean():+.3f}R')
print('done', round(time.time() - t0), 's')
