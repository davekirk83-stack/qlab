"""Q1: reproduce the claimed table; look-ahead variants; extra one-day lag."""
import numpy as np, pandas as pd
from common import *
d = load_daily(); fu = load_funding()
print('funding stamps', len(fu), fu.index[0], fu.index[-1], 'hours', sorted(fu.index.hour.unique()))
print('stamps not on 8h grid:', int((~fu.index.hour.isin([0, 8, 16]) | (fu.index.minute != 0)).sum()),
      ' dup:', int(fu.index.duplicated().sum()))
days = d.index[(d.index >= '2019-12-31') & (d.index <= '2026-11-30')]
V = {'incl (uses stamp AT the close, D+1 00:00)': fund_mean(fu, days, 7, 'incl'),
     'strict (last stamp D 16:00)': fund_mean(fu, days, 7, 'strict')}
V['strict + 1 extra day lag'] = V['strict (last stamp D 16:00)'].shift(1)
V['incl + 1 extra day lag'] = V['incl (uses stamp AT the close, D+1 00:00)'].shift(1)

def book(sig, r_next, cost=0.0009):
    pos = sig.astype(float).values
    sw = np.abs(np.diff(np.r_[0.0, pos]))
    sw_end = pos[-1]                                  # close out at period end
    net = pos * r_next.values - cost * sw
    net[-1] -= cost * sw_end
    g = pos * r_next.values
    t = net.mean() / net.std(ddof=1) * np.sqrt(len(net))
    return net.sum(), g.sum(), int(sw.sum() + sw_end), t

for name, fm in V.items():
    print('\n=== variant:', name)
    for pn, (a, b) in PERIODS.items():
        x = d.loc[a:b].copy(); m = fm.reindex(x.index); ok = m.notna()
        sig = (m < 0) & ok
        row = f'{pn:8s} days {int(ok.sum()):4d} sig {int(sig.sum()):3d} ({sig.sum()/ok.sum():.1%})'
        for h in (1, 7, 30):
            c = f'f{h}'; v = x[c].notna() & ok
            row += f' | {h}d sig {x.loc[sig & v, c].mean():+.2%} all {x.loc[v, c].mean():+.2%}'
        v = x['f1'].notna() & ok
        ns, gs, nsw, t = book(sig[v], x.loc[v, 'f1'])
        row += f' | book net sumlog {ns:+.1%} (compound {np.expm1(ns):+.1%}) gross {gs:+.1%} switches {nsw} t {t:.2f}'
        print(row)
