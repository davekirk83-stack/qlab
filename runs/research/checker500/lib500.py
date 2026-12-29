"""Checker 500 library - own code (not the owner's, not lib498's engine).
Long and short handled explicitly. Thresholds are passed as price-unit arrays so the same code serves crypto (% of price)
and FX (fractions of the pair's own average daily range)."""
import os, glob, numpy as np, pandas as pd
from numba import njit, prange
HERE = '/home/claude/qlab/runs/research/checker500/'
ROOT = '/home/claude/qlab/'
MAIN = ['BTCUSDT', 'ETHUSDT', 'SOLUSDT', 'XRPUSDT']
UNSEEN = ['ADAUSDT', 'AVAXUSDT', 'BNBUSDT', 'DOGEUSDT', 'LINKUSDT', 'LTCUSDT']
FX5 = ['EURUSD', 'GBPUSD', 'USDJPY', 'AUDUSD', 'USDCHF']
FX10 = ['AUDCAD', 'AUDNZD', 'EURCHF', 'EURGBP', 'NZDCAD']
MID = np.datetime64('2024-01-01')


def load_crypto(sym):
    f = HERE + 'c15_' + sym + '.pkl'
    if os.path.exists(f): return pd.read_pickle(f)
    if sym == 'BTCUSDT':
        d = pd.read_csv(ROOT + 'data_binance/BTCUSDT_15m_taker.csv.gz', index_col=0, parse_dates=True)[['open', 'high', 'low', 'close', 'vol']]
    else:
        b = pd.read_csv(ROOT + f'data_binance/{sym}_5m.csv.gz')
        b.index = pd.to_datetime(b.t.round().astype('int64'), unit='ms')
        b = b[~b.index.duplicated()].sort_index()
        d = b.resample('15min', label='left', closed='left').agg(dict(o='first', h='max', l='min', c='last', v='sum')).dropna()
        d.columns = ['open', 'high', 'low', 'close', 'vol']
    d = d[~d.index.duplicated()].sort_index()
    d = d[(d.index >= '2020-01-01') & (d.index < '2026-12-01')]
    d.to_pickle(f); return d


def load_fx(pair):
    f = HERE + 'f15_' + pair + '.pkl'
    if os.path.exists(f): return pd.read_pickle(f)
    fs = sorted(glob.glob(ROOT + f'data_dukas/{pair}_20??_1m.csv.gz')) + sorted(glob.glob(ROOT + f'data_dukas/{pair}_fill_1m.csv.gz'))
    parts = [pd.read_csv(x, index_col=0, parse_dates=True) for x in fs]
    d = pd.concat(parts); d = d[~d.index.duplicated(keep='first')].sort_index()
    d = d[d.index.dayofweek < 5]                      # drop Saturday/Sunday bars
    d = d.resample('15min', label='left', closed='left').agg(dict(open='first', high='max', low='min', close='last', vol='sum')).dropna()
    d.to_pickle(f); return d


@njit(cache=True)
def engine(o, h, l, c, tday, TL, TH, K, SD, STOP, buf, cost, fin, maxbars):
    """Market entry at c[K]. Long: stop hit if low <= stop (fill at min(stop, open)). Once a high has reached entry + 1R the
    stop follows TL[j] - buf[j] when that is above the stop and below the close. Mirror for shorts with TH.
    cost = fraction of price per side (charged on the actual entry and exit prices). fin = fraction of position per calendar day.
    Returns net R, gross R, exit bar."""
    n = len(K); N = len(c); R = np.full(n, np.nan); G = np.full(n, np.nan); KX = np.full(n, -1, np.int64)
    for i in range(n):
        k = K[i]; sd = SD[i]; e = c[k]; st = STOP[i]
        risk = (e - st) * sd
        if not (risk > 0) or k + maxbars >= N: continue
        armed = False; px = np.nan; j = k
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
        g = sd * (px - e) / risk
        G[i] = g; R[i] = g - (cost * (e + px) + fin * e * (tday[j] - tday[k])) / risk; KX[i] = j
    return R, G, KX


@njit(cache=True)
def greedy(K, KX, ok):
    keep = np.zeros(len(K), np.bool_); busy = -1
    for i in range(len(K)):
        if ok[i] and KX[i] >= 0 and K[i] > busy: keep[i] = True; busy = KX[i]
    return keep


@njit(cache=True)
def day_scan(H, L, C, ds, de, PDH, PDL, tol, minbars):
    """Per day (index d), all on closed bars of that day only:
    bh  first bar closing above PDH;   r1 first later bar with |low-PDH|<=tol and close>PDH;
    r2  first later bar meeting r1's conditions AND closing in the top half of its own range
    bl  first bar closing below PDL;   s1/s2 mirror retests of PDL (high within tol, close below; s2 close in bottom half)
    fb  failed breakdown: first close back above PDL within 12 bars after bl (same day);  fbl = lowest low from bl to fb
    fu  failed breakout mirror: first close back below PDH within 12 bars after bh; fuh = highest high from bh to fu"""
    nd = len(ds)
    bh = np.full(nd, -1, np.int64); r1 = bh.copy(); r2 = bh.copy(); bl = bh.copy(); s1 = bh.copy(); s2 = bh.copy(); fb = bh.copy(); fu = bh.copy()
    fbl = np.full(nd, np.nan); fuh = np.full(nd, np.nan)
    for d in range(nd):
        a = ds[d]; b = de[d]
        if b - a < minbars or not (PDH[d] == PDH[d]): continue
        ph = PDH[d]; pl = PDL[d]; t = tol[d]
        for k in range(a, b):
            if bh[d] < 0:
                if C[k] > ph: bh[d] = k
            else:
                if abs(L[k] - ph) <= t and C[k] > ph:
                    if r1[d] < 0: r1[d] = k
                    if r2[d] < 0 and (C[k] - L[k]) >= 0.5 * (H[k] - L[k]): r2[d] = k
                if fu[d] < 0 and k <= bh[d] + 12 and C[k] < ph:
                    fu[d] = k; fuh[d] = H[bh[d]:k + 1].max()
        for k in range(a, b):
            if bl[d] < 0:
                if C[k] < pl: bl[d] = k
            else:
                if abs(H[k] - pl) <= t and C[k] < pl:
                    if s1[d] < 0: s1[d] = k
                    if s2[d] < 0 and (H[k] - C[k]) >= 0.5 * (H[k] - L[k]): s2[d] = k
                if fb[d] < 0 and k <= bl[d] + 12 and C[k] > pl:
                    fb[d] = k; fbl[d] = L[bl[d]:k + 1].min()
    return bh, r1, r2, bl, s1, s2, fb, fu, fbl, fuh


class Mkt:
    """swing_lag = number of 4h bars after the swing bar before it is usable (3 = the two confirming bars have closed)."""
    def __init__(self, d, name, minbars=90, swing_lag=3, trend_lag=1):
        self.name = name; self.T = d.index; self.N = N = len(d)
        self.O, self.H, self.L, self.C = [np.ascontiguousarray(d[x].values, np.float64) for x in ('open', 'high', 'low', 'close')]
        self.V = d.vol.values.astype(float)
        O, H, L, C = self.O, self.H, self.L, self.C
        tt = self.T.values.astype('datetime64[ns]'); self.tt = tt
        self.tday = (tt - tt[0]) / np.timedelta64(1, 'D')
        self.year = self.T.year.values
        day = tt.astype('datetime64[D]'); chg = np.r_[True, day[1:] != day[:-1]]
        self.ds = np.flatnonzero(chg); self.de = np.r_[self.ds[1:], N]; self.did = np.cumsum(chg) - 1; nd = len(self.ds); self.nd = nd
        self.dayval = day[self.ds]
        dH = np.maximum.reduceat(H, self.ds); dL = np.minimum.reduceat(L, self.ds); dC = C[self.de - 1]
        sh = lambda x, n=1: np.r_[np.full(n, np.nan), x[:-n]]
        self.PDH = sh(dH); self.PDL = sh(dL)
        pC = sh(dC); tr = np.fmax(dH - dL, np.fmax(np.abs(dH - pC), np.abs(dL - pC)))
        atr14 = pd.Series(tr).rolling(14).mean().values
        self.adr_abs = sh(atr14)                         # in price units, from completed days only
        self.adr = sh(atr14 / dC)                        # as a fraction of price
        ma50 = pd.Series(dC).rolling(50).mean().values
        up = np.where(np.isnan(ma50), False, dC > ma50); dn = np.where(np.isnan(ma50), False, dC < ma50)
        self.up_d = np.r_[np.zeros(trend_lag, bool), up[:-trend_lag]]; self.dn_d = np.r_[np.zeros(trend_lag, bool), dn[:-trend_lag]]
        pc = np.r_[C[0], C[:-1]]
        self.ATR = pd.Series(np.maximum(H - L, np.maximum(np.abs(H - pc), np.abs(L - pc)))).rolling(14).mean().values
        self.minbars = minbars
        # 4-hour swings
        x = pd.DataFrame(dict(h=H, l=L), index=self.T)
        g = x.resample('4h', label='left', closed='left').agg(dict(h='max', l='min')).dropna()
        hh, ll = g.h.values, g.l.values; M = len(g)
        SLv = np.full(M, np.nan); SHv = np.full(M, np.nan); bull = np.zeros(M, bool); bear = np.zeros(M, bool)
        h1 = h2 = l1 = l2 = np.nan
        for m in range(M):                               # state as known at the OPEN of 4h bar m
            i = m - swing_lag
            if i >= 2 and i + 2 < M:
                if hh[i] == hh[i - 2:i + 3].max() and hh[i] != h1: h2, h1 = h1, hh[i]
                if ll[i] == ll[i - 2:i + 3].min() and ll[i] != l1: l2, l1 = l1, ll[i]
            SLv[m] = l1; SHv[m] = h1; bull[m] = (h1 > h2) and (l1 > l2); bear[m] = (h1 < h2) and (l1 < l2)
        im = np.searchsorted(g.index.values, self.T.floor('4h').values)
        self.TL = np.ascontiguousarray(SLv[im]); self.TH = np.ascontiguousarray(SHv[im]); self.bull = bull[im]; self.bear = bear[im]
        self.up = self.up_d[self.did]; self.dn = self.dn_d[self.did]

    def scan(self, tol_day):
        return day_scan(self.H, self.L, self.C, self.ds, self.de, self.PDH, self.PDL, np.ascontiguousarray(tol_day, np.float64), self.minbars)


def frame(m, K, SD, STOP, R, G, KX, keep, tag):
    t = pd.DataFrame(dict(sym=m.name, k=K[keep], kx=KX[keep], sd=SD[keep], t=m.tt[K[keep]], tx=m.tt[KX[keep]], R=R[keep], G=G[keep],
                          risk=(np.abs(m.C[K] - STOP) / m.C[K])[keep], tag=tag))
    return t


def four(t, mains=MAIN):
    a = t[t.sym.isin(mains)]; u = t[~t.sym.isin(mains)]
    return [a[a.t < MID], a[a.t >= MID], u, u[u.t >= MID]]


def show4(t, mains=MAIN):
    return ' | '.join(f"{len(x):5d} {x.R.mean():+.2f}R" if len(x) else '    0   n/a' for x in four(t, mains))


def dd_stats(t):
    """worst drawdown in R of the cumulative curve ordered by exit time; longest losing run ordered by entry time."""
    if len(t) == 0: return 0.0, 0
    x = t.sort_values('tx').R.values; cum = np.cumsum(x); dd = (np.maximum.accumulate(np.r_[0, cum])[1:] - cum).max()
    y = t.sort_values('t').R.values <= 0; run = best = 0
    for v in y:
        run = run + 1 if v else 0; best = max(best, run)
    return dd, best
