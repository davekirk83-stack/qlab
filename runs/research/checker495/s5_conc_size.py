"""Concentration, month bootstrap, honest sizing (1% risk), funding drag."""
from lib495 import *
d = load15(); S = Setup(d); rng = np.random.default_rng(5)
t = S.entry(mkP()); N = len(t); yrs = (S.T[-1] - S.T[0]).days / 365.25
R = t.Rn.values
srt = np.sort(R)[::-1]
print(f'TRAIL4H: {N} trades, total {R.sum():+.1f}R; without best 5 {srt[5:].sum():+.1f}R; without best 10 {srt[10:].sum():+.1f}R; without best 20 {srt[20:].sum():+.1f}R; '
      f'best 5 = {srt[:5].sum():+.1f}R = {srt[:5].sum()/R.sum()*100:.0f}% of total; best 10 = {srt[:10].sum()/R.sum()*100:.0f}%; trades >= +5R: {(R>=5).sum()}, >= +10R: {(R>=10).sum()}')
for nm, m in [('to 2023', t.et < '2024'), ('2024-26', t.et >= '2024')]:
    r = np.sort(t.Rn[m].values)[::-1]; print(f'   {nm}: n {m.sum()} total {r.sum():+.1f}R, without best 5 {r[5:].sum():+.1f}R, without best 10 {r[10:].sum():+.1f}R')
by = t.groupby(t.et.dt.year).agg(n=('Rn', 'size'), win=('Rn', lambda x: (x > 0).mean() * 100), R=('Rn', 'sum'), mean=('Rn', 'mean'), best=('Rn', 'max'))
yc = pd.Series(S.c, index=S.T).resample('YE').agg(['first', 'last']); by['BTC_%'] = ((yc['last'] / yc['first'] - 1) * 100).values
print(by.round(2).to_string())
m = t.groupby(t.et.dt.to_period('M')).Rn.sum().reindex(pd.period_range('2020-01', '2026-12', freq='M'), fill_value=0.0)
print(f'months: {len(m)}; positive {int((m>0).sum())} = {100*(m>0).mean():.0f}%; negative {int((m<0).sum())}; median month {m.median():+.2f}R; best {m.max():+.1f}R worst {m.min():+.1f}R; best 5 months = {m.nlargest(5).sum():+.1f}R')
q = t.groupby(t.et.dt.to_period('Q')).Rn.sum(); print(f'quarters positive {int((q>0).sum())} of {len(q)}')
# losing runs
run = best = 0
for x in R:
    run = run + 1 if x <= 0 else 0; best = max(best, run)
cum = np.cumsum(R); pk = np.maximum.accumulate(cum); dd = cum - pk
xt = t.xt.values; last_hi = t.et.values[0]; longest = np.timedelta64(0); hi = -1e9; cur_start = t.et.values[0]; span = None
for i in range(N):
    if cum[i] >= hi: hi = cum[i]; cur_start = xt[i]
    if xt[i] - cur_start > longest: longest = xt[i] - cur_start; span = (cur_start, xt[i])
if S.T.values[-1] - cur_start > longest: longest = S.T.values[-1] - cur_start; span = (cur_start, S.T.values[-1])
i = dd.argmin()
print(f'longest run of consecutive losers: {best}; worst fall {dd.min():.1f}R (bottom {pd.Timestamp(xt[i]).date()}); longest time under water {pd.Timedelta(longest).days} days ({pd.Timestamp(span[0]).date()} to {pd.Timestamp(span[1]).date()}); '
      f'now {cum[-1]-pk[-1]:+.1f}R from the high, last high {pd.Timestamp(cur_start).date()}')
# theoretical losing streak at this win rate
w = (R > 0).mean(); sims = []
for k in range(2000):
    x = rng.random(N) > w; r_ = b_ = 0
    for v in x:
        r_ = r_ + 1 if v else 0; b_ = max(b_, r_)
    sims.append(b_)
print(f'win rate {w*100:.1f}%: over {N} trades a run of losers this long is normal - simulated longest run median {np.median(sims):.0f}, 95th pct {np.percentile(sims,95):.0f}')
# bootstrap by month
def boot(ms, n=20000):
    v = ms.values; s = v[rng.integers(0, len(v), (n, len(v)))].sum(1); return np.percentile(s, [5, 50, 95]), (s <= 0).mean() * 100
for nm, ms in [('whole period', m), ('to 2023', m[:'2023-12']), ('2024-26', m['2024-01':]), ('2021-26 (without 2020)', m['2021-01':])]:
    pc, p0 = boot(ms); print(f'bootstrap by month, {nm}: actual {ms.sum():+.0f}R; 5%..50%..95% {pc[0]:+.0f}..{pc[1]:+.0f}..{pc[2]:+.0f}R; chance total <= 0: {p0:.1f}%')
# excess over the matched random-long control, bootstrap by month: real month R minus control expectation per trade
ctl = 0.147
ex = (t.Rn - ctl).groupby(t.et.dt.to_period('M')).sum().reindex(m.index, fill_value=0.0); pc, p0 = boot(ex)
print(f'bootstrap by month of the EXCESS over the matched random-long average ({ctl:+.3f}R a trade): actual {ex.sum():+.0f}R; 5%..95% {pc[0]:+.0f}..{pc[2]:+.0f}R; chance <= 0: {p0:.1f}%')
# overlap allowed version
ta = S.entry(mkP(), one=False); print('real entry, EVERY signal traded (overlap allowed):', line('', summ(ta)).strip(), ' v independent random long at bullish bars +0.361R')
print('\n=== HONEST SIZE ===')
print(f'trades a year {N/yrs:.0f}; time in market {t.bars.sum()/S.N*100:.0f}%; median hold {t.bars.median()/4:.0f}h, mean {t.bars.mean()/4:.0f}h; winners mean hold {t.bars[t.Rn>0].mean()/96:.1f} days')
print(f'mean net % of position per trade {t.pct.mean()*100:+.3f}% (median {t.pct.median()*100:+.2f}%); mean winner {t.pct[t.Rn>0].mean()*100:+.2f}%, mean loser {t.pct[t.Rn<=0].mean()*100:+.2f}%; sum {t.pct.sum()*100:+.0f}% over {yrs:.1f} years = {t.pct.sum()*100/yrs:+.1f}%/yr on a 1x position held only during trades')
lev = 0.01 / t.riskpct
print(f'1%-risk sizing: position = 1%/stop distance -> median {lev.median():.2f}x the pot, mean {lev.mean():.2f}x, max {lev.max():.2f}x (stop 0.4%); {100*(lev>1).mean():.0f}% of trades need more than 1x (leverage)')
r1 = 0.01 * R; eq = np.cumprod(1 + r1); ddp = (eq / np.maximum.accumulate(np.maximum(eq, 1)) - 1).min()
simple = R.sum() / yrs; cagr = eq[-1] ** (1 / yrs) - 1
print(f'at 1% risk: simple {simple:+.1f}% a year ({R.sum():+.0f}% total); compounded pot x{eq[-1]:.2f} = {cagr*100:+.1f}% a year; worst drawdown {ddp*100:.1f}% of the pot (compounded), {maxdd(R):.1f}% simple')
for nm, msk in [('to 2023', t.et < '2024'), ('2024-26', t.et >= '2024'), ('2021-26', t.et >= '2021')]:
    r_ = R[msk.values]; y_ = {'to 2023': 4.0, '2024-26': yrs - 4, '2021-26': yrs - 1}[nm]; print(f'   {nm}: {r_.sum()/y_:+.1f}% a year simple, worst drawdown {maxdd(r_):.1f}%')
# funding: perp longs pay funding on notional; sum funding prints between fill and exit
f = pd.read_csv('/home/claude/qlab/data_binance/BTCUSDT_fund.csv.gz'); ft = pd.to_datetime(f.t.round().astype('int64') // 1000, unit='s').values; fv = f.f.values
cs = np.concatenate([[0], np.cumsum(fv)])
a = np.searchsorted(ft, t.et.values, side='right'); b = np.searchsorted(ft, t.xt.values, side='right')
fund = cs[b] - cs[a]; fR = fund / t.riskpct.values
print(f'funding (Binance perp rate actually printed while each trade was open): mean {fund.mean()*100:.3f}% of position per trade = {fR.mean():.3f}R a trade; total {fR.sum():.1f}R of the {R.sum():+.1f}R '
      f'-> net of funding {R.mean()-fR.mean():+.3f}R a trade, total {R.sum()-fR.sum():+.1f}R (halves {(R-fR)[(t.et<"2024").values].sum():+.1f}/{(R-fR)[(t.et>="2024").values].sum():+.1f})')
print(f'   average funding over the whole period {fv.mean()*3*365*100:.1f}% a year of notional; a CFD/spread-bet overnight charge is typically higher than this')
# cost sensitivity
for cst in [0.0007, 0.0014, 0.0028]:
    tt = S.entry(mkP(cost=cst)); print(f'   exit cost {cst*100:.2f}%: {tt.Rn.mean():+.3f}R a trade, total {tt.Rn.sum():+.0f}R, halves {tt.Rn[tt.et<"2024"].sum():+.0f}/{tt.Rn[tt.et>="2024"].sum():+.0f}')
