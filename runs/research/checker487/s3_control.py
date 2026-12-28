"""Q3: is it just 'buy after a big fall'? Control = BTC own 7-day return in lowest 10% (same day count)."""
import numpy as np, pandas as pd
from common import *
d = load_daily(); fu = load_funding()
days = d.index[(d.index >= '2019-12-31') & (d.index <= '2026-11-30')]
x = d.loc['2020-01-01':'2026-11-30'].copy(); x['m'] = fund_mean(fu, days, 7, 'strict').reindex(x.index)
x = x[x['m'].notna()]; x['sig'] = x['m'] < 0
x['per'] = np.where(x.index <= '2022-12-31', '2020-22', '2023-26'); x['ym'] = x.index.to_period('M').astype(str)
# trailing (no look-ahead) fall flag: p7 below 10th pct of previous 365 days (uses full daily history back to 2017)
p7 = d['p7']; q10 = p7.shift(1).rolling(365).quantile(0.10)
x['fall_tr'] = (p7 < q10).reindex(x.index)
def fmt(g, lab):
    if len(g) == 0: return f'  {lab:46s} n   0'
    return (f'  {lab:46s} n {len(g):4d} | 1d {g.f1.mean():+.2%} | 7d {g.f7.mean():+.2%} (hit {(g.f7>0).mean():.0%}) | 30d {g.f30.mean():+.2%} | '
            f'mean own p7 {g.p7.mean():+.1%}')
for pn in ('2020-22', '2023-26', 'full'):
    g = (x if pn == 'full' else x[x.per == pn]).copy()
    n = int(g.sig.sum())
    g['fall'] = False; g.loc[g.p7.nsmallest(n).index, 'fall'] = True        # same count of days, in-period ranking
    print(f'\n=== {pn}: {len(g)} days, signal days {n}')
    print(fmt(g, 'all days')); print(fmt(g[g.sig], 'FUNDING signal (7d mean funding < 0)'))
    print(fmt(g[g.fall], f'CONTROL big fall: lowest {n} days of own 7d return'))
    print(fmt(g[g.fall_tr], 'CONTROL big fall, trailing-365d 10th pct (no hindsight)'))
    print(f'  overlap: {int((g.sig & g.fall).sum())} of {n} signal days are also big-fall days ({(g.sig & g.fall).sum()/n:.0%}); mean own p7 on signal days {g[g.sig].p7.mean():+.1%}')
    print(fmt(g[g.fall & g.sig], 'big fall AND funding negative'))
    print(fmt(g[g.fall & ~g.sig], 'big fall, funding NOT negative'))
    print(fmt(g[~g.fall & g.sig], 'funding negative, NOT big fall'))
    print(fmt(g[~g.fall & ~g.sig], 'neither'))
    # wider fall bucket (lowest 20%) for more counts
    g['fall20'] = g.p7 <= g.p7.quantile(0.20)
    print(fmt(g[g.fall20 & g.sig], 'lowest-20% fall AND funding negative'))
    print(fmt(g[g.fall20 & ~g.sig], 'lowest-20% fall, funding NOT negative'))
    # regression with month-clustered SE: fwd = a + b*sig + c*fall + e*p7
    for h in (1, 7, 30):
        gg = g[g[f'f{h}'].notna()]
        y = gg[f'f{h}'].values; X = np.c_[np.ones(len(gg)), gg.sig.values.astype(float), gg.fall.values.astype(float), gg.p7.values]
        b = np.linalg.lstsq(X, y, rcond=None)[0]; u = y - X @ b; cl = pd.factorize(gg.ym)[0]; G = cl.max() + 1
        XtXi = np.linalg.inv(X.T @ X); S = np.zeros((4, 4))
        for k in range(G):
            v = X[cl == k].T @ u[cl == k]; S += np.outer(v, v)
        se = np.sqrt(np.diag(XtXi @ S @ XtXi * G / (G - 1)))
        print(f'  regression {h:2d}d (month-clustered): funding-signal coef {b[1]:+.2%} t {b[1]/se[1]:.2f} | big-fall coef {b[2]:+.2%} t {b[2]/se[2]:.2f} | own-p7 slope {b[3]:+.3f} t {b[3]/se[3]:.2f}')
    # book comparison: long while flag on, 0.09%/switch
    for lab, fl in (('funding', g.sig), ('big fall (in-period)', g.fall), ('big fall (trailing)', g.fall_tr.fillna(False).astype(bool))):
        gg = g[g.f1.notna()]; pos = fl.reindex(gg.index).astype(float).values; sw = np.abs(np.diff(np.r_[0, pos, 0])).sum()
        print(f'  book long-while-on [{lab}]: days on {int(pos.sum())}, net {(pos*gg.f1.values).sum()-0.0009*sw:+.1%} (sum log), switches {int(sw)}')
