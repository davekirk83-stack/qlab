"""s3: overlap with the plain prior-day-high (PDH) book, combined one-position-per-coin books, concentration, by year, months positive,
and the multiple-testing simulations."""
import sys, numpy as np, pandas as pd
sys.path.insert(0, '/home/claude/qlab/runs/research/checker500')
import s1_repro as s1
from lib500 import *
CL = ['RET_top_firstbar', 'RET_top_anybar', 'RET', 'FBD', 'RND_new24', 'SWG_new24']
M = {}; T = {}
for sym in MAIN + UNSEEN:
    m, out, S = s1.build(sym); M[sym] = m
    for nm, t in out.items(): T.setdefault(nm, []).append(t)
T = {k: pd.concat(v, ignore_index=True) for k, v in T.items()}
def comb(nm):
    fr = []
    for sym in MAIN + UNSEEN:
        m = M[sym]; a = s1.RAW[(sym, 'PDH')]; b = s1.RAW[(sym, nm)]
        K = np.r_[a[0][a[5]], b[0][b[5]]]; src = np.r_[np.zeros(a[5].sum(), int), np.ones(b[5].sum(), int)]
        o = np.lexsort((src, K)); K = K[o]; src = src[o]
        cat = lambda i: np.r_[a[i][a[5]], b[i][b[5]]][o]
        keep = greedy(K, cat(4), np.ones(len(K), bool)); SD = np.ones(len(K), np.int64)
        t = frame(m, K, SD, cat(1), cat(2), cat(3), cat(4), keep, nm); t['src'] = src[keep]; fr.append(t)
    return pd.concat(fr, ignore_index=True)
def desc(t):
    dd, run = dd_stats(t); l = t[t.t >= MID]
    return f"{len(t):5d} trades  {t.R.mean():+.3f}R  total {t.R.sum():+7.1f}R | 2024-26 {len(l):4d} {l.R.mean():+.3f}R total {l.R.sum():+6.1f}R | worst drawdown {dd:5.1f}R | longest losing run {run}"
P = T['PDH']; print('4. OVERLAP WITH THE PRIOR-DAY-HIGH BOOK (all ten coins)\n PDH book alone:            ' + desc(P))
pm = P.R.groupby(P.t.dt.to_period('M')).sum(); allm = pd.period_range('2020-01', '2026-11', freq='M')
pdays = set(zip(P.sym, P.t.dt.date))
for nm in CL:
    t = T[nm]; same = np.mean([(s, d) in pdays for s, d in zip(t.sym, t.t.dt.date)])
    # entered while a PDH-book trade is open in that coin
    inpos = 0
    for sym, g in t.groupby('sym'):
        p = P[P.sym == sym]; i = np.searchsorted(p.k.values, g.k.values, side='right') - 1
        inpos += ((i >= 0) & (p.kx.values[np.maximum(i, 0)] >= g.k.values)).sum()
    cm = t.R.groupby(t.t.dt.to_period('M')).sum(); x = pd.DataFrame(dict(a=pm, b=cm)).reindex(allm).fillna(0)
    c = comb(nm); added = c[c.src == 1]
    print(f"\n {nm}: own book {desc(t)}\n   same coin+day as a PDH-book trade {same:.0%}; entered while a PDH-book trade is open in that coin {inpos / len(t):.0%}; monthly R correlation with PDH book {x.a.corr(x.b):+.2f}")
    print(f"   COMBINED (PDH + this, one position a coin): {desc(c)}\n   change vs PDH alone: trades {len(c) - len(P):+d}, total {c.R.sum() - P.R.sum():+.1f}R, 2024-26 total {c[c.t >= MID].R.sum() - P[P.t >= MID].R.sum():+.1f}R;  trades taken from this setup {len(added)} at {added.R.mean() if len(added) else 0:+.2f}R")
    for lab, coins in (('main', MAIN), ('unseen', UNSEEN)):
        cc = c[c.sym.isin(coins)]; pp = P[P.sym.isin(coins)]
        print(f"     {lab:6s} combined {len(cc)} {cc.R.mean():+.3f}R tot {cc.R.sum():+.0f}R (2024-26 {cc[cc.t >= MID].R.sum():+.0f}R)  vs PDH alone {len(pp)} {pp.R.mean():+.3f}R tot {pp.R.sum():+.0f}R (2024-26 {pp[pp.t >= MID].R.sum():+.0f}R)")
print('\n5. CONCENTRATION')
for nm in ['PDH'] + CL:
    t = T[nm]; print(f"\n {nm}")
    for lab, coins in (('all 10', MAIN + UNSEEN), ('main', MAIN), ('unseen', UNSEEN)):
        g = t[t.sym.isin(coins)]; r = np.sort(g.R.values)[::-1]; mo = g.R.groupby(g.t.dt.to_period('M')).sum()
        print(f"   {lab:6s} {len(g)} trades, total {r.sum():+.0f}R ({r.mean():+.2f}R), win {np.mean(r > 0):.0%}, median {np.median(r):+.2f}R | without best 5: {r[5:].mean():+.2f}R, best 10: {r[10:].mean():+.2f}R, best 20: {r[20:].mean():+.2f}R"
              f" | months positive {np.mean(mo > 0):.0%} of {len(mo)} with trades ({(mo.reindex(allm).fillna(0) > 0).mean():.0%} of all 83)")
    for lab, coins in (('all 10', MAIN + UNSEEN), ('main', MAIN), ('unseen', UNSEEN)):
        g = t[t.sym.isin(coins)]; y = g.groupby(g.t.dt.year).R.agg(['count', 'mean'])
        print(f"   by year {lab:6s} " + ' | '.join(f"{i} {r['mean']:+.2f} ({int(r['count'])})" for i, r in y.iterrows()))
    y = t.groupby('sym').R.agg(['count', 'mean']); print('   by coin ' + ' | '.join(f"{i[:-4]} {r['mean']:+.2f} ({int(r['count'])})" for i, r in y.iterrows()))
print('\n6. MULTIPLE TESTING: how often does a RANDOM subset of the base (same number of trades in each sample) meet the owner\'s IMPROVED rule?')
rng = np.random.default_rng(6)
for base, nm in (('RET', 'RET_top_firstbar'), ('RND', 'RND_new24'), ('SWG', 'SWG_new24')):
    b4 = four(T[base]); c4 = four(T[nm]); passes = 0; beat = 0; NS = 20000
    bu = T[base][~T[base].sym.isin(MAIN)]; late = (bu.t >= MID).values; frac = len(c4[2]) / len(b4[2])
    for _ in range(NS):
        a = rng.choice(b4[0].R.values, len(c4[0]), replace=False).mean(); b = rng.choice(b4[1].R.values, len(c4[1]), replace=False).mean()
        sel = rng.random(len(bu)) < frac; u = bu.R.values[sel].mean(); u2 = bu.R.values[sel & late].mean()
        ok = a > max(0, b4[0].R.mean()) and b > max(0, b4[1].R.mean()) and u > max(0, b4[2].R.mean()) and u2 > max(0, b4[3].R.mean()); passes += ok
        beat += ok and a >= c4[0].R.mean() and b >= c4[1].R.mean() and u >= c4[2].R.mean() and u2 >= c4[3].R.mean()
    real_ok = all(x.R.mean() > max(0, y.R.mean()) for x, y in zip(c4, b4))
    print(f" {nm}: real meets the rule: {real_ok}; a random subset meets it {passes / NS:.1%} of the time; and matches the real size in all four {beat / NS:.2%}")
R2 = pd.read_pickle(HERE + 'ctl_s2.pkl')
for nm in ('FBD',):
    r = R2[(nm, 0)]; me = sum(r[c][0] - r[c][2] for c in MAIN) / np.maximum(sum(r[c][1] - r[c][3] for c in MAIN), 1); ml = sum(r[c][2] for c in MAIN) / sum(r[c][3] for c in MAIN)
    ua = sum(r[c][0] for c in UNSEEN) / sum(r[c][1] for c in UNSEEN); ul = sum(r[c][2] for c in UNSEEN) / sum(r[c][3] for c in UNSEEN)
    print(f" {nm}: its rule was only 'positive in all four' (its base, the short, is negative). Random trend-state longs of the same count are positive in all four {np.mean((me > 0) & (ml > 0) & (ua > 0) & (ul > 0)):.1%} of the time"
          f" (each: {np.mean(me > 0):.0%}, {np.mean(ml > 0):.0%}, {np.mean(ua > 0):.0%}, {np.mean(ul > 0):.0%})")
