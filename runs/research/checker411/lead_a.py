import numpy as np, pandas as pd, itertools
from common import *

def run(sig, exitc, maxd, c, idx, name):
    v = c.values; rows = []; i = 0; n = len(v)
    while i < n - 1:
        if sig[i]:
            j = i + 1
            while j < n - 1 and not exitc[j] and (j - i) < maxd: j += 1
            if not (exitc[j] or (j - i) >= maxd): break      # open at end of data: drop
            rows.append((name, idx[i], idx[j], net(v[i], v[j], (idx[j] - idx[i]).days), i, j))
            i = j          # may re-enter on a later bar only
        i += 1
    return pd.DataFrame(rows, columns=['mkt', 'entry', 'exit', 'ret', 'i', 'j'])

def books(name, ddof=0, local=False):
    d = load(name, local); c = d.close; idx = d.index
    sma200 = c.rolling(200).mean(); r4 = rsi_wilder(c, 4)
    e50 = c.ewm(span=50, adjust=False).mean(); e200 = c.ewm(span=200, adjust=False).mean()
    m20 = c.rolling(20).mean(); sd = c.rolling(20).std(ddof=ddof)
    warm = np.arange(len(c)) >= 200
    rs = run(((c > sma200) & (r4 < 25)).values, (r4 > 55).values, 10, c, idx, name)
    sigA = ((e50 > e200) & (c < m20 - 2 * sd)).values & warm
    a1 = run(sigA, (c > m20).values, 20, c, idx, name)
    a2 = run(sigA, (c > m20 + 2 * sd).values, 60, c, idx, name)
    return rs, a1, a2

def overlap(a, rs, mode):
    out = np.zeros(len(a), bool)
    for m in a.mkt.unique():
        r = rs[rs.mkt == m]; k = np.where(a.mkt.values == m)[0]
        for q in k:
            ai, aj = a.i.values[q], a.j.values[q]
            if mode == 'interval': out[q] = ((r.i <= aj) & (r.j >= ai)).any()
            elif mode == 'entry_in': out[q] = ((r.i <= ai) & (r.j >= ai)).any()
            elif mode == 'entry_in_open': out[q] = ((r.i <= ai) & (r.j > ai)).any()
            elif mode == 'same_entry': out[q] = (r.i == ai).any()
    return out

if __name__ == '__main__':
    for ddof in (0, 1):
        R = [books(n, ddof) for n in NAMES]
        rs = pd.concat([x[0] for x in R], ignore_index=True); a1 = pd.concat([x[1] for x in R], ignore_index=True); a2 = pd.concat([x[2] for x in R], ignore_index=True)
        print('===== Bollinger std ddof=%d' % ddof)
        US = ['SPX', 'NDX']
        print(stats(rs, label='RSI4 all16')); print(stats(rs[rs.mkt.isin(US)], label='RSI4 SPX+NDX'))
        for nm, a in (('A1', a1), ('A2', a2)):
            print(stats(a, label=nm + ' all16')); print(stats(a[a.mkt.isin(US)], label=nm + ' SPX+NDX'))
            for mode in ('interval', 'entry_in', 'same_entry'):
                o = overlap(a, rs, mode)
                print('  [%s] overlap share %.0f%%' % (mode, o.mean() * 100)); print('   ' + stats(a[~o], label=nm + ' NOT overlapping')); print('   ' + stats(a[o], label=nm + ' overlapping'))
            if ddof == 0:
                o = overlap(a, rs, 'interval'); x = a[~o]
                # what are non-overlap trades? uptrend by EMA but close below 200d SMA, or RSI4 not <25
                d = {n: load(n, False) for n in NAMES}
                below = np.array([d[m].close.iloc[i] < d[m].close.rolling(200).mean().iloc[i] for m, i in zip(x.mkt, x.i)])
                print('   non-overlap %s: %d of %d entered with close BELOW the 200d average (avg %+.1fbp); the rest %+.1fbp' % (nm, below.sum(), len(x), x.ret[below].mean() * 1e4, x.ret[~below].mean() * 1e4))
                g = x.groupby(x.entry.dt.year).ret.sum(); print('   non-overlap %s positive years %d of %d; ex 2008-09,2020 avg %+.1fbp; drop best 1%% %+.1fbp' % (nm, (g > 0).sum(), len(g), x.ret[~x.entry.dt.year.isin([2008, 2009, 2020])].mean() * 1e4, x.ret.sort_values().iloc[:-max(1, len(x) // 100)].mean() * 1e4))
                # paired: on overlapping trades, does A add anything over RSI4? total contribution per year per market
                print('   %s sum of net %.0f%% over 16 mkts; RSI4 %.0f%%; non-overlap part %.0f%%' % (nm, a.ret.sum() * 100, rs.ret.sum() * 100, x.ret.sum() * 100))
