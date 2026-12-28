"""Explain the gap between my rebuild and the owner's engine: change one build choice at a time."""
import numpy as np, pandas as pd, sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import core
from core import load, levels, tox, cpi_mask, gate200, ladder, COST
d = load(); arr = (d.open.values, d.high.values, d.low.values, d.close.values); n = len(d)
T, sign, rank, cool = tox(d); FL = (np.nan_to_num(rank) >= 0.8) & (np.nan_to_num(sign) < 0) & ~cool
G = gate200(d); CPI = cpi_mask(d)

def build(expiry=True, pick='high'):
    core.LIFE = 2880 if expiry else 10**7
    lv = levels(d); L, S = lv['L'], lv['S']
    Lt = L[L.touch < 10**9]
    if pick == 'high': Lt = Lt.sort_values(['touch', 'lv'], ascending=[True, False])
    elif pick == 'low': Lt = Lt.sort_values(['touch', 'lv'], ascending=[True, True])
    else: Lt = Lt.sort_values(['touch', 'i'], kind='stable')          # earliest-created level first
    ev = []; seen = set()
    for j, x, li in zip(Lt.touch.values, Lt.lv.values, Lt.index.values):
        if j < 2000: continue
        t = j - 1
        a = (L.born.values <= t) & (L.dead.values > t) & (L.lv.values < x) & (L.lv.values > x * 0.9)
        b = (S.born.values <= t) & (S.dead.values > t) & (S.lv.values > x) & (S.lv.values < x * 1.1)
        if not a.any() or not b.any() or CPI[j]: continue
        ev.append((j, x))
    return pd.DataFrame(ev, columns=['j', 'lv'])          # NOT de-duplicated yet (owner filters first, then keeps first per bar)

def single(j, L, late=False):
    o, h, l, c = arr; stop = L * .96; q = .5 / L; cost = .5; proc = 0.; f2 = tp1 = False; end = min(j + 288, n - 1)
    for k in range(j, end + 1):
        if not f2 and (late or not tp1) and l[k] <= L * .99: f2 = True; q += .5 / L; cost += .5 * .99   # owner's unit: half a coin per rung
        if l[k] <= stop: return (proc + q * stop * (1 - COST) - cost) * 100
        if k > j:
            if not tp1 and h[k] >= L * 1.01: tp1 = True; proc += q / 2 * L * 1.01; q /= 2
            if h[k] >= L * 1.03: return (proc + q * L * 1.03 - cost) * 100          # owner: +3% leg does not need the +1% leg first (same thing)
    return (proc + q * c[end] * (1 - COST) - cost) * 100

def st(nm, x, t):
    x = np.array(x); cs = np.cumsum(x); dd = (cs - np.maximum.accumulate(cs)).min(); h = len(x) // 2
    yr = pd.Series(x, index=pd.DatetimeIndex(t).year).groupby(level=0).sum()
    print(f'{nm:58s} n {len(x):5d} mean {x.mean():+.3f} tot {x.sum():+7.1f} halves {x[:h].mean():+.2f}/{x[h:].mean():+.2f} fall {dd:+7.1f} | ' + ' '.join(f'{y%100}:{v:+.0f}' for y, v in yr.items()))
    return x.sum()

for expiry, pick, late in ((True, 'high', False), (True, 'high', True), (True, 'first', True), (True, 'low', True), (False, 'high', True), (False, 'first', True)):
    e0 = build(expiry, pick)
    tag = f"30d-expiry={expiry} level-kept={pick} late-rung2={late}"
    res = {}
    for nm, keep in (('no filter', np.ones(len(e0), bool)), ('filter', ~FL[e0.j.values - 1])):
        e = e0[keep].drop_duplicates('j', keep='first')
        # ladder, one per 24h (owner: next allowed when j > busy = j0+96)
        xs = []; ts = []; busy = -1
        for j, L in e.values:
            j = int(j)
            if j <= busy: continue
            xs.append(ladder(arr, j, L)[0]); ts.append(d.index[j]); busy = j + 96
        a = st(f'LADDER {tag} {nm}', xs, ts)
        g = e[G[e.j.values]]
        b = st(f'SINGLE {tag} {nm}', [single(int(j), L, late) for j, L in g.values], d.index[g.j.values.astype(int)])
        res[nm] = (a, b)
    print(f"   -> filter effect: ladder {res['filter'][0]-res['no filter'][0]:+.1f}, single {res['filter'][1]-res['no filter'][1]:+.1f}\n")
