"""Q2: episodes, concentration, clustered statistics, bootstrap ranges."""
import numpy as np, pandas as pd
from common import *
rng = np.random.default_rng(487)
d = load_daily(); fu = load_funding()
days = d.index[(d.index >= '2019-12-31') & (d.index <= '2026-11-30')]
fm = fund_mean(fu, days, 7, 'strict')
x = d.loc['2020-01-01':'2026-11-30'].copy(); x['m'] = fm.reindex(x.index)
x = x[x['m'].notna()]; x['sig'] = x['m'] < 0
x['per'] = np.where(x.index <= '2022-12-31', '2020-22', '2023-26')
x['ym'] = x.index.to_period('M').astype(str)

for gap, lab in ((0, 'strict runs of consecutive signal days'), (7, 'runs merged when gap <= 7 days')):
    x['ep'] = episodes(x['sig'], gap)
    e = x[x.ep >= 0].groupby('ep').agg(start=('f1', lambda s: s.index[0].date()), end=('f1', lambda s: s.index[-1].date()),
        n=('f1', 'size'), pnl1=('f1', 'sum'), f7_first=('f7', 'first'), f30_first=('f30', 'first'), f7_mean=('f7', 'mean'),
        minfund=('m', 'min'), per=('per', 'first'))
    print(f'\n##### EPISODES ({lab}) #####')
    for pn in ('2020-22', '2023-26'):
        ep = e[e.per == pn]
        tot = ep.pnl1.sum(); pos = ep.pnl1[ep.pnl1 > 0].sum()
        top = ep.pnl1.sort_values(ascending=False)
        print(f'\n{pn}: episodes {len(ep)}, signal days {ep.n.sum()}, median length {ep.n.median():.0f}, '
              f'episodes with gain {int((ep.pnl1>0).sum())}/{len(ep)}, mean pnl/episode {ep.pnl1.mean():+.2%}, median {ep.pnl1.median():+.2%}')
        print(f'  gross book pnl (sum of next-day log returns while on) {tot:+.1%}; top1 {top.iloc[0]/tot:.0%}, top3 {top.iloc[:3].sum()/tot:.0%} of net total; '
              f'without top3 {tot-top.iloc[:3].sum():+.1%}; without top1 {tot-top.iloc[0]:+.1%}')
        print(f'  7d-forward from FIRST day of each episode: mean {ep.f7_first.mean():+.2%}, median {ep.f7_first.median():+.2%}, hit {(ep.f7_first>0).mean():.0%}; '
              f'30d from first day: mean {ep.f30_first.mean():+.2%}, median {ep.f30_first.median():+.2%}')
        if gap == 7 or len(ep) <= 40:
            print(ep.assign(pnl1=ep.pnl1.map('{:+.1%}'.format), f7_first=ep.f7_first.map('{:+.1%}'.format), f30_first=ep.f30_first.map('{:+.1%}'.format),
                  f7_mean=ep.f7_mean.map('{:+.1%}'.format), minfund=(ep.minfund*1e4).map('{:.2f}bp'.format)).drop(columns='per').to_string())
    # by calendar year
x['ep'] = episodes(x['sig'], 0)
print('\n##### BY YEAR #####')
for y, g in x.groupby(x.index.year):
    s = g[g.sig]
    print(f'{y}: days {len(g)} sig {len(s):3d} eps {s.ep.nunique():2d} | 1d sig {s.f1.mean() if len(s) else np.nan:+.2%} all {g.f1.mean():+.2%} | '
          f'7d sig {s.f7.mean() if len(s) else np.nan:+.2%} all {g.f7.mean():+.2%} | book gross {s.f1.sum():+.1%}')

print('\n##### CLUSTERED t-stats: regress fwd return on signal dummy; SE clustered by month / by merged episode #####')
def cl_t(y, s, cl):
    ok = y.notna(); y = y[ok].values; s = s[ok].values.astype(float); cl = pd.factorize(cl[ok])[0]
    X = np.c_[np.ones(len(y)), s]; b = np.linalg.lstsq(X, y, rcond=None)[0]; u = y - X @ b
    XtXi = np.linalg.inv(X.T @ X); G = cl.max() + 1
    S = np.zeros((2, 2))
    for g in range(G):
        mk = cl == g; v = X[mk].T @ u[mk]; S += np.outer(v, v)
    V = XtXi @ S @ XtXi * G / (G - 1)
    Vn = XtXi * (u @ u) / (len(y) - 2)
    return b[1], b[1] / np.sqrt(Vn[1, 1]), b[1] / np.sqrt(V[1, 1]), G
x['ep7'] = episodes(x['sig'], 7)
# cluster id for episode clustering: episode for signal days, month for non-signal days
x['clep'] = np.where(x.ep7 >= 0, 'E' + x.ep7.astype(str), x.ym)
for pn in ('2020-22', '2023-26', 'full'):
    g = x if pn == 'full' else x[x.per == pn]
    for h in (1, 7, 30):
        b, tn, tm, G = cl_t(g[f'f{h}'], g.sig, g.ym)
        b2, _, te, G2 = cl_t(g[f'f{h}'], g.sig, g.clep)
        qb, _, tq, _ = cl_t(g[f'f{h}'], g.sig, g.index.to_period('Q').astype(str).to_series(index=g.index))
        print(f'{pn:8s} {h:2d}d  sig-minus-nonsig {b:+.2%}  t naive {tn:5.2f} | month-clustered {tm:5.2f} ({G} months) | quarter-clustered {tq:5.2f} | episode-clustered {te:5.2f}')

print('\n##### BOOTSTRAP signal-minus-all (mean fwd log return), 10000 draws, 2.5-97.5% #####')
def boot(g, h, unit, B=10000):
    c = f'f{h}'; g = g[g[c].notna()]
    grp = pd.factorize(g[unit])[0]; G = grp.max() + 1
    ys = np.bincount(grp, g[c].values * g.sig.values, G); ns = np.bincount(grp, g.sig.values.astype(float), G)
    ya = np.bincount(grp, g[c].values, G); na = np.bincount(grp, minlength=G).astype(float)
    pt = ys.sum() / ns.sum() - ya.sum() / na.sum()
    I = rng.integers(0, G, size=(B, G))
    with np.errstate(invalid='ignore', divide='ignore'):
        dd = ys[I].sum(1) / ns[I].sum(1) - ya[I].sum(1) / na[I].sum(1)
    dd = dd[np.isfinite(dd)]
    return pt, np.percentile(dd, [2.5, 97.5]), (dd <= 0).mean()
x['q'] = x.index.to_period('Q').astype(str)
for pn in ('2020-22', '2023-26', 'full'):
    g = x if pn == 'full' else x[x.per == pn]
    for h in (1, 7):
        for unit, ul in (('ym', 'month blocks'), ('q', 'quarter blocks')):
            pt, ci, p = boot(g, h, unit)
            print(f'{pn:8s} {h}d {ul:14s}: diff {pt:+.2%}  95% range [{ci[0]:+.2%}, {ci[1]:+.2%}]  share of draws <=0: {p:.1%}')
# episode bootstrap: resample merged episodes (signal mean), all-days mean held at sample value
print('\nEpisode bootstrap (resample merged episodes; all-days mean fixed):')
for pn in ('2020-22', '2023-26', 'full'):
    g = x if pn == 'full' else x[x.per == pn]
    for h in (1, 7):
        c = f'f{h}'; gg = g[g[c].notna()]; s = gg[gg.sig]
        grp = pd.factorize(s.ep7)[0]; G = grp.max() + 1
        ys = np.bincount(grp, s[c].values, G); ns = np.bincount(grp, minlength=G).astype(float)
        I = rng.integers(0, G, size=(10000, G)); dd = ys[I].sum(1) / ns[I].sum(1) - gg[c].mean()
        print(f'{pn:8s} {h}d: {G} episodes, diff {ys.sum()/ns.sum()-gg[c].mean():+.2%} range [{np.percentile(dd,2.5):+.2%}, {np.percentile(dd,97.5):+.2%}] share<=0 {(dd<=0).mean():.1%}')
# equal-weight per episode
print('\nEqual weight per merged episode (each episode counts once): mean of episode-mean fwd return minus all-days mean')
for pn in ('2020-22', '2023-26'):
    g = x[x.per == pn]
    for h in (1, 7):
        c = f'f{h}'; em = g[g.sig].groupby('ep7')[c].mean().dropna()
        t = (em.mean() - g[c].mean()) / (em.std(ddof=1) / np.sqrt(len(em)))
        print(f'{pn} {h}d: {len(em)} eps, mean {em.mean():+.2%} v all {g[c].mean():+.2%}, median ep {em.median():+.2%}, hit {(em>0).mean():.0%}, t {t:.2f}')
