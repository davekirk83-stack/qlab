import numpy as np, pandas as pd
from common import *; from tt import *; from lead_a import *
def tw(x, key):
    g = x.groupby(key).ret.agg(['sum', 'count']); m = x.ret.mean()
    return m / (np.sqrt(((g['sum'] - m * g['count']) ** 2).sum()) / len(x))
t = build(True); b = t[t.spx_below == 1]; u = b[b.mkt.isin(US)]
for lab, x in (('TT unf all16', t), ('B1 all16', b), ('B1 SPX+NDX', u), ('B1 all16 ex 2008-09,2020', b[~b.entry.dt.year.isin([2008, 2009, 2020])])):
    print('%s: t by date %.1f, by month %.1f, naive %.1f' % (lab, tw(x, 'entry'), tw(x, x.entry.dt.to_period('M')), x.ret.mean() / x.ret.std() * np.sqrt(len(x))))
R = [books(n, 0) for n in NAMES]
rs = pd.concat([x[0] for x in R], ignore_index=True); a1 = pd.concat([x[1] for x in R], ignore_index=True)
o = overlap(a1, rs, 'entry_in'); x = a1[~o]
print('A1 all: t by date %.1f, by month %.1f | A1 non-overlap (entry not inside an RSI4 trade) n=%d: t by date %.1f, by month %.1f; per market/yr %.2f trades, %+.2f%%/yr' % (tw(a1, 'entry'), tw(a1, a1.entry.dt.to_period('M')), len(x), tw(x, 'entry'), tw(x, x.entry.dt.to_period('M')), len(x) / 16 / 26.9, x.ret.sum() * 100 / 16 / 26.9))
d = {n: load(n, False) for n in NAMES}; s200 = {n: d[n].close.rolling(200).mean() for n in NAMES}
below = np.array([d[m].close.iloc[i] < s200[m].iloc[i] for m, i in zip(x.mkt, x.i)])
print('  of these, %d entered below the 200d average: %+.1fbp; %d above it: %+.1fbp' % (below.sum(), x.ret[below].mean() * 1e4, (~below).sum(), x.ret[~below].mean() * 1e4))
late = overlap(x, rs, 'interval')
print('  %d of them later ran into an RSI4 trade: %+.1fbp; the %d that never did: %+.1fbp (split uses the future - not a tradable distinction)' % (late.sum(), x.ret[late].mean() * 1e4, (~late).sum(), x.ret[~late].mean() * 1e4))
