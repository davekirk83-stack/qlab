"""Independent checker 487 - shared loaders. Own code; does not import src/research."""
import numpy as np, pandas as pd, os
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', '..'))
DB = os.path.join(ROOT, 'data_binance')
P1 = ('2020-01-01', '2022-12-31'); P2 = ('2023-01-01', '2026-11-30'); PF = ('2020-01-01', '2026-11-30')
PERIODS = {'2020-22': P1, '2023-26': P2, 'full': PF}

def load_daily(sym='BTCUSDT'):
    d = pd.read_csv(os.path.join(DB, 'daily', f'{sym}_1d.csv.gz'))
    d['t'] = pd.to_datetime(d['t']); d = d.set_index('t').sort_index()
    full = pd.date_range(d.index[0], d.index[-1], freq='D')
    assert len(full) == len(d), f'{sym}: missing daily bars {len(full)-len(d)}'
    lc = np.log(d['close'])
    out = pd.DataFrame({'close': d['close']})
    for h in (1, 7, 30):
        out[f'f{h}'] = lc.shift(-h) - lc          # forward log return from close of D
    out['r'] = lc - lc.shift(1)                   # return earned over day D (close D-1 -> close D)
    out['p7'] = lc - lc.shift(7)                  # own trailing 7-day return known at close D
    return out

def load_funding(sym='BTCUSDT'):
    f = pd.read_csv(os.path.join(DB, f'{sym}_fund.csv.gz'))
    ts = pd.to_datetime((f['t'] / 1000).round().astype('int64'), unit='s')
    return pd.Series(f['f'].values, index=ts).sort_index()

def fund_mean(fund, days_index, window, variant='strict'):
    """Mean funding over the `window` days ending at the close of each day D (close = D+1 00:00).
    variant 'strict'   : stamps in [close-window, close)  -> last stamp used is D 16:00 (known 8h before close)
    variant 'incl'     : stamps in (close-window, close]  -> includes the stamp AT the close instant (D+1 00:00)
    Requires a (near) full window of stamps."""
    hrs = fund.index.hour.unique()
    s = fund.copy()
    # cumulative sums on an 8h grid
    grid = pd.date_range(s.index[0].floor('D'), s.index[-1].ceil('D'), freq='8h')
    g = s.reindex(grid)                              # NaN where a stamp is missing
    val = g.fillna(0.0).cumsum(); cnt = g.notna().astype(int).cumsum()
    close = days_index + pd.Timedelta(days=1)
    if variant == 'strict':
        hi = close - pd.Timedelta(hours=8)
    else:
        hi = close
    lo = hi - pd.Timedelta(days=window)
    vh = val.reindex(hi).values; vl = val.reindex(lo).values
    ch = cnt.reindex(hi).values; cl = cnt.reindex(lo).values
    n = ch - cl
    m = (vh - vl) / np.where(n > 0, n, np.nan)
    m[~(n >= 3 * window - 1)] = np.nan
    return pd.Series(m, index=days_index)

def episodes(sig, gap=0):
    """Runs of consecutive True days; runs separated by <= gap False days are merged. Returns episode id (-1 off)."""
    idx = np.flatnonzero(sig.values)
    eid = np.full(len(sig), -1); k = -1; prev = None
    for i in idx:
        if prev is None or i - prev > gap + 1: k += 1
        eid[i] = k; prev = i
    return pd.Series(eid, index=sig.index)

def maxdd(logeq):
    eq = np.asarray(logeq); return float((eq - np.maximum.accumulate(eq)).min())
