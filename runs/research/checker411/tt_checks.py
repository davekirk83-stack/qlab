import numpy as np, pandas as pd
from common import *
from tt import *
pd.set_option('display.width', 250)
t = build(True, 0, False)
A = t; U = t[t.mkt.isin(US)]
print('== holiday effects: trades with nights>1:', (t.nights > 1).sum(), 'avg bp', round(t.ret[t.nights > 1].mean() * 1e4, 1), '| B1 subset', ((t.nights > 1) & (t.spx_below == 1)).sum(), round(t.ret[(t.nights > 1) & (t.spx_below == 1)].mean() * 1e4, 1))
print('== ASX only, UTC dates vs local dates (B1)')
for loc in (False, True):
    x = tt_trades('ASX', loc); x['spx_below'] = attach_spx(x, 200, loc)
    print('  local=%s' % loc, stats(x, label='unf'), '\n            ', stats(x[x.spx_below == 1], label='B1'))
print('== S&P state lagged one more session (strictly safe everywhere)')
for lab, sub in (('all16', A), ('SPX+NDX', U)):
    s2 = attach_spx(sub, 200, True, 'prev2'); print(stats(sub[s2 == 1], label='B1 lag2 ' + lab))
print('== 3a. other weekdays, same rule (down close on day X -> buy close, sell next close), S&P below 200d prev day')
for wd, nm in enumerate(['Mon', 'Tue', 'Wed', 'Thu', 'Fri']):
    x = build(True, wd, False)
    for lab, sub in (('all16', x), ('SPX+NDX', x[x.mkt.isin(US)])):
        b = sub[sub.spx_below == 1]; a = sub[sub.spx_below == 0]
        print('  %s %-8s unf %+6.1fbp (%d) | below %+6.1fbp (%d) | above %+6.1fbp (%d) | below excl 2008-09,2020 %+6.1fbp' % (nm, lab, sub.ret.mean() * 1e4, len(sub), b.ret.mean() * 1e4, len(b), a.ret.mean() * 1e4, len(a), b.ret[~b.entry.dt.year.isin([2008, 2009, 2020])].mean() * 1e4))
    if wd == 0:
        y = build(True, 0, False, down=False)
        for lab, sub in (('all16', y), ('SPX+NDX', y[y.mkt.isin(US)])):
            b = sub[sub.spx_below == 1]
            print('  Mon UP  %-8s unf %+6.1fbp (%d) | below %+6.1fbp (%d)' % (lab, sub.ret.mean() * 1e4, len(sub), b.ret.mean() * 1e4, len(b)))
print('== 3b. B1 excluding crash years')
for lab, sub in (('all16', A), ('SPX+NDX', U)):
    b = sub[sub.spx_below == 1]; y = b.entry.dt.year
    print(stats(b[~y.isin([2008, 2009, 2020])], label='B1 excl 2008-09 & 2020 ' + lab))
    print(stats(b[~y.isin([2008, 2009])], label='B1 excl 2008-09 ' + lab))
    print(stats(b[y.isin([2008, 2009, 2020])], label='B1 ONLY 2008-09 & 2020 ' + lab))
    un = sub[~sub.entry.dt.year.isin([2008, 2009, 2020])]
    print('   unfiltered excl same years %+.1fbp (%d); above excl %+.1fbp' % (un.ret.mean() * 1e4, len(un), un.ret[un.spx_below == 0].mean() * 1e4))
    # top weeks
    g = b.groupby('entry').ret.sum().sort_values(ascending=False)
    print('   total sum %.1f%%; top 10 dates sum %.1f%%: %s' % (b.ret.sum() * 100, g.head(10).sum() * 100, ', '.join('%s %+.0f%%' % (d.date(), v * 100) for d, v in g.head(10).items())))
    print('   worst 5 dates: %s' % ', '.join('%s %+.0f%%' % (d.date(), v * 100) for d, v in g.tail(5).items()))
    k = int(len(b) * 0.01); s = b.ret.sort_values()
    print('   avg after dropping best 1%% of trades %+.1fbp; best & worst 1%% %+.1fbp; median trade %+.1fbp' % (s.iloc[:-k].mean() * 1e4, s.iloc[k:-k].mean() * 1e4, s.median() * 1e4))
print('== 3c. year by year, B1')
for lab, sub in (('all16', A), ('SPX+NDX', U)):
    b = sub[sub.spx_below == 1]
    g = b.groupby(b.entry.dt.year).ret.agg(['count', 'mean', 'sum'])
    print(' ', lab, 'years with trades %d, positive %d' % (len(g), (g['sum'] > 0).sum()))
    print('   ' + ' '.join('%d:%+.0fbp(%d)' % (y, r['mean'] * 1e4, r['count']) for y, r in g.iterrows()))
    g2 = sub.groupby(sub.entry.dt.year).ret.sum(); print('   unfiltered: years %d, positive %d' % (len(g2), (g2 > 0).sum()))
print('== 4. fragility')
for n in (100, 150, 200, 250, 300):
    for lab, sub in (('all16', A), ('SPX+NDX', U)):
        st = attach_spx(sub, n, True)
        print('  S&P %dd: below %+6.1fbp (%d) | above %+6.1fbp (%d)   %s' % (n, sub.ret[st == 1].mean() * 1e4, (st == 1).sum(), sub.ret[st == 0].mean() * 1e4, (st == 0).sum(), lab))
for lab, sub in (('all16', A), ('SPX+NDX', U)):
    print(stats(sub[sub.own_below_prev == 1], label='own index below own 200d, prev day ' + lab)); print(stats(sub[sub.own_below_prev == 0], label='   own above, prev day ' + lab))
    print(stats(sub[sub.own_below_now == 1], label='own index below own 200d AT Monday close ' + lab)); print(stats(sub[sub.own_below_now == 0], label='   own above at Monday close ' + lab))
st_now = attach_spx(U, 200, True, 'now')
print(stats(U[st_now == 1], label='S&P state at Monday close itself, SPX+NDX')); print(stats(U[st_now == 0], label='   above, at Monday close, SPX+NDX'))
nonus = A[~A.mkt.isin(['SPX', 'NDX', 'DJI', 'RUT'])]
print(stats(nonus[nonus.spx_below == 1], label='B1 the 12 non-US indices')); print(stats(nonus[nonus.spx_below == 0], label='   above, 12 non-US'))
print('  per market B1 / above (bp, n):')
for m in NAMES:
    x = A[A.mkt == m]; b = x[x.spx_below == 1]; a = x[x.spx_below == 0]
    print('   %-8s below %+6.1f (%3d)  above %+6.1f (%3d)  unf %+6.1f' % (m, b.ret.mean() * 1e4, len(b), a.ret.mean() * 1e4, len(a), x.ret.mean() * 1e4))
print('== 5. live-book question, per market')
def book(x, lab):
    x = x.sort_values('entry'); yrs = 26.92
    eq = (1 + x.ret).cumprod(); dd = (eq / eq.cummax().clip(lower=1) - 1).min()
    cs = x.ret.cumsum(); dd2 = (cs - cs.cummax().clip(lower=0)).min()
    print('   %-22s %4d trades, %4.1f/yr, avg %+6.1fbp, sum %+6.1f%% = %+5.2f%%/yr (compounded %+5.2f%%/yr), worst fall %5.1f%% (sum-basis %5.1f%%)' % (lab, len(x), len(x) / yrs, x.ret.mean() * 1e4, x.ret.sum() * 100, x.ret.sum() * 100 / yrs, (eq.iloc[-1] ** (1 / yrs) - 1) * 100, dd * 100, dd2 * 100))
for m in US:
    x = A[A.mkt == m]; print(' ', m)
    book(x, 'all down Mondays'); book(x[x.spx_below == 1], 'S&P below 200d only'); book(x[x.spx_below != 1], 'skipped (above/warm-up)')
    for nm, a, b in PERIODS:
        y = x[(x.entry.dt.year >= a) & (x.entry.dt.year <= b)]; s = y[y.spx_below != 1]
        print('      skipped trades %s: %+.1fbp (%d), sum %+.1f%%' % (nm, s.ret.mean() * 1e4, len(s), s.ret.sum() * 100))
    s = x[x.spx_below != 1]; g = s.groupby(s.entry.dt.year).ret.sum(); print('      skipped trades: positive years %d of %d; gross of costs avg %+.1fbp' % ((g > 0).sum(), len(g), (s.ret.mean() + RT + FIN * s.nights.mean()) * 1e4))
