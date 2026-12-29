"""s2: random-entry control. 1,000 random portfolios per claim, matched trade-for-trade on coin and calendar year, drawn from bars
where BOTH filters are on (daily trend up, 4h swings rising); each random trade gets the matching real trade's stop size expressed as a
multiple of the wide-stop floor (0.35 x 14-day range), same fee, same trailing exit, one position per coin.
Control 2 (harder): the random bar must also be on the same KIND of day, after the day's break (breakout day for A and C, breakdown day for B)."""
import sys, numpy as np, pandas as pd
sys.path.insert(0, '/home/claude/qlab/runs/research/checker500')
from lib500 import *
from numba import njit, prange
COST = 0.0014; NP = 1000


@njit(parallel=True, cache=True)
def ctl(o, h, l, c, TL, adr, pool, ps, pl, mult, U, late_bar, cost, maxbars):
    P, n = U.shape; S = np.zeros(P); Nn = np.zeros(P); S2 = np.zeros(P); N2 = np.zeros(P)
    for p in prange(P):
        ks = np.empty(n, np.int64)
        for i in range(n): ks[i] = pool[ps[i] + int(U[p, i] * pl[i])]
        order = np.argsort(ks); busy = -1
        for q in range(n):
            i = order[q]; k = ks[i]
            if k <= busy: continue
            e = c[k]; rp = mult[i] * 0.35 * adr[k]
            if rp < 0.003: rp = 0.003
            if rp > 0.06: rp = 0.06
            risk = rp * e; st = e - risk; armed = False; px = np.nan; j = k
            for j in range(k + 1, k + maxbars + 1):
                if l[j] <= st: px = min(st, o[j]); break
                if not armed and h[j] >= e + risk: armed = True
                if armed:
                    lv = TL[j] * 0.999
                    if lv == lv and lv > st and lv < c[j]: st = lv
            if px != px: px = c[j]
            r = (px - e) / risk - cost * (e + px) / risk
            S[p] += r; Nn[p] += 1; busy = j
            if k >= late_bar: S2[p] += r; N2[p] += 1
    return S, Nn, S2, N2


T = pd.read_pickle(HERE + 'trades_s1.pkl'); rng = np.random.default_rng(500)
CLAIMS = [('PDH', 'bo'), ('RET', 'bo'), ('RET_top_firstbar', 'bo'), ('RET_top_anybar', 'bo'), ('FBD', 'bd'), ('RND', 'bo'), ('RND_new24', 'bo'), ('SWG', 'bo'), ('SWG_new24', 'bo')]
res = {(nm, c2): {} for nm, _ in CLAIMS for c2 in (0, 1)}
for sym in MAIN + UNSEEN:
    m = Mkt(load_crypto(sym), sym, 90); N = m.N
    adrb = np.nan_to_num(m.adr[m.did]); elig = m.up & m.bull & np.isfinite(m.ATR) & (adrb > 0) & (np.arange(N) + 2880 < N)
    bh, r1, r2, bl, s1, s2, fb, fu, fbl, fuh = m.scan(np.nan_to_num(0.002 * m.PDH))
    after_bo = (bh[m.did] >= 0) & (np.arange(N) > bh[m.did]); after_bd = (bl[m.did] >= 0) & (np.arange(N) > bl[m.did])
    late_bar = int(np.searchsorted(m.tt, MID))
    for nm, kind in CLAIMS:
        t = T[nm]; t = t[t.sym == sym]
        for c2 in (0, 1):
            msk = elig & ((after_bo if kind == 'bo' else after_bd) if c2 else True)
            yrs = pd.DatetimeIndex(t.t).year.values; pool = []; ps = np.zeros(len(t), np.int64); pl = np.zeros(len(t), np.int64); off = {}; cur = 0
            for y in np.unique(yrs):
                b = np.flatnonzero(msk & (m.year == y)); off[y] = (cur, len(b)); pool.append(b); cur += len(b)
            pool = np.concatenate(pool) if pool else np.zeros(0, np.int64)
            for i, y in enumerate(yrs): ps[i], pl[i] = off[y]
            assert (pl > 0).all()
            U = rng.random((NP, len(t)))
            res[(nm, c2)][sym] = ctl(m.O, m.H, m.L, m.C, m.TL, adrb, pool, ps, pl, np.ascontiguousarray(t.mult.values), U, late_bar, COST, 2880)
    print('done', sym, flush=True)
pd.to_pickle(res, HERE + 'ctl_s2.pkl')


def line(nm, c2, coins):
    t = T[nm]; t = t[t.sym.isin(coins)]; r = res[(nm, c2)]
    S = sum(r[c][0] for c in coins); Nn = sum(r[c][1] for c in coins); S2 = sum(r[c][2] for c in coins); N2 = sum(r[c][3] for c in coins)
    real = t.R.mean(); real2 = t[t.t >= MID].R.mean(); cm = S / Nn; cm2 = S2 / np.maximum(N2, 1)
    # also total R comparison (random portfolios lose a few trades to overlap)
    return (f"real {real:+.2f}R ({len(t)})  control {cm.mean():+.2f}R (5-95%: {np.percentile(cm, 5):+.2f}..{np.percentile(cm, 95):+.2f}, {Nn.mean():.0f} trades)  pctile {(cm < real).mean() * 100:5.1f}"
            f" | 2024-26 real {real2:+.2f}R ({(t.t >= MID).sum()})  control {cm2.mean():+.2f}R  pctile {(cm2 < real2).mean() * 100:5.1f}")


for c2, title in ((0, 'CONTROL 1: random bars with both filters on (coin, year matched)'), (1, 'CONTROL 2: as control 1 but only bars AFTER the break on the same kind of day (breakout day; breakdown day for FBD)')):
    print('\n' + title)
    for nm, _ in CLAIMS:
        print(f" {nm}\n    main   {line(nm, c2, MAIN)}\n    unseen {line(nm, c2, UNSEEN)}\n    all 10 {line(nm, c2, MAIN + UNSEEN)}")
