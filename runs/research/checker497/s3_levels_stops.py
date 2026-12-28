"""(i) Is R1 special? generic breakouts: first close above yesterday's close + k x yesterday's range, same pivot stop, same exit.
(ii) Stop width: same entry bars with 0.5x / 1x / 2x the stop distance; random-long control at each width."""
import numpy as np, pandas as pd
from lib497 import *
rng = np.random.default_rng(7)
def agg(ts):
    t = pd.concat(ts); b = t[t.et >= '2024-01-01']
    return f"n={len(t):5d} win={(t.Rn>0).mean()*100:4.1f}% net={t.Rn.mean():+.3f}R tot={t.Rn.sum():+7.1f}R | 2024-26 n={len(b):4d} net={b.Rn.mean():+.3f}R tot={b.Rn.sum():+7.1f}R | stop%={t.rp.mean()*100:.2f} net%/trade={t.pct.mean():+.3f} tot%={t.pct.sum():+7.0f}"
for nm, syms, sh in [('MAIN long', MAIN, False), ('UNSEEN long', UNSEEN, False), ('MAIN short', MAIN, True), ('UNSEEN short', UNSEEN, True)]:
    cs = [Coin(s, short=sh) for s in syms]
    print(f'\n===== {nm} =====')
    print('R1 (the rule)            ', agg([C.sim(*C.pivot_stops(C.first_close_above(C.R1))[:2]) for C in cs]))
    k1 = np.concatenate([((C.R1 - np.r_[np.nan, C.dC[:-1]]) / np.r_[np.nan, (C.dH - C.dL)[:-1]])[C.ok] for C in cs])
    print(f'  (R1 sits at yesterday close + k x range with k median {np.nanmedian(k1):.2f}, 10-90% {np.nanpercentile(k1,10):.2f}..{np.nanpercentile(k1,90):.2f})')
    print('yesterday high           ', agg([C.sim(*C.pivot_stops(C.first_close_above(C.pH))[:2]) for C in cs]))
    for k in [0.0, 0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.8, 1.0]:
        ts = []
        for C in cs:
            pc = np.r_[np.nan, C.dC[:-1]]; pr = np.r_[np.nan, (C.dH - C.dL)[:-1]]
            ts.append(C.sim(*C.pivot_stops(C.first_close_above(pc + k * pr))[:2]))
        print(f'prev close + {k:.1f} x range ', agg(ts))
    if sh and nm.startswith('UNSEEN'): continue
    print('-- stop width: same entry bars (all signals passing the 0.3-6% filter at 1x), one trade at a time --')
    for m in [0.5, 1.0, 2.0]:
        ts = []; ctl = []
        for C in cs:
            b, st, rp, _ = C.pivot_stops(C.first_close_above(C.R1))
            ts.append(C.sim(b, C.c[b] - m * rp * np.abs(C.c[b])))
        tot_n = 0; ctl_R = []; ctl_p = []
        for i in range(150):
            R = 0; n = 0; pc_ = 0
            for C in cs:
                b, st, rp, _ = C.pivot_stops(C.first_close_above(C.R1))
                bb = np.sort(rng.choice(np.arange(C.first_ok, C.N - 1), len(b), replace=False)).astype(np.int32); rpb = m * rng.permutation(rp)
                t = C.sim(bb, C.c[bb] - rpb * np.abs(C.c[bb])); R += t.Rn.sum(); n += len(t); pc_ += t.pct.sum()
            ctl_R.append(R / n); ctl_p.append(pc_ / n)
        t = pd.concat(ts)
        print(f'stop x{m:<3} ', agg(ts), f'|| random-long same width: net {np.mean(ctl_R):+.3f}R, {np.mean(ctl_p):+.3f}%/trade; real beats {np.mean(np.array(ctl_R) < t.Rn.mean())*100:.0f}% (R) {np.mean(np.array(ctl_p) < t.pct.mean())*100:.0f}% (%)')
