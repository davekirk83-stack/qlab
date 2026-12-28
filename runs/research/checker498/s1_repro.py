import sys, time, numpy as np, pandas as pd
sys.path.insert(0, '/home/claude/qlab/runs/research/checker498')
from lib498 import *
t0 = time.time()
C = {s: Coin(s) for s in ALL}
print('loaded', round(time.time() - t0), 's;', {s: (str(C[s].T[0])[:10], str(C[s].T[-1])[:10], C[s].N) for s in ALL})
PICK = dict(PDH=dict(vol=True), R1=dict(), RET=dict(vol=True))
FULL = dict(trend=True, bias=True, wide=True)
def book(setup, syms, emode=2, thr=0.0, one=1, tgtR=0.0, **kw):
    fr = []
    for s in syms:
        b, lim, st, rp = C[s].orders(setup, **kw)
        fr.append(C[s].run(b, lim, st, emode=emode, thr=thr, one=one, tgtR=tgtR))
    return pd.concat(fr, ignore_index=True)
out = {}
for setup in ['PDH', 'R1', 'RET']:
    print('\n=====', setup, '=====')
    # as written: market entry, card stop, 2R target
    for nm, syms in [('main', MAIN), ('unseen', UNSEEN)]:
        t = book(setup, syms, emode=0, tgtR=2.0); print(split(t, f'CARD mkt 2R {nm}'))
        t = book(setup, syms, emode=0); print(split(t, f'CARD mkt RUN {nm}'))
    for vn, kw in [('PICKED', PICK[setup]), ('ALL-LEVERS', FULL), ('ALL+VOL', dict(FULL, vol=True))]:
        for nm, syms in [('main', MAIN), ('unseen', UNSEEN), ('ten', ALL)]:
            t = book(setup, syms, **kw); f = t[t.filled == 1]
            print(split(f, f'{vn} {nm}'), f'| orders {len(t)} fill {len(f)/len(t)*100:.0f}%')
            if nm != 'main' or vn != 'ALL+VOL': print('      by year:', byyear(f))
            out[(setup, vn, nm)] = t
            if nm == 'ten':
                print('      by coin:', ' '.join(f"{s[:-4]} {g.Rn.mean():+.2f}({len(g)})" for s, g in f.groupby('sym')))
                print(f"      gross {f.Rg.mean():+.3f}R  median R {f.Rn.median():+.2f}  hold med {((f.xj-f.ej).median()/4):.0f}h  time-exits {(f.et==2).sum()}  fill-bar stops {((f.xj==f.ej)).sum()}")
import lib498
if not lib498.RET_ABS: pd.to_pickle(out, HERE + 's1_trades.pkl')
print('done', round(time.time() - t0), 's')
