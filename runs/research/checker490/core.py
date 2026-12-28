"""Independent rebuild (checker490). Written from the rule text only.
Builds: liquidation levels, tap events, toxicity series, per-tap ladder and single results.
Saves taps.pkl for the analysis script."""
import numpy as np, pandas as pd, pickle, time, os
from zoneinfo import ZoneInfo

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
COST = 0.0009 + 0.0005
LIFE = 2880  # 30 days of 15m bars


def load():
    d = pd.read_csv(os.path.join(ROOT, 'data_binance/BTCUSDT_15m_taker.csv.gz'), index_col=0, parse_dates=True)
    d = d[~d.index.duplicated()].sort_index()
    return d


def levels(d):
    lo, hi, vol = d.low.values, d.high.values, d.vol.values
    n = len(d)
    avg = d.vol.rolling(1000).mean().values
    r = vol / avg - 1
    # pivot: extreme of [i-5 .. i+2]
    pl = d.low.rolling(8).min().shift(-2).values
    ph = d.high.rolling(8).max().shift(-2).values
    is_pl = (lo == pl)
    is_ph = (hi == ph)
    thr = [0.20, 0.10, 0.05, 0.025, 0.0125]
    P = [0.0049, 0.0147, 0.0338, 0.0467, 0.06115]
    Q = [0.0051, 0.0155, 0.0370, 0.0511, 0.06705]
    tier = np.full(n, -1)
    for t in range(4, -1, -1):
        tier[r > thr[t]] = t
    out = {}
    for side, isp, px, pct in (('L', is_pl, lo, P), ('S', is_ph, hi, Q)):
        idx = np.where(isp & (tier >= 0))[0]
        lv = np.array([px[i] * (1 - pct[tier[i]]) if side == 'L' else px[i] * (1 + pct[tier[i]]) for i in idx])
        touch = np.full(len(idx), 10**9)
        for k, i in enumerate(idx):
            a = i + 3  # live from i+2 (cannot be touched at i+1/i+2 by construction for 8-bar pivot)
            a = i + 2
            b = min(n, i + 2 + LIFE + 1)
            if a >= n:
                continue
            seg = lo[a:b] <= lv[k] if side == 'L' else hi[a:b] >= lv[k]
            if seg.any():
                touch[k] = a + int(np.argmax(seg))
        out[side] = pd.DataFrame({'i': idx, 'lv': lv, 'tier': tier[idx], 'touch': touch,
                                  'born': idx + 2, 'dead': np.minimum(touch, idx + 2 + LIFE)})
    return out


def cpi_mask(d):
    txt = open(os.path.join(ROOT, 'data_cpi_dates.txt')).read().split()
    days = set(txt)
    ny = d.index.tz_localize('UTC').tz_convert(ZoneInfo('America/New_York'))
    ds = ny.strftime('%Y-%m-%d')
    mins = ny.hour * 60 + ny.minute
    return np.array([x in days for x in ds]) & (mins >= 8 * 60 + 15) & (mins < 10 * 60 + 30)


def taps(d, lv, use_cpi=True):
    L, S = lv['L'], lv['S']
    Lt = L[L.touch < 10**9].sort_values(['touch', 'lv'], ascending=[True, False])
    cpi = cpi_mask(d) if use_cpi else np.zeros(len(d), bool)
    Lborn, Ldead, Llv = L.born.values, L.dead.values, L.lv.values
    Sborn, Sdead, Slv = S.born.values, S.dead.values, S.lv.values
    ev = []
    seen = set()
    for j, x, li in zip(Lt.touch.values, Lt.lv.values, Lt.index.values):
        if j < 2000 or j in seen:
            continue
        t = j - 1
        # live at t: born <= t and not yet touched/expired at t (dead > t)
        livL = (Lborn <= t) & (Ldead > t) & (Llv < x) & (Llv >= x * 0.9)
        livL[li] = False
        if not livL.any():
            continue
        livS = (Sborn <= t) & (Sdead > t) & (Slv > x) & (Slv <= x * 1.1)
        if not livS.any():
            continue
        seen.add(j)   # one event per bar: highest qualifying level touched in the bar
        if cpi[j]:
            continue
        ev.append((j, x, int(L.tier.values[li])))
    return pd.DataFrame(ev, columns=['j', 'lv', 'tier'])


def tox(d, W=12):
    delta = 2 * d.tb - d.vol
    sd = delta.rolling(W).sum()
    sv = d.vol.rolling(W).sum()
    T = sd.abs() / sv
    sign = sd / sv
    # percentile within the PREVIOUS 2880 bars (current excluded), min 500
    rk = T.rolling(2881, min_periods=501).rank(method='min')
    cnt = T.rolling(2881, min_periods=501).count()
    rank = (rk - 1) / (cnt - 1)
    cool = T < T.shift(3)
    return T.values, sign.values, rank.values, cool.values


def ladder(d, j, L, w=(0.1, 0.2, 0.3, 0.4), strict=False):
    """returns (pct of full budget, exit bar, reason, filled weight)"""
    o, h, l, c = d
    n = len(c)
    bids = [L, L * 0.99, L * 0.98, L * 0.97]
    stop = L * 0.96
    filled = [False] * 4
    q = 0.0; cost = 0.0
    end = min(j + 672, n - 1)
    for k in range(j, end + 1):
        new = False
        if k - j <= 192:
            for b in range(4):
                if not filled[b] and l[k] <= bids[b]:
                    filled[b] = True; q += w[b] / bids[b]; cost += w[b]; new = True
        if l[k] <= stop:
            return (q * stop * (1 - COST) - cost) * 100, k, 'stop', cost
        if k > j and q > 0:
            tp = cost / q * 1.03
            if h[k] >= tp and not (strict and new and c[k] < tp):
                return (q * tp - cost) * 100, k, 'tp', cost
        if k == end:
            return (q * c[k] * (1 - COST) - cost) * 100, k, 'time', cost


def single(d, j, L, mode='budget', first_bar_tp=False, bwin=288):
    o, h, l, c = d
    n = len(c)
    stop = L * 0.96; t1 = L * 1.01; t2 = L * 1.03; b2 = L * 0.99
    q = 0.5 / L; cost = 0.5; proc = 0.0
    f2 = False; tp1 = False
    end = min(j + 288, n - 1)
    for k in range(j, end + 1):
        if not f2 and not tp1 and k - j <= bwin and l[k] <= b2:
            f2 = True; q += 0.5 / b2; cost += 0.5
        if l[k] <= stop:
            return (proc + q * stop * (1 - COST) - cost) * 100, k, 'stop'
        if k > j or first_bar_tp:
            if not tp1 and h[k] >= t1:
                tp1 = True
                if mode == 'budget':      # half of the full budget goes at +1%
                    s = min(q, 0.5 / L) if not f2 else q / 2
                else:                     # half of whatever is held
                    s = q / 2
                proc += s * t1; q -= s
                if q <= 1e-12:
                    return (proc - cost) * 100, k, 'tp1all'
            if tp1 and h[k] >= t2:
                return (proc + q * t2 - cost) * 100, k, 'tp2'
        if k == end:
            return (proc + q * c[k] * (1 - COST) - cost) * 100, k, 'time'


def gate200(d):
    dc = d.close.resample('1D').last().dropna()
    g = (dc > dc.rolling(200).mean()).shift(1)   # yesterday's close vs its 200d mean
    day = d.index.normalize()
    return g.reindex(day).fillna(False).values.astype(bool)


if __name__ == '__main__':
    t0 = time.time()
    d = load()
    lv = levels(d)
    print('levels L/S', len(lv['L']), len(lv['S']), 'touched', (lv['L'].touch < 10**9).sum(), round(time.time() - t0, 1))
    ev = taps(d, lv)
    ev_nocpi = taps(d, lv, use_cpi=False)
    print('taps', len(ev), 'without CPI rule', len(ev_nocpi), round(time.time() - t0, 1))
    arr = (d.open.values, d.high.values, d.low.values, d.close.values)
    for nm, fn in (('lad', lambda j, L: ladder(arr, j, L)),
                   ('lad_strict', lambda j, L: ladder(arr, j, L, strict=True)),
                   ('lad_2332', lambda j, L: ladder(arr, j, L, w=(0.2, 0.3, 0.3, 0.2))),
                   ('sgl', lambda j, L: single(arr, j, L)),
                   ('sgl_held', lambda j, L: single(arr, j, L, mode='held')),
                   ('sgl_fb', lambda j, L: single(arr, j, L, first_bar_tp=True)),
                   ('sgl_b48', lambda j, L: single(arr, j, L, bwin=192))):
        res = [fn(j, L) for j, L in zip(ev.j.values, ev.lv.values)]
        ev[nm] = [r[0] for r in res]
        ev[nm + '_x'] = [r[1] for r in res]
        ev[nm + '_why'] = [r[2] for r in res]
        print(nm, round(time.time() - t0, 1))
    ev['gate'] = gate200(d)[ev.j.values]
    ev['time'] = d.index[ev.j.values]
    pickle.dump({'ev': ev, 'ev_nocpi': ev_nocpi}, open(os.path.join(HERE, 'taps.pkl'), 'wb'))
    print(ev.groupby(ev.time.dt.year).size())
    print('gated', ev.gate.sum())
