"""Checker 498 library - own code. PDH / R1 / RET long breakouts with MAKER, WIDE, TREND, BIAS, VOL, RUN.
Shorts = same code on x = -price (high=-low, low=-high); percentages use abs(x)."""
import os, numpy as np, pandas as pd
from numba import njit, prange
HERE = '/home/claude/qlab/runs/research/checker498/'
D = '/home/claude/qlab/data_binance/'
MAIN = ['BTCUSDT', 'ETHUSDT', 'SOLUSDT', 'XRPUSDT']
UNSEEN = ['ADAUSDT', 'AVAXUSDT', 'BNBUSDT', 'DOGEUSDT', 'LINKUSDT', 'LTCUSDT']
ALL = MAIN + UNSEEN
END = '2026-12-01'
COST = 0.0014
RET_ABS = os.environ.get('RET_ABS') == '1'   # owner's reading: the low must be within 0.2% EITHER side of the level


def load15(sym):
    f = HERE + 'cache_' + sym + '.pkl'
    if os.path.exists(f): return pd.read_pickle(f)
    if sym == 'BTCUSDT':
        d = pd.read_csv(D + 'BTCUSDT_15m_taker.csv.gz', index_col=0, parse_dates=True)[['open', 'high', 'low', 'close', 'vol']]
    else:
        d = pd.read_csv(D + sym + '_5m.csv.gz')
        d.index = pd.to_datetime(d.t.round().astype('int64'), unit='ms')
        d = d.rename(columns=dict(o='open', h='high', l='low', c='close', v='vol'))[['open', 'high', 'low', 'close', 'vol']]
        d = d[~d.index.duplicated()].sort_index()
        d = d.resample('15min', label='left', closed='left').agg(dict(open='first', high='max', low='min', close='last', vol='sum')).dropna()
    d = d[d.index < END]
    d.to_pickle(f)
    return d


@njit(cache=True)
def sim(o, h, l, c, TL, cand, lim, stop, emode, thr, valid, cin, cout, maxbars, one, tgtR, armR, out):
    """cand: sorted signal bars. emode 0 market at close of signal bar; 1 market at next open; 2 resting buy at lim[k]
    for the next `valid` bars, filled when low <= lim - thr*|lim|.  stop: absolute stop price.
    RUN exit (tgtR<=0): once a high reached E+armR*R, stop raised under TL (x0.999) if above stop and below close.
    out rows: [s, ej, xj, E, S, X, filled, netR, grossR, etype(0 stop,1 tgt,2 time,3 end), mfeR]. returns n rows."""
    N = len(c); n = 0; busy = -1
    for k in range(len(cand)):
        s = cand[k]
        if s < 0 or s >= N - 2: continue
        if one == 1 and s < busy: continue
        S = stop[k]; ej = -1; E = 0.0
        if emode == 0:
            ej = s; E = c[s]
        elif emode == 1:
            ej = s + 1; E = o[s + 1]
        else:
            L = lim[k]; trig = L - thr * abs(L)
            for j in range(s + 1, min(s + valid, N - 1) + 1):
                if l[j] <= trig:
                    ej = j; E = L; break
        r = out[n]
        if ej < 0:
            r[0] = s; r[1] = -1; r[2] = -1; r[3] = lim[k]; r[4] = S; r[5] = 0; r[6] = 0; r[7] = 0; r[8] = 0; r[9] = -1; r[10] = 0
            n += 1; continue
        R = E - S
        if not (R > 0): continue
        st = S; armed = False; et = 3; X = 0.0; mfe = 0.0; j = ej; done = False
        if emode != 0:           # fill bar: the stop can be hit in the same bar
            if l[j] <= st:
                X = st; et = 0; done = True
            elif emode == 1:
                if h[j] - E > mfe: mfe = h[j] - E
                if h[j] >= E + armR * R: armed = True
        while not done:
            j += 1
            if j >= N:
                j = N - 1; X = c[j]; et = 3; break
            if o[j] <= st:
                X = o[j]; et = 0; break
            if l[j] <= st:
                X = st; et = 0; break
            if h[j] - E > mfe: mfe = h[j] - E
            if tgtR > 0 and h[j] >= E + tgtR * R:
                X = E + tgtR * R
                if o[j] > X: X = o[j]
                et = 1; break
            if j - ej >= maxbars:
                X = c[j]; et = 2; break
            if tgtR <= 0:
                if not armed and h[j] >= E + armR * R: armed = True
                if armed:
                    tl = TL[j]
                    if tl == tl:
                        lv = tl - 0.001 * abs(tl)
                        if lv > st and lv < c[j]: st = lv
        cst = cin * abs(E) + cout * abs(X)
        r[0] = s; r[1] = ej; r[2] = j; r[3] = E; r[4] = S; r[5] = X; r[6] = 1
        r[7] = (X - E - cst) / R; r[8] = (X - E) / R; r[9] = et; r[10] = mfe / R
        n += 1; busy = j
    return n


class Coin:
    def __init__(self, sym, short=False):
        d = load15(sym)
        self.sym = sym; self.short = short; self.T = d.index; self.N = N = len(d)
        if short:
            o, h, l, c = -d.open.values, -d.low.values, -d.high.values, -d.close.values
        else:
            o, h, l, c = d.open.values, d.high.values, d.low.values, d.close.values
        self.o, self.h, self.l, self.c = [np.ascontiguousarray(x, np.float64) for x in (o, h, l, c)]
        self.v = np.ascontiguousarray(d.vol.values, np.float64)
        self.year = self.T.year.values
        day = self.T.normalize().values
        chg = np.r_[True, day[1:] != day[:-1]]
        self.ds = np.flatnonzero(chg); self.de = np.r_[self.ds[1:], N]
        self.dayid = np.cumsum(chg) - 1; self.nd = nd = len(self.ds)
        self.pos = np.arange(N) - self.ds[self.dayid]
        dH = np.maximum.reduceat(self.h, self.ds); dL = np.minimum.reduceat(self.l, self.ds); dC = self.c[self.de - 1]
        self.dH, self.dL, self.dC = dH, dL, dC
        full = (self.de - self.ds) == 96
        gap1 = np.r_[False, (day[self.ds][1:] - day[self.ds][:-1]) == np.timedelta64(1, 'D')]
        self.ok = np.r_[False, full[:-1]] & gap1 & full
        sh1 = lambda x: np.r_[np.nan, x[:-1]]
        self.pH = sh1(dH); self.pL = sh1(dL); pC = sh1(dC)
        self.P = (self.pH + self.pL + pC) / 3
        self.R1 = 2 * self.P - self.pL
        # ADR14 (% of price) from completed days; TREND: yesterday close vs its 50-day mean (yesterday included)
        rng = (dH - dL) / np.abs(dC)
        self.adr = sh1(pd.Series(rng).rolling(14).mean().values)
        ma50 = pd.Series(dC).rolling(50).mean().values
        self.trend = np.r_[False, (dC > ma50)[:-1]]
        # ATR(14) on 15m, simple mean of true range
        pc = np.r_[self.c[0], self.c[:-1]]
        tr = np.maximum(self.h - self.l, np.maximum(np.abs(self.h - pc), np.abs(self.l - pc)))
        self.atr = pd.Series(tr).rolling(14).mean().values
        # VOL: bar volume / mean of previous 96 bars
        mv = pd.Series(self.v).rolling(96).mean().shift(1).values
        self.volr = self.v / mv
        # 4h swings (5-bar, known 2 bars later) -> trail level and bias as known at the close of each 15m bar
        x = pd.DataFrame(dict(h=self.h, l=self.l), index=self.T)
        H4 = x.resample('4h', label='left', closed='left').agg(dict(h='max', l='min')).dropna()
        hh = H4.h.values; ll = H4.l.values; M = len(H4)
        SL = np.full(M, np.nan); bull = np.zeros(M, bool)
        h1 = h2 = l1 = l2 = np.nan
        for m in range(M):
            i = m - 2
            if i >= 2:
                if hh[i] > hh[i-1] and hh[i] > hh[i-2] and hh[i] >= hh[i+1] and hh[i] >= hh[i+2]: h2, h1 = h1, hh[i]
                if ll[i] < ll[i-1] and ll[i] < ll[i-2] and ll[i] <= ll[i+1] and ll[i] <= ll[i+2]: l2, l1 = l1, ll[i]
            SL[m] = l1; bull[m] = (h1 > h2) and (l1 > l2)
        ct4 = (H4.index + pd.Timedelta('4h')).values
        ic = np.searchsorted(ct4, (self.T + pd.Timedelta(minutes=15)).values, side='right') - 1
        g = np.maximum(ic, 0)
        self.TL = np.ascontiguousarray(np.where(ic >= 0, SL[g], np.nan))
        self.bias = np.where(ic >= 0, bull[g], False)
        self.first_ok = max(int(np.flatnonzero(~np.isnan(self.TL))[0]) + 96, int(self.ds[min(51, nd - 1)]))

    # ---------- signals: one bar per day (or -1) ----------
    def _first(self, mask):
        out = np.full(self.nd, -1, np.int64)
        idx = np.flatnonzero(mask)
        d_, first = np.unique(self.dayid[idx], return_index=True)
        out[d_] = idx[first]; out[~self.ok] = -1
        return out

    def sig_pdh(self):
        return self._first(self.c > self.pH[self.dayid])

    def sig_r1(self):
        return self._first((self.c > self.R1[self.dayid]) & (self.pos >= 1))

    def sig_ret(self):
        s = self.sig_pdh(); sb = s[self.dayid]; ph = self.pH[self.dayid]
        m = (sb >= 0) & (np.arange(self.N) > sb) & (self.l <= ph + 0.002 * np.abs(ph)) & (self.c > ph)
        if RET_ABS: m &= self.l >= ph - 0.002 * np.abs(ph)
        return self._first(m)

    def orders(self, setup, vol=False, trend=False, bias=False, wide=False, minr=0.003, maxr=0.06, bars=None):
        """returns signal bars, limit(=close), stop price, risk fraction for signals passing filters and the risk band."""
        if bars is None:
            bars = dict(PDH=self.sig_pdh, R1=self.sig_r1, RET=self.sig_ret)[setup]()
        b = bars[bars >= 0]; b = b[b >= self.first_ok]
        dd = self.dayid[b]; E = self.c[b]
        if setup == 'PDH': st = self.pH[dd] - self.atr[b]
        elif setup == 'R1': st = self.P[dd]
        else: st = self.pH[dd] - 0.5 * self.atr[b]
        keep = np.ones(len(b), bool)
        if vol: keep &= self.volr[b] >= 1.5
        if trend: keep &= self.trend[dd]
        if bias: keep &= self.bias[b]
        if wide: st = np.minimum(st, E - 0.35 * self.adr[dd] * np.abs(E))
        rp = (E - st) / np.abs(E)
        keep &= (rp >= minr) & (rp <= maxr)
        return b[keep], E[keep], st[keep], rp[keep]

    def run(self, b, lim, st, emode=2, thr=0.0, valid=4, cin=None, cout=COST, one=1, tgtR=0.0, maxbars=2880, armR=1.0):
        if cin is None: cin = 0.0 if emode == 2 else COST
        out = np.zeros((max(len(b), 1), 11))
        n = sim(self.o, self.h, self.l, self.c, self.TL, np.ascontiguousarray(b, np.int64), np.ascontiguousarray(lim, np.float64),
                np.ascontiguousarray(st, np.float64), emode, thr, valid, cin, cout, maxbars, one, tgtR, armR, out)
        t = pd.DataFrame(out[:n], columns=['s', 'ej', 'xj', 'E', 'S', 'X', 'filled', 'Rn', 'Rg', 'et', 'mfe'])
        for x in ['s', 'ej', 'xj', 'filled', 'et']: t[x] = t[x].astype(int)
        t['sym'] = self.sym; t['st'] = self.T[t.s.values]
        f = t.filled == 1
        t['rp'] = np.where(f, (t.E - t.S) / t.E.abs(), np.nan)
        t['pct'] = np.where(f, t.Rn * t.rp * 100, np.nan)
        t['et_'] = pd.NaT; t.loc[f, 'et_'] = self.T[t.ej[f].values]
        t['xt'] = pd.NaT; t.loc[f, 'xt'] = self.T[t.xj[f].values]
        return t


def stat(t, col='Rn'):
    if len(t) == 0: return 'n=0'
    return f"n={len(t):5d} win={(t[col] > 0).mean()*100:4.1f}% net={t[col].mean():+.3f}R tot={t[col].sum():+7.1f}R"

def split(t, name, col='Rn'):
    a = t[t.st < '2024-01-01']; b = t[t.st >= '2024-01-01']
    return f"{name:<30} ALL {stat(t, col)} | 2020-23 {stat(a, col)} | 2024-26 {stat(b, col)} | stop%={t.rp.mean()*100:.2f} net%/tr={t.pct.mean():+.3f}"

def byyear(t, col='Rn'):
    g = t.groupby(t.st.dt.year)[col].agg(['count', 'mean', 'sum'])
    return ' | '.join(f"{y} {r['mean']:+.2f} ({int(r['count'])}, {r['sum']:+.0f}R)" for y, r in g.iterrows())
