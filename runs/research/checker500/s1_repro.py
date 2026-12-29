"""s1: reproduce the four-sample tables for A (06b), B (07b), C (02a, 20a) and the PDH book with my own engine; variants for the audits.
Saves trades to trades_s1.pkl and per-coin signal sets to sig_s1.pkl."""
import sys, pickle, numpy as np, pandas as pd
sys.path.insert(0, '/home/claude/qlab/runs/research/checker500')
from lib500 import *
COST = 0.0014; RAW = {}


def build(sym, swing_lag=3, trend_lag=1, entry_shift=0, extra_cost=0.0):
    m = Mkt(load_crypto(sym), sym, 90, swing_lag, trend_lag); H, L, C, N = m.H, m.L, m.C, m.N
    tol = 0.002 * m.PDH                                 # 0.2% of the level; PDL mirror not used in crypto claims except fb (no tol)
    bh, r1, r2, bl, s1, s2, fb, fu, fbl, fuh = m.scan(np.nan_to_num(tol))
    S = {}
    d = np.flatnonzero(bh >= 0); S['PDH'] = (bh[d], m.PDH[d] - m.ATR[bh[d]])
    d = np.flatnonzero(r1 >= 0); S['RET'] = (r1[d], m.PDH[d] - 0.5 * m.ATR[r1[d]])
    k = r1[d]; top = (C[k] - L[k]) >= 0.5 * (H[k] - L[k]); S['RET_top_firstbar'] = (k[top], (m.PDH[d] - 0.5 * m.ATR[k])[top])   # owner's: filter the FIRST retest bar
    d = np.flatnonzero(r2 >= 0); S['RET_top_anybar'] = (r2[d], m.PDH[d] - 0.5 * m.ATR[r2[d]])                                 # first bar meeting ALL conditions
    d = np.flatnonzero(fb >= 0); S['FBD'] = (fb[d], fbl[d] * 0.999)
    # 02 round number (owner's definition, my code)
    pc = np.r_[C[0], C[:-1]]; mag = 10.0 ** np.floor(np.log10(C)); step = np.where(C / mag >= 3, mag / 10, mag / 20); lvl = np.ceil(pc / step) * step
    ks, st = [], []; last = -999
    for k in np.flatnonzero((C > lvl) & (pc <= lvl)):
        if k < 100 or k - last < 96: continue
        w = slice(k - 96, k); lv = lvl[k]
        if ((H[w] >= lv * 0.997) & (C[w] < lv)).sum() >= 3 and (C[w] <= lv).all(): ks.append(k); st.append(lv - m.ATR[k]); last = k
    S['RND'] = (np.array(ks, np.int64), np.array(st))
    hmax96 = pd.Series(H).rolling(96).max().shift(1).values; new24 = C > hmax96
    kk, ss = S['RND']; f = new24[kk]; S['RND_new24'] = (kk[f], ss[f])
    # 20 swing-high break: last confirmed 15m 5-bar swing high (confirmed 2 bars after)
    hs = pd.Series(H); ph = (hs == hs.rolling(5, center=True).max()).values
    SH = pd.Series(np.where(ph, H, np.nan)).shift(2).ffill().values; SHp = np.r_[SH[0], SH[:-1]]
    kk = np.flatnonzero((C > SH) & (pc <= SHp) & np.isfinite(SH) & np.isfinite(m.ATR)); S['SWG'] = (kk, C[kk] - 1.5 * m.ATR[kk])
    f = new24[kk]; S['SWG_new24'] = (kk[f], (C[kk] - 1.5 * m.ATR[kk])[f])
    out = {}; elig = m.up & m.bull & np.isfinite(m.ATR) & np.isfinite(m.adr[m.did])
    buf = 0.001 * m.TL
    for nm, (K, ST) in S.items():
        o = np.argsort(K, kind='stable'); K = K[o].astype(np.int64); ST = ST[o]
        if entry_shift:                                 # audit: enter one bar later at that bar's close, same stop
            K = K + entry_shift; ok0 = K < N; K = K[ok0]; ST = ST[ok0]
        e = C[K]; floor = 0.35 * np.nan_to_num(m.adr[m.did[K]]) * e
        wide = e - np.maximum(e - ST, floor); rp = (e - wide) / e
        SD = np.ones(len(K), np.int64)
        R, G, KX = engine(m.O, H, L, C, m.tday, m.TL, m.TH, K, SD, wide, buf, COST + extra_cost, 0.0, 2880)
        ok = elig[K if not entry_shift else K - entry_shift] & (rp >= 0.003) & (rp <= 0.06) & np.isfinite(ST) & ~np.isnan(R)
        keep = greedy(K, KX, ok)
        t = frame(m, K, SD, wide, R, G, KX, keep, nm); t['mult'] = (rp / np.where(floor > 0, floor / e, np.nan))[keep]
        out[nm] = t; RAW[(sym, nm)] = (K, wide, R, G, KX, ok, rp)
    return m, out, S


if __name__ == '__main__':
    OWN = {'PDH': '270 +0.91 | 216 +0.59 | 777 +0.25 | 322 +0.01', 'RET': '226 +0.92 | 193 +0.49 | 704 +0.19 | 282 +0.12',
           'RET_top_firstbar': '141 +1.30 | 126 +0.72 | 459 +0.23 | 190 +0.22', 'RET_top_anybar': '(not run by owner)',
           'FBD': '182 +0.81 | 167 +0.12 | 549 +0.54 | 264 +0.12', 'RND': '175 +0.52 | 129 +0.78 | 500 +0.17 | 208 +0.07',
           'RND_new24': '103 +0.78 | 98 +0.75 | 320 +0.33 | 148 +0.25', 'SWG': '876 +0.37 | 642 +0.20 | 2245 +0.06 | 956 -0.16',
           'SWG_new24': '257 +1.04 | 201 +0.79 | 763 +0.18 | 327 -0.02'}
    ALLT = {}
    for sym in MAIN + UNSEEN:
        m, out, S = build(sym)
        for nm, t in out.items(): ALLT.setdefault(nm, []).append(t)
        print('built', sym, m.N, flush=True)
    ALLT = {k: pd.concat(v, ignore_index=True) for k, v in ALLT.items()}
    pd.to_pickle(ALLT, HERE + 'trades_s1.pkl')
    print('\ncolumns: main 2020-23 | main 2024-26 | unseen all | unseen 2024-26   (trades, net R a trade)')
    for nm in OWN:
        print(f"{nm:18s} MINE  {show4(ALLT[nm])}\n{'':18s} OWNER {OWN[nm]}")
    # audits: variants
    print('\nAUDIT VARIANTS (same four columns)')
    for lab, kw in (('4h swings usable one 4h bar LATER (lag 4)', dict(swing_lag=4)), ('daily trend from the day BEFORE yesterday', dict(trend_lag=2)),
                    ('enter one 15m bar later (close of next bar)', dict(entry_shift=1)), ('extra 0.05% a side slippage', dict(extra_cost=0.0005))):
        A = {}
        for sym in MAIN + UNSEEN:
            m, out, S = build(sym, **kw)
            for nm, t in out.items(): A.setdefault(nm, []).append(t)
        print(' ' + lab)
        for nm in ('PDH', 'RET', 'RET_top_firstbar', 'RET_top_anybar', 'FBD', 'RND_new24', 'SWG_new24'):
            print(f"   {nm:18s} {show4(pd.concat(A[nm]))}", flush=True)
