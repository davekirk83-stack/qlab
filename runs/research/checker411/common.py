"""Independent checker 411 - own loader, cost and trade code. Does not import src/research."""
import numpy as np, pandas as pd, os
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', '..'))
NAMES = 'AEX ASX CAC DAX DJI FTSE HSI IBEX KOSPI N225 NDX RUT SMI SPX STOXX50 TSX'.split()
TZ = dict(AEX='Europe/Amsterdam', ASX='Australia/Sydney', CAC='Europe/Paris', DAX='Europe/Berlin', DJI='America/New_York',
          FTSE='Europe/London', HSI='Asia/Hong_Kong', IBEX='Europe/Madrid', KOSPI='Asia/Seoul', N225='Asia/Tokyo',
          NDX='America/New_York', RUT='America/New_York', SMI='Europe/Zurich', SPX='America/New_York',
          STOXX50='Europe/Berlin', TSX='America/Toronto')
RT = 0.0003; FIN = 0.07 / 365.0
PERIODS = [('2000-09', 2000, 2009), ('2010-17', 2010, 2017), ('2018-26', 2018, 2026)]

def load(name, local=True):
    d = pd.read_csv(os.path.join(ROOT, 'data_daily', name + '.csv'), index_col=0, parse_dates=True)
    idx = d.index.tz_convert(TZ[name]) if local else d.index
    d.index = pd.DatetimeIndex(idx.tz_localize(None).normalize())
    d = d[~d.index.duplicated(keep='last')].sort_index()
    return d

def rsi_wilder(c, n):
    ch = c.diff(); up = ch.clip(lower=0); dn = (-ch).clip(lower=0)
    au = up.ewm(alpha=1.0 / n, adjust=False, min_periods=n).mean()
    ad = dn.ewm(alpha=1.0 / n, adjust=False, min_periods=n).mean()
    return 100 - 100 / (1 + au / ad)

def net(entry_px, exit_px, nights):
    return exit_px / entry_px - 1 - RT - FIN * nights

def stats(tr, nmk=None, label=''):
    """tr: DataFrame with columns mkt, entry (date), exit (date), ret (net)."""
    if len(tr) == 0: return label + ': no trades'
    r = tr.ret.values
    g = tr.groupby('entry').ret.sum()           # date-clustered t
    n = len(r); m = r.mean()
    se = np.sqrt((g.values - 0).__pow__(2).sum() - 0) / n if False else np.sqrt(((g - m * tr.groupby('entry').ret.count()) ** 2).sum()) / n
    t = m / se if se > 0 else np.nan
    s = '%s: %d trades, avg %+.1fbp, win %.0f%%, t(date) %+.1f' % (label, n, m * 1e4, (r > 0).mean() * 100, t)
    yr = tr.entry.dt.year
    for nm, a, b in PERIODS:
        x = tr.ret[(yr >= a) & (yr <= b)]
        s += ' | %s %+.1fbp (%d)' % (nm, x.mean() * 1e4 if len(x) else np.nan, len(x))
    return s
