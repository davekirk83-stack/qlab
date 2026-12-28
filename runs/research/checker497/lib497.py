"""Checker 497 library: pivot R1 breakout. Own code; reuses checker494/lib.py only for loading/resample/swings."""
import sys, ctypes as ct, numpy as np, pandas as pd
sys.path.insert(0, '/home/claude/qlab/runs/research/checker494')
from lib import load15, resample, flip, swings
HERE = '/home/claude/qlab/runs/research/checker497/'
L = ct.CDLL(HERE + 'eng497.so')
dp = np.ctypeslib.ndpointer(np.float64, flags='C'); ip = np.ctypeslib.ndpointer(np.int32, flags='C')
L.run.argtypes = [ct.c_int, dp, dp, dp, dp, dp, ip, ct.c_int, ip, dp, ct.c_int, ct.c_double, ct.c_int, ct.c_double,
                  ct.c_int, ct.c_int, ct.c_int, ct.c_double, ct.c_int, dp]
L.run.restype = ct.c_int
COST = 0.0014; MAIN = ['BTCUSDT', 'ETHUSDT', 'SOLUSDT', 'XRPUSDT']; UNSEEN = ['ADAUSDT', 'AVAXUSDT', 'BNBUSDT', 'DOGEUSDT', 'LINKUSDT', 'LTCUSDT']
END = '2026-12-01'   # common end (alts end 30 Nov 2026)


class Coin:
    def __init__(self, sym, short=False, end=END, atr_n=14):
        d = load15(sym)
        if end: d = d[d.index < end]
        if short: d = flip(d)
        self.sym = sym; self.short = short; self.d = d; self.T = d.index; self.N = N = len(d)
        self.o, self.h, self.l, self.c = [np.ascontiguousarray(d[x].values, np.float64) for x in ['open', 'high', 'low', 'close']]
        # --- UTC days ---
        day = self.T.normalize().values
        chg = np.r_[True, day[1:] != day[:-1]]
        self.ds = np.flatnonzero(chg)                       # first bar of each day
        self.de = np.r_[self.ds[1:], N]                     # one past last bar
        self.dayid = np.cumsum(chg) - 1
        self.nd = nd = len(self.ds)
        self.dH = np.maximum.reduceat(self.h, self.ds); self.dL = np.minimum.reduceat(self.l, self.ds)
        self.dC = self.c[self.de - 1]; self.dO = self.o[self.ds]
        full = (self.de - self.ds) == 96
        gap1 = np.r_[False, (day[self.ds][1:] - day[self.ds][:-1]) == np.timedelta64(1, 'D')]
        self.ok = np.r_[False, full[:-1]] & gap1            # prior day complete and adjacent
        P = np.full(nd, np.nan); P[1:] = (self.dH[:-1] + self.dL[:-1] + self.dC[:-1]) / 3
        self.P = P
        self.R1 = np.full(nd, np.nan); self.R1[1:] = 2 * P[1:] - self.dL[:-1]
        self.S1 = np.full(nd, np.nan); self.S1[1:] = 2 * P[1:] - self.dH[:-1]
        self.pH = np.r_[np.nan, self.dH[:-1]]
        # --- ATR(14) simple mean of true range on 15m ---
        pc = np.r_[self.c[0], self.c[:-1]]
        tr = np.maximum(self.h - self.l, np.maximum(np.abs(self.h - pc), np.abs(self.l - pc)))
        self.atr = pd.Series(tr).rolling(atr_n).mean().values
        # --- 4h swing-low trail, as known at the close of each 15m bar ---
        H4 = resample(d, '4h'); ll = H4.low.values; hh = H4.high.values
        sh, sl, k = swings(hh, ll, 5)
        M = len(H4); SL = np.full(M, np.nan); SLid = np.full(M, -1, np.int32); cur = np.nan; cid = -1
        for m in range(M):
            i = m - k
            if i >= 0 and sl[i]: cur = ll[i]; cid = i
            SL[m] = cur; SLid[m] = cid
        ct4 = (H4.index + pd.Timedelta('4h')).values
        ic = np.searchsorted(ct4, (self.T + pd.Timedelta(minutes=15)).values, side='right') - 1
        g = np.maximum(ic, 0)
        self.TL = np.ascontiguousarray(np.where(ic >= 0, SL[g], np.nan)); self.TLid = np.ascontiguousarray(np.where(ic >= 0, SLid[g], -1).astype(np.int32))
        self.first_ok = int(np.flatnonzero(~np.isnan(self.TL))[0]) + 96

    # first bar (index >= 1 within day) whose close > level[day]; -1 if none
    def first_close_above(self, level, variant='from1'):
        out = np.full(self.nd, -1, np.int64)
        above = self.c > level[self.dayid]
        pos = np.arange(self.N) - self.ds[self.dayid]
        if variant == 'from1': m = above & (pos >= 1)
        elif variant == 'skipday': m = above                      # first close above anywhere; day dropped if it is bar 0
        elif variant == 'cross': m = above & (pos >= 1) & ~np.r_[False, above[:-1]]
        idx = np.flatnonzero(m)
        d_, first = np.unique(self.dayid[idx], return_index=True)
        out[d_] = idx[first]
        if variant == 'skipday':
            bad = (out >= 0) & (out == self.ds); out[bad] = -1
        out[~self.ok] = -1
        out[np.isnan(level)] = -1
        return out

    def pivot_stops(self, bars, minr=0.003, maxr=0.06, stop_level=None):
        """bars: one bar per day (or -1). Stop = P if below entry else entry-ATR. Returns cand bars, stops, riskpct."""
        b = bars[bars >= 0]; dd = self.dayid[b]; E = self.c[b]
        lv = self.P[dd] if stop_level is None else stop_level[dd]
        st = np.where(lv < E, lv, E - self.atr[b])
        rp = (E - st) / np.abs(E)
        keep = (rp >= minr) & (rp <= maxr) & (b >= self.first_ok) & ~np.isnan(rp)
        return b[keep].astype(np.int32), st[keep], rp[keep], (lv < E)[keep]

    def sim(self, cand, stops, mode=0, tgtR=2.0, maxbars=2880, one=1, newonly=0, arm_close=0, armR=1.0, tgt_cost=0, raw=False, cost=COST):
        cand = np.ascontiguousarray(cand, np.int32); stops = np.ascontiguousarray(stops, np.float64)
        out = np.zeros((max(len(cand), 1), 8))
        n = L.run(self.N, self.o, self.h, self.l, self.c, self.TL, self.TLid, len(cand), cand, stops, mode, tgtR, maxbars, cost,
                  one, newonly, arm_close, armR, tgt_cost, out.ravel())
        r = out[:n]
        if raw: return r
        return self.frame(r)

    def frame(self, r):
        t = pd.DataFrame(r, columns=['ej', 'xj', 'entry', 'stop', 'exit', 'etype', 'costpx', 'mfe'])
        for x in ['ej', 'xj', 'etype']: t[x] = t[x].astype(int)
        risk = t.entry - t.stop
        t['rp'] = risk / t.entry.abs(); t['Rg'] = (t.exit - t.entry) / risk; t['Rn'] = (t.exit - t.entry - t.costpx) / risk
        t['pct'] = (t.exit - t.entry - t.costpx) / t.entry.abs() * 100
        t['et'] = self.T[t.ej.values]; t['bars'] = t.xj - t.ej; t['sym'] = self.sym
        return t

    def rstats(self, r, split_bar=None):
        """fast stats from raw rows: n, sumRn, n2, sumRn2 (entries at/after split bar)"""
        risk = r[:, 2] - r[:, 3]; Rn = (r[:, 4] - r[:, 2] - r[:, 6]) / risk
        if split_bar is None: return len(Rn), Rn.sum()
        m = r[:, 0] >= split_bar
        return len(Rn), Rn.sum(), int(m.sum()), Rn[m].sum()


def month_t(t, col='Rn'):
    m = t.groupby(t.et.dt.to_period('M'))[col].sum()
    idx = pd.period_range(m.index.min(), m.index.max(), freq='M'); m = m.reindex(idx, fill_value=0.0)
    return m.mean() / (m.std(ddof=1) / np.sqrt(len(m)))

def line(name, t, split='2024-01-01'):
    if len(t) == 0: return f'{name:<34} n=0'
    a = t[t.et < split]; b = t[t.et >= split]
    return (f"{name:<34} n={len(t):5d} win={(t.Rn > 0).mean()*100:4.1f}% gross={t.Rg.mean():+.3f}R net={t.Rn.mean():+.3f}R tot={t.Rn.sum():+7.1f}R "
            f"to2023 {a.Rn.sum():+7.1f} ({len(a)}) / 2024-26 {b.Rn.sum():+7.1f} ({len(b)}) t={month_t(t):+.2f} stop%={t.rp.mean()*100:.2f} net%/tr={t.pct.mean():+.3f}")
