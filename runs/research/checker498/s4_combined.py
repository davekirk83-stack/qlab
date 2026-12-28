import sys, time, numpy as np, pandas as pd
import warnings; warnings.filterwarnings("ignore")
sys.path.insert(0, '/home/claude/qlab/runs/research/checker498')
from lib498 import *
C = {s: Coin(s) for s in ALL}
FULL = dict(trend=True, bias=True, wide=True)
rng = np.random.default_rng(4)
# ---------- overlap ----------
T = pd.read_pickle(HERE + 's1_trades.pkl')
print('OVERLAP (all levers, ten coins; trade = filled order, key = coin + UTC day of signal)')
K = {}
for su in ['PDH', 'R1', 'RET']:
    t = T[(su, 'ALL-LEVERS', 'ten')]; t = t[t.filled == 1]
    K[su] = t.assign(key=t.sym + t.st.dt.strftime('%Y%m%d')).set_index('key')
for a, b in [('PDH', 'R1'), ('PDH', 'RET'), ('R1', 'RET')]:
    i = K[a].index.intersection(K[b].index)
    print(f'  {a} {len(K[a])} / {b} {len(K[b])}: same coin+day {len(i)} = {len(i)/len(K[a])*100:.0f}% of {a}, {len(i)/len(K[b])*100:.0f}% of {b}; same bar {(K[a].loc[i].s == K[b].loc[i].s).mean()*100:.0f}%')
allk = set(K['PDH'].index) | set(K['R1'].index) | set(K['RET'].index)
print(f'  distinct coin-days with any trade {len(allk)}; in all three {len(set(K["PDH"].index) & set(K["R1"].index) & set(K["RET"].index))}')
# open-time overlap: is an R1 / RET trade open while a PDH trade is open on the same coin
for b in ['R1', 'RET']:
    n = 0
    for s in ALL:
        A = K['PDH'][K['PDH'].sym == s]; B = K[b][K[b].sym == s]
        n += sum(((A.ej <= e) & (A.xj >= e)).any() for e in B.ej.values)
    print(f'  {b} trades entered while a PDH trade is open on that coin: {n/len(K[b])*100:.0f}%')
def monthly(t, col='Rn'):
    m = t.groupby(t.st.dt.to_period('M'))[col].sum()
    return m.reindex(pd.period_range(m.index.min(), m.index.max(), freq='M'), fill_value=0.0)
for a, b in [('PDH', 'R1'), ('PDH', 'RET'), ('R1', 'RET')]:
    x = pd.concat([monthly(K[a]), monthly(K[b])], axis=1).fillna(0); print(f'  monthly R correlation {a}-{b}: {x.corr().iloc[0,1]:+.2f}')
# ---------- combined book ----------
def combined(emode=2, thr=0.0, kw=FULL, syms=ALL):
    fr = []
    for s in syms:
        c = C[s]; rows = []
        for pr, su in enumerate(['PDH', 'R1', 'RET']):
            b, lim, st, rp = c.orders(su, **kw)
            rows.append(pd.DataFrame(dict(b=b, lim=lim, st=st, pr=pr, su=su)))
        o = pd.concat(rows).sort_values(['b', 'pr']).drop_duplicates('b')
        t = c.run(o.b.values, o.lim.values, o.st.values, emode=emode, thr=thr); t = t.merge(o[['b', 'su']], left_on='s', right_on='b')
        fr.append(t)
    t = pd.concat(fr, ignore_index=True); return t[t.filled == 1].sort_values('st').reset_index(drop=True)
def boot(m, n=20000):
    v = m.values; s = v[rng.integers(0, len(v), (n, len(v)))].sum(1)
    return np.percentile(s, 5), np.percentile(s, 95), (s <= 0).mean() * 100
def report(t, name):
    print(f'\n=== COMBINED BOOK: {name} ===')
    yrs = (t.st.max() - t.st.min()).days / 365.25
    print(f'  trades {len(t)} = {len(t)/yrs:.0f} a year (ten coins); won {(t.Rn>0).mean()*100:.1f}%; net {t.Rn.mean():+.3f}R; total {t.Rn.sum():+.0f}R; median {t.Rn.median():+.2f}R; avg stop {t.rp.mean()*100:.2f}%; net % of position per trade {t.pct.mean():+.3f}% (median {t.pct.median():+.2f}%)')
    print('  which signal got the trade:', t.su.value_counts().to_dict(), '| net R by signal:', {k: round(v, 2) for k, v in t.groupby('su').Rn.mean().items()})
    print('  by year:', byyear(t))
    b = t[t.st >= '2024-01-01']; a = t[t.st < '2024-01-01']
    print(f'  2020-23: {stat(a)} | 2024-26: {stat(b)} | 2024-26 %/trade {b.pct.mean():+.3f}')
    for gn, syms in [('main', MAIN), ('unseen', UNSEEN)]:
        g = t[t.sym.isin(syms)]; g2 = g[g.st >= '2024-01-01']
        print(f'  {gn}: {stat(g)} | 2024-26 {stat(g2)}')
    x = t.sort_values('xt'); cum = x.Rn.cumsum().values; dd = cum - np.maximum.accumulate(np.r_[0, cum])[1:]
    i = dd.argmin(); pk = np.r_[0, cum][: i + 1].argmax()
    print(f'  worst drawdown {dd.min():.0f}R (from {str(x.xt.values[max(pk-1,0)])[:10]} to {str(x.xt.values[i])[:10]})')
    w = (t.Rn > 0).values; run = mx = 0
    for z in w:
        run = 0 if z else run + 1; mx = max(mx, run)
    print(f'  longest losing run {mx} trades')
    m = monthly(t); print(f'  months positive {(m>0).mean()*100:.0f}% ({(m>0).sum()} of {len(m)}); median month {m.median():+.1f}R; worst month {m.min():+.0f}R; best {m.max():+.0f}R; losing months in a row max {max(len(list(g)) for k, g in __import__("itertools").groupby(m.values <= 0) if k)}')
    s = np.sort(t.Rn.values)[::-1]
    print(f'  without best 5: {s[5:].sum():+.0f}R ({s[5:].mean():+.3f}) | best 10: {s[10:].sum():+.0f}R ({s[10:].mean():+.3f}) | best 20: {s[20:].sum():+.0f}R ({s[20:].mean():+.3f}) | best trade {s[0]:+.0f}R; top 1% = {s[:len(s)//100].sum():+.0f}R')
    s2 = np.sort(b.Rn.values)[::-1]
    print(f'  2024-26 ({b.Rn.sum():+.0f}R) without best 5: {s2[5:].sum():+.0f}R | best 10: {s2[10:].sum():+.0f}R | best 20: {s2[20:].sum():+.0f}R')
    lo, hi, p = boot(m); m2 = m[m.index >= '2024-01']; lo2, hi2, p2 = boot(m2)
    print(f'  bootstrap by month: total 5-95% {lo:+.0f}..{hi:+.0f}R, chance <=0 {p:.1f}% | 2024-26: {lo2:+.0f}..{hi2:+.0f}R, chance <=0 {p2:.1f}%')
    pm = t.groupby([t.st.dt.to_period('M'), 'sym']).Rn.sum().unstack().reindex(m.index).fillna(0.0)
    cm = pm.corr().values; off = cm[np.triu_indices(len(cm), 1)]
    nl = (pm < 0).sum(1); act = (pm != 0).sum(1)
    print(f'  across coins (monthly R): mean pairwise correlation {off.mean():+.2f} (min {off.min():+.2f}, max {off.max():+.2f}); months when >=7 of the coins that traded lost: {((nl >= 7)).sum()} of {len(pm)};'
          f' months when >=70% of active coins lost: {(nl/act.clip(lower=1) >= 0.7).sum()}; when >=70% won: {((pm>0).sum(1)/act.clip(lower=1) >= 0.7).sum()}')
    wk = t.groupby([t.st.dt.to_period('W'), 'sym']).Rn.sum().unstack().fillna(0.0); cw = wk.corr().values
    print(f'  weekly R mean pairwise correlation {cw[np.triu_indices(len(cw),1)].mean():+.2f}; worst week {wk.sum(1).min():+.0f}R, worst month {pm.sum(1).min():+.0f}R')
    print('  by coin:', ' '.join(f"{s[:-4]} {g.Rn.mean():+.2f}({len(g)})" for s, g in t.groupby('sym')))
    print('  by coin 2024-26:', ' '.join(f"{s[:-4]} {g.Rn.mean():+.2f}({len(g)})" for s, g in b.groupby('sym')))
for name, em, thr in [('owner mechanics (resting order filled on a touch, free entry)', 2, 0.0), ('resting order must be traded through by 0.05%', 2, 0.0005), ('market at next open, 0.14% each way', 1, 0.0)]:
    t = combined(em, thr); report(t, name)
    t.to_csv(HERE + f'trades_combined_e{em}_{int(thr*1e4)}.csv', index=False)
t = combined(2, 0.0, kw=dict(FULL, vol=True)); report(t, 'owner mechanics + VOL as well')
