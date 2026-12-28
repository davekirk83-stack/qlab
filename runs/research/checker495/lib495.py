"""Checker 495 library. Own exit/entry engine in C (eng.c); reuses checker494/lib.py only for
loading, resampling, swing detection. Longs in x coordinates; shorts = flip(d)."""
import sys, ctypes as ct, numpy as np, pandas as pd
sys.path.insert(0, '/home/claude/qlab/runs/research/checker494')
from lib import load15, load5, resample, flip, swings, last_known, atr, month_t
HERE = '/home/claude/qlab/runs/research/checker495/'
L = ct.CDLL(HERE + 'eng.so')
COST = 0.0014

class P(ct.Structure):
    _fields_ = [('mode', ct.c_int), ('armR', ct.c_double), ('use_trail', ct.c_int), ('be', ct.c_int),
                ('newonly', ct.c_int), ('maxbars', ct.c_int), ('tgtR', ct.c_double), ('cost', ct.c_double),
                ('chK', ct.c_double)]

def mkP(mode=0, armR=1.0, use_trail=1, be=0, newonly=0, maxbars=2880, tgtR=0.0, cost=COST, chK=3.0):
    return P(mode, armR, use_trail, be, newonly, maxbars, tgtR, cost, chK)

dp = np.ctypeslib.ndpointer(np.float64, flags='C'); ip = np.ctypeslib.ndpointer(np.int32, flags='C')
bp = np.ctypeslib.ndpointer(np.int8, flags='C')
L.run_entry.argtypes = [ct.c_int, dp, dp, dp, dp, dp, dp, bp, bp, dp, ip, dp, dp, ip, ct.POINTER(P),
                        ct.c_int, ct.c_int, ct.c_int, ct.c_int, ct.c_double, ct.c_double, ct.c_int, dp, ct.c_int, ip]
L.run_entry.restype = ct.c_int
L.run_random.argtypes = [ct.c_int, dp, dp, dp, dp, dp, ip, dp, dp, ip, ct.POINTER(P), ct.c_int, ip, dp, ct.c_int, dp]
L.run_random.restype = ct.c_int


def htf_table(d, rule, n=5, ema=50):
    """Per HTF bar m (usable from its CLOSE): bias flags, last known swing low + its bar index,
    close, ATR(14), EMA flags. A swing at bar i is known when bar i+k closes (k=2 for 5-bar)."""
    H = resample(d, rule)
    hh, ll, cc = H.high.values, H.low.values, H.close.values
    sh, sl, k = swings(hh, ll, n)
    M = len(H)
    bull = np.zeros(M, bool); bear = np.zeros(M, bool)
    SL = np.full(M, np.nan); SLid = np.full(M, -1, np.int32)
    h1 = h2 = l1 = l2 = np.nan; lid = -1
    for m in range(M):
        i = m - k
        if i >= 0:
            if sh[i]: h2, h1 = h1, hh[i]
            if sl[i]: l2, l1 = l1, ll[i]; lid = i
        SL[m] = l1; SLid[m] = lid
        bull[m] = (h1 > h2) and (l1 > l2); bear[m] = (h1 < h2) and (l1 < l2)
    e = pd.Series(cc).ewm(span=ema, adjust=False).mean().values
    eb = cc > e; eb[:ema] = False; es = cc < e; es[:ema] = False
    return dict(close_t=(H.index + pd.Timedelta(rule)).values, start_t=H.index.values, bull=bull, bear=bear, SL=SL, SLid=SLid,
                c=cc, atr=atr(H), ema_bull=eb, ema_bear=es, low=ll)


class Setup:
    def __init__(self, d, tfmin=15, bias_rule='4h', bias_n=5):
        self.d = d; self.T = d.index; self.N = len(d); self.tfmin = tfmin
        self.o, self.h, self.l, self.c = [np.ascontiguousarray(d[x].values, np.float64) for x in ['open', 'high', 'low', 'close']]
        sh, sl, k = swings(self.h, self.l, 5)
        self.SHl, _ = last_known(sh, self.h, k); self.SLl, self.SLi = last_known(sl, self.l, k)
        step = pd.Timedelta(minutes=tfmin)
        self.step = step
        self.ht = htf_table(d, bias_rule, bias_n)
        self.io = np.searchsorted(self.ht['close_t'], self.T.values, side='right') - 1
        self.ic = np.searchsorted(self.ht['close_t'], (self.T + step).values, side='right') - 1
        self._tr = {}
        self.bars_day = 24 * 60 // tfmin

    def bias(self, kind):
        """kind: bull, bear, none (neither), all, ema_bull, ema_bear -> (b_open, b_close) int8"""
        if kind == 'all':
            b = np.ones(self.N, np.int8); return b, b
        ht = self.ht
        col = (~ht['bull'] & ~ht['bear']) if kind == 'none' else ht[kind]
        bo = np.where(self.io >= 0, col[np.maximum(self.io, 0)], False).astype(np.int8)
        bc = np.where(self.ic >= 0, col[np.maximum(self.ic, 0)], False).astype(np.int8)
        return np.ascontiguousarray(bo), np.ascontiguousarray(bc)

    def trail(self, rule='4h', n=5):
        """arrays as of the CLOSE of each entry-timeframe bar: trail swing low, its id; plus 4h close/atr/id for chandelier"""
        key = (rule, n)
        if key in self._tr: return self._tr[key]
        if rule == '15m':
            TL = np.full(self.N, np.nan); TLid = np.full(self.N, -1, np.int32)
            TL[:-1] = self.SLl[1:]; TLid[:-1] = self.SLi[1:]
            ht = self.ht; ic = self.ic
        else:
            ht = htf_table(self.d, rule, n)
            ic = np.searchsorted(ht['close_t'], (self.T + self.step).values, side='right') - 1
            g = np.maximum(ic, 0)
            TL = np.where(ic >= 0, ht['SL'][g], np.nan); TLid = np.where(ic >= 0, ht['SLid'][g], -1).astype(np.int32)
        h4 = self.ht; g = np.maximum(self.ic, 0)
        c4 = np.where(self.ic >= 0, h4['c'][g], np.nan); a4 = np.where(self.ic >= 0, h4['atr'][g], np.nan)
        a4[self.ic < 20] = np.nan
        r = tuple(np.ascontiguousarray(x) for x in (TL.astype(np.float64), TLid.astype(np.int32), c4.astype(np.float64), a4.astype(np.float64), self.ic.astype(np.int32)))
        self._tr[key] = r
        return r

    def entry(self, p, bias='bull', trail=('4h', 5), market=False, skip_fillstop=True, one=True, minr=0.004, maxr=0.05):
        bo, bc = self.bias(bias)
        TL, TLid, c4, a4, id4 = self.trail(*trail)
        res = np.zeros((20000, 9)); cnt = np.zeros(5, np.int32)
        n = L.run_entry(self.N, self.o, self.h, self.l, self.c, self.SLl, self.SHl, bo, bc, TL, TLid, c4, a4, id4,
                        ct.byref(p), int(market), int(skip_fillstop), self.bars_day, self.bars_day // 4, minr, maxr, int(one),
                        res.ravel(), 20000, cnt)
        t = pd.DataFrame(res[:n], columns=['sig', 'ej', 'xj', 'entry', 'stop', 'gross', 'costpx', 'mfe', 'etype'])
        for c_ in ['sig', 'ej', 'xj', 'etype']: t[c_] = t[c_].astype(int)
        return self.finish(t, dict(nsig=cnt[0], nexp=cnt[1], nfillstop=cnt[2], ncancel=cnt[3], nskip_risk=cnt[4]))

    def random(self, p, cand, rp, trail=('4h', 5), skip_fillstop=True, fin=True):
        TL, TLid, c4, a4, id4 = self.trail(*trail)
        cand = np.ascontiguousarray(cand, np.int32); rp = np.ascontiguousarray(rp, np.float64)
        res = np.zeros((len(cand), 8))
        n = L.run_random(self.N, self.o, self.h, self.l, self.c, TL, TLid, c4, a4, id4, ct.byref(p), len(cand), cand, rp,
                         int(skip_fillstop), res.ravel())
        if not fin: return res[:n]
        t = pd.DataFrame(res[:n], columns=['ej', 'xj', 'entry', 'stop', 'gross', 'costpx', 'mfe', 'etype'])
        for c_ in ['ej', 'xj', 'etype']: t[c_] = t[c_].astype(int)
        return self.finish(t, {})

    def finish(self, t, attrs):
        risk = t.entry - t.stop
        t['riskpct'] = risk / t.entry.abs()
        t['Rg'] = t.gross / risk; t['Rn'] = (t.gross - t.costpx) / risk; t['mfeR'] = t.mfe / risk
        t['pct'] = (t.gross - t.costpx) / t.entry.abs()          # net % of position
        t['et'] = self.T[t.ej.values]; t['xt'] = self.T[t.xj.values] + self.step
        t['bars'] = t.xj - t.ej
        t.attrs.update(attrs)
        return t


def maxdd(x):
    c = np.cumsum(np.asarray(x)); pk = np.maximum.accumulate(np.maximum(c, 0)); return (c - pk).min() if len(c) else 0.0

def summ(t, split='2024-01-01'):
    if len(t) == 0: return dict(n=0)
    a = t[t.et < split]; b = t[t.et >= split]
    top5 = t.Rn.nlargest(5).sum()
    return dict(n=len(t), win=(t.Rn > 0).mean() * 100, Rn=t.Rn.mean(), Rg=t.Rg.mean(), tot=t.Rn.sum(), h1=a.Rn.sum(), h2=b.Rn.sum(),
                dd=maxdd(t.Rn.values), t=month_t(t), best=t.Rn.max(), top5=top5, med=t.Rn.median())

def line(name, s):
    if s['n'] == 0: return f'{name:<44} n=0'
    return (f"{name:<44} n={s['n']:4d} win={s['win']:4.1f}% mean={s['Rn']:+.3f}R (gross {s['Rg']:+.3f}) tot={s['tot']:+7.1f} "
            f"halves {s['h1']:+7.1f}/{s['h2']:+7.1f} dd={s['dd']:6.1f} t={s['t']:+.2f} best={s['best']:+5.1f} top5={s['top5']:+6.1f}")
