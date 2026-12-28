"""Q4: windows 3/7/14/30; threshold 0 v trailing-365d 10th percentile; ETH; extra control on 30-day own fall."""
import numpy as np, pandas as pd
from common import *
def cl_t(y, s, cl):
    ok = y.notna() & s.notna(); y = y[ok].values; s2 = s[ok].values.astype(float); c = pd.factorize(cl[ok])[0]
    if s2.sum() < 3: return np.nan
    X = np.c_[np.ones(len(y)), s2]; b = np.linalg.lstsq(X, y, rcond=None)[0]; u = y - X @ b
    XtXi = np.linalg.inv(X.T @ X); G = c.max() + 1; S = np.zeros((2, 2))
    for g in range(G):
        v = X[c == g].T @ u[c == g]; S += np.outer(v, v)
    return b[1] / np.sqrt((XtXi @ S @ XtXi * G / (G - 1))[1, 1])
def table(sym):
    d = load_daily(sym); fu = load_funding(sym)
    days = d.index[(d.index >= fu.index[0].floor('D') - pd.Timedelta(days=1)) & (d.index <= '2026-11-30')]
    print(f'\n################ {sym}  (funding from {fu.index[0].date()}, {len(fu)} stamps) ################')
    print('window thr        period   nsig  eps |  1d sig   all  t(m) |  7d sig   all  t(m) | 30d sig   all  t(m) | book net(0.09%/switch) | +1day lag: 1d   7d   book')
    for w in (3, 7, 14, 30):
        fm = fund_mean(fu, days, w, 'strict')
        thr_p = fm.shift(1).rolling(365, min_periods=365).quantile(0.10)
        for tl, sig_full in (('<0', (fm < 0).where(fm.notna())), ('<p10 trailing365', (fm < thr_p).where(fm.notna() & thr_p.notna()))):
            for pn in ('2020-22', '2023-26', 'full'):
                a, b = PERIODS[pn]; x = d.loc[a:b].copy(); s = sig_full.reindex(x.index); x = x[s.notna()]; s = s[s.notna()].astype(bool)
                if len(x) < 200: print(f'{w:3d}d  {tl:17s} {pn:8s} insufficient history'); continue
                ym = x.index.to_period('M').astype(str).to_series(index=x.index)
                row = f'{w:3d}d  {tl:17s} {pn:8s} {int(s.sum()):4d} {episodes(s).max()+1:4d} |'
                for h in (1, 7, 30):
                    c = f'f{h}'; row += f' {x.loc[s, c].mean():+6.2%} {x[c].mean():+6.2%} {cl_t(x[c], s, ym):5.2f} |'
                v = x.f1.notna(); pos = s[v].astype(float).values; sw = np.abs(np.diff(np.r_[0, pos, 0])).sum()
                net = (pos * x.loc[v, 'f1'].values).sum() - 0.0009 * sw
                s1 = sig_full.shift(1).reindex(x.index).fillna(False).astype(bool)
                pos1 = s1[v].astype(float).values; sw1 = np.abs(np.diff(np.r_[0, pos1, 0])).sum()
                net1 = (pos1 * x.loc[v, 'f1'].values).sum() - 0.0009 * sw1
                row += f' {net:+7.1%} ({int(sw)} sw) | {x.loc[s1, "f1"].mean():+6.2%} {x.loc[s1, "f7"].mean():+6.2%} {net1:+7.1%}'
                print(row)
    return d, fu
d, fu = table('BTCUSDT')
import os
if os.path.exists(os.path.join(DB, 'ETHUSDT_fund.csv.gz')): table('ETHUSDT')
# pooled other coins, 7d <0, as a breadth check
print('\n################ other coins with funding files: 7d mean funding < 0 ################')
for sym in ('SOLUSDT', 'BNBUSDT', 'XRPUSDT', 'ADAUSDT', 'DOGEUSDT', 'LINKUSDT', 'LTCUSDT', 'AVAXUSDT'):
    try:
        dd = load_daily(sym); ff = load_funding(sym)
    except Exception as e:
        print(sym, 'skipped:', str(e)[:60]); continue
    days = dd.index[(dd.index >= ff.index[0].floor('D')) & (dd.index <= '2026-11-30')]
    fm = fund_mean(ff, days, 7, 'strict')
    for pn in ('2020-22', '2023-26'):
        a, b = PERIODS[pn]; x = dd.loc[a:b].copy(); m = fm.reindex(x.index); x = x[m.notna()]; s = m[m.notna()] < 0
        if len(x) < 200: continue
        print(f'{sym:9s} {pn}: days {len(x)} sig {int(s.sum()):4d} ({s.mean():.0%}) | 1d sig {x.loc[s,"f1"].mean():+.2%} all {x.f1.mean():+.2%} | 7d sig {x.loc[s,"f7"].mean():+.2%} all {x.f7.mean():+.2%} | 30d sig {x.loc[s,"f30"].mean():+.2%} all {x.f30.mean():+.2%}')
# extra control: BTC own 30-day fall
print('\n################ BTC extra control: own 30-day return lowest N days (N = signal count) ################')
days = d.index[(d.index >= '2019-12-31') & (d.index <= '2026-11-30')]
x = d.loc['2020-01-01':'2026-11-30'].copy(); x['m'] = fund_mean(fu, days, 7, 'strict').reindex(x.index); x = x[x.m.notna()]; x['sig'] = x.m < 0
x['p30'] = (np.log(d.close) - np.log(d.close).shift(30)).reindex(x.index)
for pn in ('2020-22', '2023-26'):
    a, b = PERIODS[pn]; g = x.loc[a:b].copy(); n = int(g.sig.sum()); g['f30low'] = False; g.loc[g.p30.nsmallest(n).index, 'f30low'] = True
    print(f'{pn}: signal days mean own 30d return {g[g.sig].p30.mean():+.1%} (all {g.p30.mean():+.1%}); overlap with 30d-fall days {int((g.sig&g.f30low).sum())}/{n}')
    for lab, mk in (('30d-fall control', g.f30low), ('30d-fall & funding neg', g.f30low & g.sig), ('30d-fall, funding not neg', g.f30low & ~g.sig), ('funding neg, not 30d-fall', ~g.f30low & g.sig)):
        s = g[mk]; print(f'   {lab:28s} n {len(s):4d} | 1d {s.f1.mean():+.2%} | 7d {s.f7.mean():+.2%} | 30d {s.f30.mean():+.2%}')
