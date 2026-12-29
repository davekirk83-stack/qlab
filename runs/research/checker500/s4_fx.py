"""s4: claim D on REAL FX prices, ten pairs. All thresholds in units of the pair's own 14-day average daily range (ADR, price units,
completed days only): retest tolerance 0.05 ADR, wide-stop floor 0.35 ADR, risk allowed 0.075 - 1.5 ADR, trail buffer 0.025 ADR
(= the crypto 0.2% / 0.35x / 0.3%-6% / 0.1% at crypto's ~4% daily range). Stops: break = level -/+ 1 ATR(14,15m); retest = level -/+ 0.5 ATR.
Longs: first close of the UTC day above yesterday's high, daily trend up + 4h swings rising. Shorts: exact mirror.
Costs 0.005% a side + 0.005% of position per calendar day held. Exit: trail on 4h swings once 1R up, 2880 bars (30 trading days) limit."""
import sys, numpy as np, pandas as pd
sys.path.insert(0, '/home/claude/qlab/runs/research/checker500')
from lib500 import *
from numba import njit, prange
COST = float(sys.argv[1]) if len(sys.argv) > 1 else 0.00005; FIN = 0.00005; NP = 1000; Y20 = np.datetime64('2020-01-01')
PAIRS = FX5 + FX10; OWN4 = ['EURUSD', 'GBPUSD', 'USDJPY', 'AUDUSD']


@njit(parallel=True, cache=True)
def ctl(o, h, l, c, tday, TL, TH, adr, buf, sd, pool, ps, pl, mult, U, split_bar, cost, fin, maxbars):
    P, n = U.shape; S = np.zeros(P); Nn = np.zeros(P); S2 = np.zeros(P); N2 = np.zeros(P)
    for p in prange(P):
        ks = np.empty(n, np.int64)
        for i in range(n): ks[i] = pool[ps[i] + int(U[p, i] * pl[i])]
        order = np.argsort(ks); busy = -1
        for q in range(n):
            i = order[q]; k = ks[i]
            if k <= busy: continue
            e = c[k]; risk = mult[i] * 0.35 * adr[k]
            if risk < 0.075 * adr[k]: risk = 0.075 * adr[k]
            if risk > 1.5 * adr[k]: risk = 1.5 * adr[k]
            st = e - sd * risk; armed = False; px = np.nan; j = k
            for j in range(k + 1, k + maxbars + 1):
                if sd == 1:
                    if l[j] <= st: px = min(st, o[j]); break
                    if not armed and h[j] >= e + risk: armed = True
                    if armed:
                        lv = TL[j] - buf[j]
                        if lv == lv and lv > st and lv < c[j]: st = lv
                else:
                    if h[j] >= st: px = max(st, o[j]); break
                    if not armed and l[j] <= e - risk: armed = True
                    if armed:
                        lv = TH[j] + buf[j]
                        if lv == lv and lv < st and lv > c[j]: st = lv
            if px != px: px = c[j]
            r = sd * (px - e) / risk - (cost * (e + px) + fin * e * (tday[j] - tday[k])) / risk
            S[p] += r; Nn[p] += 1; busy = j
            if k >= split_bar: S2[p] += r; N2[p] += 1
    return S, Nn, S2, N2


rng = np.random.default_rng(4); TR = []; CT = {}
for pair in PAIRS:
    m = Mkt(load_fx(pair), pair, 80); N = m.N; adrb = np.nan_to_num(m.adr_abs[m.did]); buf = 0.025 * adrb
    bh, r1, r2, bl, s1, s2, fb, fu, fbl, fuh = m.scan(np.nan_to_num(0.05 * m.adr_abs))
    base_ok = np.isfinite(m.ATR) & (adrb > 0) & (np.arange(N) + 2880 < N); split_bar = int(np.searchsorted(m.tt, Y20))
    for sd, trend in ((1, m.up & m.bull), (-1, m.dn & m.bear)):
        for setup, days, lvl, mult_atr in (('BRK', bh if sd == 1 else bl, m.PDH if sd == 1 else m.PDL, 1.0), ('RET', r1 if sd == 1 else s1, m.PDH if sd == 1 else m.PDL, 0.5)):
            d = np.flatnonzero(days >= 0); K = days[d].astype(np.int64); e = m.C[K]; ST = lvl[d] - sd * mult_atr * m.ATR[K]
            risk = np.maximum(sd * (e - ST), 0.35 * adrb[K]); wide = e - sd * risk; SD = np.full(len(K), sd, np.int64)
            R, G, KX = engine(m.O, m.H, m.L, m.C, m.tday, m.TL, m.TH, K, SD, wide, buf, COST, FIN, 2880)
            ra = risk / np.where(adrb[K] > 0, adrb[K], np.nan)
            ok = trend[K] & base_ok[K] & (ra >= 0.075) & (ra <= 1.5) & ~np.isnan(R)
            keep = greedy(K, KX, ok); t = frame(m, K, SD, wide, R, G, KX, keep, setup); t['mult'] = (ra / 0.35)[keep]; t['hold'] = (m.tday[KX] - m.tday[K])[keep]; TR.append(t)
            # matched random control
            yrs = pd.DatetimeIndex(t.t).year.values; pool = []; ps = np.zeros(len(t), np.int64); pl = np.zeros(len(t), np.int64); off = {}; cur = 0
            for y in np.unique(yrs):
                b = np.flatnonzero(trend & base_ok & (m.year == y)); off[y] = (cur, len(b)); pool.append(b); cur += len(b)
            for i, y in enumerate(yrs): ps[i], pl[i] = off[y]
            if len(t):
                CT[(pair, sd, setup)] = ctl(m.O, m.H, m.L, m.C, m.tday, m.TL, m.TH, adrb, buf, sd, np.concatenate(pool), ps, pl, np.ascontiguousarray(t.mult.values), rng.random((NP, len(t))), split_bar, COST, FIN, 2880)
    print('done', pair, flush=True)
T = pd.concat(TR, ignore_index=True); T['dirn'] = np.where(T.sd == 1, 'long', 'short'); T['yr'] = T.t.dt.year; pd.to_pickle(T, HERE + f'trades_fx_{COST}.pkl')
print(f"\nCOST {COST * 100:.4f}% a side, financing {FIN * 100:.3f}% a day. average stop {T.risk.mean() * 100:.2f}% of price; cost of a round trip = {2 * COST / T.risk.mean():.3f}R; average hold {T.hold.mean():.1f} days, financing {FIN * T.hold.mean() / T.risk.mean():.3f}R a trade")
def ctline(pairs, sds, setup, period):
    S = 0; Nn = 0
    for p in pairs:
        for sd in sds:
            if (p, sd, setup) not in CT: continue
            a, b, a2, b2 = CT[(p, sd, setup)]
            if period == 'all': S = S + a; Nn = Nn + b
            elif period == 'late': S = S + a2; Nn = Nn + b2
            else: S = S + a - a2; Nn = Nn + b - b2
    return S / np.maximum(Nn, 1)
def row(lab, pairs, sds, setup, period):
    t = T[T.sym.isin(pairs) & T.sd.isin(sds) & (T.tag == setup)]
    if period == 'late': t = t[t.t >= Y20]
    if period == 'early': t = t[t.t < Y20]
    if len(t) == 0: return f"  {lab:42s} n=0"
    cm = ctline(pairs, sds, setup, period); mo = t.R.groupby(t.t.dt.to_period('M')).sum(); tm = mo.mean() / mo.std() * len(mo) ** .5; r = np.sort(t.R.values)[::-1]
    return (f"  {lab:42s} {len(t):5d} trades  net {t.R.mean():+.3f}R (gross {t.G.mean():+.3f}R) total {t.R.sum():+7.1f}R win {np.mean(t.R > 0):.0%} month-t {tm:+.1f} | random control {cm.mean():+.3f}R (5-95% {np.percentile(cm, 5):+.2f}..{np.percentile(cm, 95):+.2f}) pctile {(cm < t.R.mean()).mean() * 100:5.1f}"
            f" | without best 5 {r[5:].mean():+.3f}R, best 10 {r[10:].mean():+.3f}R")
for setup, nm in (('BRK', 'PLAIN BREAK of the prior-day high/low'), ('RET', 'RETEST version')):
    print(f"\n===== {nm} =====")
    print(row("owner's 4 pairs 2020-26, LONG (his claim)", OWN4, [1], setup, 'late')); print(row("owner's 4 pairs 2020-26, SHORT", OWN4, [-1], setup, 'late')); print(row("owner's 4 pairs 2020-26, both", OWN4, [1, -1], setup, 'late'))
    print(row('all ten pairs 2020-26, long', PAIRS, [1], setup, 'late')); print(row('all ten pairs 2020-26, short', PAIRS, [-1], setup, 'late')); print(row('all ten pairs 2020-26, both', PAIRS, [1, -1], setup, 'late'))
    print(row('six pairs the owner did NOT use 2020-26, both', [p for p in PAIRS if p not in OWN4], [1, -1], setup, 'late'))
    print(row('OUT OF SAMPLE five long pairs 2012-19, long', FX10, [1], setup, 'early')); print(row('OUT OF SAMPLE five long pairs 2012-19, short', FX10, [-1], setup, 'early')); print(row('OUT OF SAMPLE five long pairs 2012-19, both', FX10, [1, -1], setup, 'early'))
    ex = T[~((T.sym == 'EURCHF') & (T.t >= np.datetime64('2014-12-15')) & (T.t < np.datetime64('2015-02-01')))]
    e2 = ex[ex.sym.isin(FX10) & (ex.t < Y20) & (ex.tag == setup)]; print(f"     (same, leaving out EURCHF around the Jan 2015 franc shock: {len(e2)} trades {e2.R.mean():+.3f}R)")
    print(row('five long pairs 2020-26, both', FX10, [1, -1], setup, 'late')); print(row('EVERYTHING (ten pairs, all years, both)', PAIRS, [1, -1], setup, 'all'))
    t = T[T.tag == setup]
    print('  by year (all pairs available that year; long | short):')
    for y, g in t.groupby('yr'):
        a = g[g.sd == 1]; b = g[g.sd == -1]; print(f"    {y}: all {len(g):4d} {g.R.mean():+.2f}R | long {len(a):4d} {a.R.mean() if len(a) else 0:+.2f}R | short {len(b):4d} {b.R.mean() if len(b) else 0:+.2f}R")
    yy = t.groupby('yr').R.mean(); print(f"  years positive: {(yy > 0).sum()} of {len(yy)}")
    print('  by pair (2012-19 | 2020-26; trades, net R):')
    for p in PAIRS:
        g = t[t.sym == p]; a = g[g.t < Y20]; b = g[g.t >= Y20]; l = g[g.sd == 1]; s = g[g.sd == -1]
        print(f"    {p}: " + (f"{len(a):4d} {a.R.mean():+.2f}R" if len(a) else '   -        ') + f" | {len(b):4d} {b.R.mean():+.2f}R | long {len(l)} {l.R.mean():+.2f}R, short {len(s)} {s.R.mean():+.2f}R")
