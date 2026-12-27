"""Independent checker 485: own loader + own IBS deal-time backtest. No imports from src/research."""
import glob, os, numpy as np, pandas as pd
ROOT = '/home/claude/qlab'
HERE = os.path.dirname(os.path.abspath(__file__))
SYMS = {'SPX': 'USA500IDXUSD', 'NDX': 'USATECHIDXUSD', 'RUT': 'USSC2000IDXUSD'}
COST = 0.04; NIGHT = 0.025
SPLIT = pd.Timestamp('2023-07-01')

def load_min(mkt):
    """minute bars, NY wall-clock index (naive), de-duplicated."""
    cache = f'{HERE}/cache_{mkt}.pkl'
    if os.path.exists(cache):
        return pd.read_pickle(cache)
    fs = sorted(glob.glob(f'{ROOT}/data_dukas/{SYMS[mkt]}_*1m.csv.gz'))
    d = pd.concat([pd.read_csv(f, usecols=['ts', 'open', 'high', 'low', 'close']) for f in fs])
    d['ts'] = pd.to_datetime(d['ts'], utc=True)
    d = d.drop_duplicates('ts', keep='first').sort_values('ts')
    d['ny'] = d['ts'].dt.tz_convert('America/New_York').dt.tz_localize(None)
    d = d.set_index('ny')[['open', 'high', 'low', 'close']].astype(float)
    d.to_pickle(cache)
    return d

def early_closes(years):
    """NYSE 13:00 closes by rule: day after Thanksgiving, Dec 24 (weekday), Jul 3 (when Jul 4 is Tue-Fri) """
    out = set()
    for y in years:
        nov = pd.date_range(f'{y}-11-01', f'{y}-11-30')
        thu = [x for x in nov if x.weekday() == 3][3]
        out.add((thu + pd.Timedelta(days=1)).date())
        x = pd.Timestamp(f'{y}-12-24')
        if x.weekday() < 5: out.add(x.date())
        j4 = pd.Timestamp(f'{y}-07-04')
        if j4.weekday() in (1, 2, 3, 4): out.add(pd.Timestamp(f'{y}-07-03').date())
    return out

def daily_file(mkt):
    d = pd.read_csv(f'{ROOT}/data_daily/{mkt}.csv', index_col=0)
    d.index = pd.to_datetime(d.index, utc=True).tz_localize(None).normalize()
    return d[~d.index.duplicated()].sort_index()

def wilder_atr_pct(o, h, l, c, n=20):
    pc = c.shift(1)
    tr = pd.concat([h - l, (h - pc).abs(), (l - pc).abs()], axis=1).max(axis=1)
    atr = tr.ewm(alpha=1 / n, adjust=False, min_periods=n).mean()
    return atr / c * 100

class Mkt:
    def __init__(self, mkt, atr_src='daily'):
        self.mkt = mkt
        m = load_min(mkt)
        self.m = m
        self.idx = m.index.values
        self.lo = m['low'].values; self.op = m['open'].values
        cash = m.between_time('09:30', '15:59')
        g = cash.groupby(cash.index.normalize())
        ses = pd.DataFrame({'o': g['open'].first(), 'h': g['high'].max(), 'l': g['low'].min(),
                            'c': g['close'].last(), 'n': g['open'].size()})
        df = daily_file(mkt)
        ec = early_closes(range(2019, 2028))
        ok = ses.index.isin(df.index) & (ses['n'] >= 380) & ~pd.Index(ses.index.date).isin(ec)
        ses = ses[ok]
        self.ses = ses
        if atr_src == 'daily':
            a = wilder_atr_pct(df['open'], df['high'], df['low'], df['close'])
        else:
            a = wilder_atr_pct(ses['o'], ses['h'], ses['l'], ses['c'])
        self.atr_prev = a.shift(1).reindex(ses.index)      # as of previous close
        self.days = ses.index
        self._pc = {}

    def at(self, hhmm):
        """open of the minute bar stamped hh:mm on each full session day (NaN if missing)"""
        if hhmm not in self._pc:
            h, mi = map(int, hhmm.split(':'))
            ts = self.days + pd.Timedelta(hours=h, minutes=mi)
            self._pc[hhmm] = pd.Series(self.m['open'].reindex(ts).values, index=self.days)
        return self._pc[hhmm]

    def hl_to(self, hhmm):
        """session high/low 09:30 up to T (bars 09:30..T-1min, plus the T price)"""
        h, mi = map(int, hhmm.split(':'))
        end = (pd.Timestamp('2000-01-01') + pd.Timedelta(hours=h, minutes=mi - 1)).strftime('%H:%M')
        part = self.m.between_time('09:30', end)
        g = part.groupby(part.index.normalize())
        p = self.at(hhmm)
        hi = np.maximum(g['high'].max().reindex(self.days), p)
        lo = np.minimum(g['low'].min().reindex(self.days), p)
        return hi, lo

def add_min(hhmm, k):
    return (pd.Timestamp('2000-01-01 ' + hhmm) + pd.Timedelta(minutes=k)).strftime('%H:%M')

def run(M, T, delay=0, reenter_same_day=False, ibs_thr=0.20, maxhold=5, stop_mult=5.0):
    """One position at a time. Decide at T, fill at T+delay. Returns trade DataFrame (gross % and net %)."""
    pT = M.at(T); pF = M.at(add_min(T, delay)) if delay else pT
    hi, lo = M.hl_to(T)
    ibs = (pT - lo) / (hi - lo)
    days = M.days; prevhigh = M.ses['h'].shift(1)
    atr = M.atr_prev
    h, mi = map(int, add_min(T, delay).split(':'))
    off = np.timedelta64(h * 60 + mi, 'm')
    out = []; i = 0; n = len(days)
    pTv, pFv, ibsv, phv, atrv = pT.values, pF.values, ibs.values, prevhigh.values, atr.values
    dv = days.values
    while i < n:
        if not (ibsv[i] < ibs_thr) or np.isnan(pFv[i]) or np.isnan(atrv[i]):
            i += 1; continue
        e = pFv[i]; stop = e * (1 - stop_mult * atrv[i] / 100)
        t0 = dv[i] + off
        x = None; why = None; j = i
        for k in range(1, maxhold + 1):
            j = i + k
            if j >= n: break
            tj = dv[j] + off
            a = np.searchsorted(M.idx, t0, 'left'); b = np.searchsorted(M.idx, tj, 'left')
            seg = M.lo[a:b]
            hit = np.nonzero(seg <= stop)[0]
            if len(hit):
                q = a + hit[0]
                x = min(stop, M.op[q]); why = 'stop'
                xd = pd.Timestamp(M.idx[q]).normalize()
                jj = np.searchsorted(dv, xd.to_datetime64(), 'left')   # first session day >= stop day
                j = min(max(jj, i + 1), n - 1) if not reenter_same_day else jj
                break
            if np.isnan(pTv[j]) or np.isnan(pFv[j]):
                t0 = tj; continue
            if pTv[j] > phv[j] or k == maxhold:
                x = pFv[j]; why = 'high' if pTv[j] > phv[j] else 'time'; xd = pd.Timestamp(dv[j]); break
            t0 = tj
        if x is None:
            break
        nights = (xd - pd.Timestamp(dv[i])).days
        g = (x / e - 1) * 100
        out.append((pd.Timestamp(dv[i]), xd, e, x, why, nights, g, g - COST - NIGHT * nights, ibsv[i]))
        if why == 'stop':
            i = max(j, i + 1) if True else j
        else:
            i = j if reenter_same_day else j + 1
    return pd.DataFrame(out, columns=['ed', 'xd', 'e', 'x', 'why', 'nights', 'gross', 'net', 'ibs'])

def summ(t):
    if len(t) == 0: return 'n 0'
    a = t[t.ed < SPLIT]; b = t[t.ed >= SPLIT]
    ts = t.net.mean() / t.net.std(ddof=1) * np.sqrt(len(t))
    f = lambda z: f'n{len(z):4d} {z.net.mean():+.3f} tot {z.net.sum():+7.1f}'
    return f'n {len(t):4d} {t.net.mean():+.3f}% total {t.net.sum():+7.1f} | h1 {f(a)} | h2 {f(b)}  t {ts:+.1f}'
