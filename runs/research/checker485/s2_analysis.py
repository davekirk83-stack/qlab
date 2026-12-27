import numpy as np, pandas as pd, time
from lib import *
t0 = time.time()
rng = np.random.default_rng(485)
MS = {mk: Mkt(mk, 'daily') for mk in SYMS}
R = lambda mk, T, **k: run(MS[mk], T, reenter_same_day=True, **k).assign(mkt=mk)
pool = lambda T, **k: pd.concat([R(mk, T, **k) for mk in SYMS])
A = pool('15:40'); B = pool('15:58'); C = pool('15:55')

print('### A. every minute 15:30..16:00 pooled (shows how bumpy the curve is)')
for k in range(0, 31):
    T = add_min('15:30', k); t = pool(T)
    h2 = t[t.ed >= SPLIT]; h1 = t[t.ed < SPLIT]
    per = ' '.join(f'{mk} {t[t.mkt==mk].net.sum():+6.1f}' for mk in SYMS)
    print(f'  {T} n{len(t):4d} avg {t.net.mean():+.3f} tot {t.net.sum():+6.1f} | h1 {h1.net.sum():+6.1f} h2 {h2.net.sum():+6.1f} | {per}')

def decomp(A, B, lab):
    print(f'\n### B. decomposition {lab}  (B minus A, net % points summed)')
    rows = []
    for nm, f in [('ALL', lambda t: t), ('H1', lambda t: t[t.ed < SPLIT]), ('H2', lambda t: t[t.ed >= SPLIT])] + \
                 [(mk, (lambda mk: lambda t: t[t.mkt == mk])(mk)) for mk in SYMS]:
        a = f(A); b = f(B)
        m = a.merge(b, on=['mkt', 'ed'], suffixes=('_a', '_b'))
        ent = ((m.x_a / m.e_b - m.x_a / m.e_a) * 100).sum()
        ext = ((m.x_b / m.e_b - m.x_a / m.e_b) * 100).sum()
        cst = -(NIGHT * (m.nights_b - m.nights_a)).sum()
        ka = set(zip(a.mkt, a.ed)); kb = set(zip(b.mkt, b.ed)); kc = set(zip(m.mkt, m.ed))
        ao = a[[k not in kc for k in zip(a.mkt, a.ed)]]; bo = b[[k not in kc for k in zip(b.mkt, b.ed)]]
        tot = b.net.sum() - a.net.sum()
        print(f'  {nm:4s} total diff {tot:+6.1f} = common-day entry {ent:+6.1f} + exit {ext:+6.1f} + nights {cst:+5.1f}'
              f' + set change {bo.net.sum() - ao.net.sum():+6.1f}  [common n{len(m)}, entry drift avg {((m.e_b/m.e_a-1)*100).mean():+.4f}%,'
              f' same exit day {int((m.xd_a==m.xd_b).sum())}; A-only n{len(ao)} avg {ao.net.mean():+.3f} sum {ao.net.sum():+.1f}; B-only n{len(bo)} avg {bo.net.mean():+.3f} sum {bo.net.sum():+.1f}]')
    return
decomp(A, B, '15:58 minus 15:40'); decomp(A, C, '15:55 minus 15:40')

def boot(A, B, lab, n=20000):
    out = []
    for nm, f in [('ALL', lambda t: t), ('H1', lambda t: t[t.ed < SPLIT]), ('H2', lambda t: t[t.ed >= SPLIT]),
                  ('ex-2020', lambda t: t[t.ed.dt.year != 2020]), ('ex-2020,2022', lambda t: t[~t.ed.dt.year.isin([2020, 2022])])]:
        a = f(A); b = f(B)
        ma = a.groupby(a.ed.dt.to_period('M')).net.agg(['sum', 'count']); mb = b.groupby(b.ed.dt.to_period('M')).net.agg(['sum', 'count'])
        ix = ma.index.union(mb.index); ma = ma.reindex(ix).fillna(0).values; mb = mb.reindex(ix).fillna(0).values
        k = len(ix); s = rng.integers(0, k, (n, k))
        sa, na, sb, nb = ma[s, 0].sum(1), ma[s, 1].sum(1), mb[s, 0].sum(1), mb[s, 1].sum(1)
        dt = sb - sa; dm = sb / nb - sa / na
        d = mb[:, 0] - ma[:, 0]; tt = d.mean() / d.std(ddof=1) * np.sqrt(k)
        q = lambda v: np.percentile(v, [2.5, 5, 50, 95, 97.5])
        print(f'  {lab} {nm:13s} months {k:3d} total diff {mb[:,0].sum()-ma[:,0].sum():+6.1f} 95% [{q(dt)[0]:+6.1f},{q(dt)[4]:+6.1f}] 90% [{q(dt)[1]:+6.1f},{q(dt)[3]:+6.1f}] P(diff<=0) {np.mean(dt<=0):.3f}'
              f' | per-trade diff {mb[:,0].sum()/mb[:,1].sum()-ma[:,0].sum()/ma[:,1].sum():+.3f} 95% [{q(dm)[0]:+.3f},{q(dm)[4]:+.3f}] | monthly paired t {tt:+.2f}')
print('\n### C. month-block bootstrap (20000 resamples of entry months, pooled markets together)')
boot(A, B, '15:58-15:40'); boot(A, C, '15:55-15:40'); boot(A, pool('15:50'), '15:50-15:40'); boot(A, pool('16:00'), '16:00-15:40')
for mk in SYMS:
    boot(A[A.mkt == mk], B[B.mkt == mk], f'{mk} 15:58-15:40')

print('\n### D. direct drift 15:40 -> 15:58 on days with IBS(15:40)<0.20 (all such days, regardless of position)')
allr = []
for mk, M in MS.items():
    p1, p2 = M.at('15:40'), M.at('15:58'); hi, lo = M.hl_to('15:40'); ibs = (p1 - lo) / (hi - lo)
    r = ((p2 / p1 - 1) * 100)
    d = pd.DataFrame({'r': r, 'sig': ibs < 0.2, 'mkt': mk}).dropna(); d['day'] = d.index; allr.append(d)
    s = d[d.sig].r; o = d[~d.sig].r
    print(f'  {mk} signal days n{len(s)} mean {s.mean():+.4f}% t {s.mean()/s.std()*np.sqrt(len(s)):+.2f} share down {np.mean(s<0):.2f} | other days n{len(o)} mean {o.mean():+.4f}%')
allr = pd.concat(allr); s = allr[allr.sig]
dd = s.groupby('day').r.mean()
print(f'  pooled signal-day drift (one obs per day, n{len(dd)}): mean {dd.mean():+.4f}% t {dd.mean()/dd.std()*np.sqrt(len(dd)):+.2f}')
print('  by year (mean drift %, n mkt-days):', ' '.join(f'{y}: {g.r.mean():+.3f} (n{len(g)})' for y, g in s.groupby(s.day.dt.year)))
print('  by half:', ' '.join(f'{nm}: {g.r.mean():+.4f} t {g.groupby("day").r.mean().mean()/g.groupby("day").r.mean().std()*np.sqrt(g.day.nunique()):+.2f}' for nm, g in [('H1', s[s.day < SPLIT]), ('H2', s[s.day >= SPLIT])]))
# exit side: on days when 15:40 price > previous cash high, drift 15:40->15:58
ex = []
for mk, M in MS.items():
    p1, p2 = M.at('15:40'), M.at('15:58'); ph = M.ses['h'].shift(1)
    d = pd.DataFrame({'r': (p2 / p1 - 1) * 100, 'up': p1 > ph}).dropna(); d['day'] = d.index; ex.append(d)
ex = pd.concat(ex); u = ex[ex.up]; du = u.groupby('day').r.mean()
print(f'  exit-type days (15:40 price above prior high): n{len(u)} drift 15:40->15:58 mean {u.r.mean():+.4f}% t(day) {du.mean()/du.std()*np.sqrt(len(du)):+.2f}')

print('\n### E. concentration of the 15:58 minus 15:40 difference')
ya = A.groupby([A.ed.dt.year]).net.sum(); yb = B.groupby([B.ed.dt.year]).net.sum()
print('  by entry year  (15:40 total / 15:58 total / diff):')
for y in ya.index: print(f'    {y}: {ya[y]:+6.1f} / {yb[y]:+6.1f} / {yb[y]-ya[y]:+6.1f}')
for mk in SYMS:
    a = A[A.mkt == mk]; b = B[B.mkt == mk]
    print(f'  {mk} diff by year:', ' '.join(f'{y}:{b[b.ed.dt.year==y].net.sum()-a[a.ed.dt.year==y].net.sum():+.1f}' for y in range(2020, 2027)))
ma = A.groupby(A.ed.dt.to_period('M')).net.sum(); mb = B.groupby(B.ed.dt.to_period('M')).net.sum()
d = mb.sub(ma, fill_value=0).sort_values(ascending=False)
print(f'  months {len(d)}, positive {int((d>0).sum())}, negative {int((d<0).sum())}; total {d.sum():+.1f}')
print('  top 6 months:', ' '.join(f'{k}:{v:+.1f}' for k, v in d.head(6).items()))
print('  worst 6 months:', ' '.join(f'{k}:{v:+.1f}' for k, v in d.tail(6).items()))
print(f'  total without top 3 months {d.iloc[3:].sum():+.1f}; without top 6 {d.iloc[6:].sum():+.1f}; median month {d.median():+.2f}')
# biggest single trades in set-change
m = A.merge(B, on=['mkt', 'ed'], how='outer', suffixes=('_a', '_b'), indicator=True)
bo = m[m._merge == 'right_only'].sort_values('net_b'); ao = m[m._merge == 'left_only'].sort_values('net_a')
print('  B-only best 5:', ' '.join(f'{r.mkt} {r.ed.date()} {r.net_b:+.1f}' for r in bo.tail(5).itertuples()))
print('  A-only worst 5:', ' '.join(f'{r.mkt} {r.ed.date()} {r.net_a:+.1f}' for r in ao.head(5).itertuples()))
print('  stops: 15:40', int((A.why=='stop').sum()), f'sum {A[A.why=="stop"].net.sum():+.1f}', '| 15:58', int((B.why=='stop').sum()), f'sum {B[B.why=="stop"].net.sum():+.1f}')

print('\n### F. realism: extra cost at the close, and late dealing')
for nm, t in [('15:58', B), ('15:55', C)]:
    for xc in [0, 0.02, 0.03, 0.05, 0.10]:
        z = t.net - xc; h2 = z[t.ed >= SPLIT]; h1 = z[t.ed < SPLIT]
        print(f'  {nm} extra cost {xc:.2f}%/trade: avg {z.mean():+.3f} tot {z.sum():+6.1f} (vs 15:40 {A.net.sum():+.1f}: diff {z.sum()-A.net.sum():+6.1f}) | h1 {h1.sum():+6.1f} (vs {A[A.ed<SPLIT].net.sum():+.1f}) h2 {h2.sum():+6.1f} (vs {A[A.ed>=SPLIT].net.sum():+.1f})')
print(f'  break-even extra cost per trade, 15:58 vs 15:40: all {(B.net.sum()-A.net.sum())/len(B):.3f}%  h2 {(B[B.ed>=SPLIT].net.sum()-A[A.ed>=SPLIT].net.sum())/len(B[B.ed>=SPLIT]):.3f}%')
for T in ['15:40', '15:55', '15:58']:
    for dl in [0, 1, 2, 3]:
        t = pool(T, delay=dl); h2 = t[t.ed >= SPLIT]; h1 = t[t.ed < SPLIT]
        per = ' '.join(f'{mk} {t[t.mkt==mk].net.sum():+6.1f}' for mk in SYMS)
        print(f'  decide {T} deal {add_min(T, dl)}: n{len(t)} avg {t.net.mean():+.3f} tot {t.net.sum():+6.1f} | h1 {h1.net.sum():+6.1f} h2 {h2.net.sum():+6.1f} | {per}')

print('\n### G. spread by time of day. No index ask files in data_dukas_ask (FX only). IG 5m cache has a spread column for US 500')
try:
    g = pd.read_csv(f'{ROOT}/data_ig_cache/USA500IDXUSD_5m.csv', parse_dates=['ts'])
    g['ny'] = g.ts.dt.tz_convert('America/New_York'); g['hm'] = g.ny.dt.strftime('%H:%M')
    g['pct'] = g.spread / g.close * 100; g['rng'] = (g.high - g.low) / g.close * 100
    g = g[g.ny.dt.weekday < 5]
    print(f'  IG US 500 5-min bars {g.ny.min().date()} to {g.ny.max().date()}')
    for hm in ['14:00', '15:00', '15:30', '15:40', '15:45', '15:50', '15:55', '16:00', '16:05', '16:10', '16:15', '16:30', '17:00']:
        z = g[g.hm == hm]
        print(f'    bar {hm}: n{len(z)} spread median {z.spread.median():.2f} pts mean {z.spread.mean():.2f} p95 {z.spread.quantile(.95):.2f} = {z.pct.median():.4f}% of price; bar range median {z.rng.median():.3f}%')
except Exception as e: print('  IG read failed', e)
print('  Dukascopy minute bar range (high-low, % of price) as a volatility/slippage proxy, full sessions 2020-2026:')
for mk, M in MS.items():
    m = M.m; r = ((m.high - m.low) / m.open * 100)
    hm = m.index.strftime('%H:%M')
    print(f'    {mk}:', ' '.join(f'{t} {r[hm==t].median():.3f}' for t in ['15:00', '15:40', '15:50', '15:55', '15:58', '15:59', '16:00', '16:01']))
    a = (m.open.shift(-1) / m.open - 1).abs() * 100
    print(f'    {mk} median |1-min move| from T:', ' '.join(f'{t} {a[hm==t].median():.3f}' for t in ['15:40', '15:55', '15:58', '15:59', '16:00']))
print('secs', time.time() - t0)
