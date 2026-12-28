"""Q5: 7-day hold entered each day (7 overlapping tranches of 1/7) v only entering on signal days. Cost 0.18% round trip."""
import numpy as np, pandas as pd
from common import *
RT = 0.0018
d = load_daily(); fu = load_funding()
days = d.index[(d.index >= '2019-12-31') & (d.index <= '2026-11-30')]
x = d.loc['2020-01-01':'2026-11-30'].copy(); x['m'] = fund_mean(fu, days, 7, 'strict').reindex(x.index)
x = x[x.m.notna() & x.f7.notna()]; x['sig'] = x.m < 0
x['sig_lag'] = (x.m.shift(1) < 0)
def tranche_book(entry, x):
    """entry flag at close D -> tranche of 1/7 held for next 7 daily returns. Costs: each tranche pays RT/7... as a book,
    consecutive entries roll, so also report the 'netted' version (only pay on change of total exposure)."""
    e = entry.astype(float).values; n = len(e)
    expo = np.convolve(e, np.ones(7))[:n] / 7.0            # exposure during day D+1 (return f1 at D) = entries in D-6..D
    r = x.f1.values
    gross = expo * r
    cost_tr = e * RT / 7.0                                  # every tranche pays its own round trip
    chg = np.abs(np.diff(np.r_[0.0, expo, 0.0])); cost_net = np.zeros(n); cost_net += chg[:n] * RT / 2; cost_net[-1] += chg[n] * RT / 2
    return expo, gross, gross - cost_tr, gross - cost_net
def stats(net, expo, lab, yrs):
    eq = np.cumsum(net); dd = maxdd(np.r_[0, eq]); tim = expo.sum()
    sd = net.std(ddof=1) * np.sqrt(365)
    return (f'  {lab:44s} total {eq[-1]:+7.1%} | per yr {eq[-1]/yrs:+6.1%} | time in mkt {expo.mean():5.1%} | per day in mkt {net.sum()/tim if tim>0 else np.nan:+.3%} | '
            f'ann vol {sd:5.1%} | Sharpe {net.mean()*365/sd:4.2f} | maxDD {dd:+6.1%} | ret/yr over |DD| {eq[-1]/yrs/abs(dd) if dd<0 else np.nan:4.2f}')
for pn in ('2020-22', '2023-26', 'full'):
    a, b = PERIODS[pn]; g = x.loc[a:b]; yrs = len(g) / 365.25
    print(f'\n=== {pn} ({len(g)} entry days) — per-trade view (7-day hold, log return, net of {RT:.2%})')
    for lab, mk in (('all entries', np.ones(len(g), bool)), ('signal entries', g.sig.values), ('signal lagged 1d', g.sig_lag.values), ('non-signal entries', ~g.sig.values)):
        t = g.f7.values[mk] - RT
        # worst intra-trade? use trade-level: worst, 5th pct
        print(f'  {lab:20s} n {mk.sum():4d} | mean net {t.mean():+.2%} | median {np.median(t):+.2%} | hit {(t>0).mean():.0%} | 5th pct {np.percentile(t,5):+.1%} | worst {t.min():+.1%} | per day held {t.mean()/7:+.3%}')
    print('  -- book view (overlapping 1/7 tranches); all figures sums of log returns')
    for lab, en in (('always enter (= ~buy & hold)', pd.Series(True, index=g.index)), ('enter only on signal days', g.sig), ('enter only on signal, lagged 1 day', g.sig_lag), ('enter only on NON-signal days', ~g.sig)):
        expo, gross, net_tr, net_net = tranche_book(en, g)
        print(stats(net_tr, expo, lab + ' [each tranche pays 0.18%]', yrs))
        if lab.startswith('enter only on signal days') or lab.startswith('always'):
            print(stats(net_net, expo, lab + ' [netted rolls]', yrs))
    # scaled to the same average exposure: signal book levered to 100% while on is the Q1 book
    pos = g.sig.astype(float).values; sw = np.abs(np.diff(np.r_[0, pos, 0])); net = pos * g.f1.values; net -= RT / 2 * sw[:-1]; net[-1] -= RT / 2 * sw[-1]
    print(stats(net, pos, 'long only WHILE signal on (1-day book)', yrs))
    bh = g.f1.values; print(stats(bh, np.ones(len(g)), 'buy & hold', yrs))
    # what the filter gives up
    print(f'  return captured: signal entries hold {g.sig.mean():.1%} of tranches; buy&hold total {bh.sum():+.1%}; signal-entry book {tranche_book(g.sig, g)[2].sum():+.1%}; '
          f'non-signal book {tranche_book(~g.sig, g)[2].sum():+.1%}')
