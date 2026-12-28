"""Robustness of TRAIL4H: one change at a time, plus other coins, each with a matched random-long control
(random bars while the bias is bullish, one at a time, candidate count tuned so the number of trades ~ the real number)."""
import time; t0 = time.time()
from lib495 import *
rng = np.random.default_rng(11)
def control(Sx, p, real, trail, bias='bull', n_port=300):
    N = len(real); rps = real.riskpct.values; rm = real.Rn.mean()
    bo, _ = Sx.bias(bias); pool = np.where(bo == 1)[0]; pool = pool[(pool > 10) & (pool < Sx.N - 2)]
    mult = 1.0
    for it in range(8):          # tune candidate count so trades taken ~ N
        M = min(int(N * mult), len(pool)); res = [len(Sx.random(p, np.sort(rng.choice(pool, M, replace=False)), rng.choice(rps, M), trail=trail, fin=False)) for _ in range(6)]
        if np.mean(res) >= 0.97 * N or M == len(pool): break
        mult *= max(1.1, min(2.0, (N / np.mean(res)) ** 1.6))
    ms = []
    for k in range(n_port):
        res = Sx.random(p, np.sort(rng.choice(pool, M, replace=False)), rng.choice(rps, M), trail=trail, fin=False)
        ms.append(((res[:, 4] - res[:, 5]) / (res[:, 2] - res[:, 3])).mean())
    ms = np.array(ms); return ms.mean(), (ms < rm).mean() * 100
rows = []
def go(name, Sx, p, trail=('4h', 5), bias='bull', ctl=True, **kw):
    t = Sx.entry(p, bias=bias, trail=trail, **kw); s = summ(t)
    cm, cp = control(Sx, p, t, trail, bias if bias != 'all' else 'all') if ctl else (np.nan, np.nan)
    rows.append(dict(name=name, n=s['n'], Rn=s['Rn'], h1=s['h1'], h2=s['h2'], t=s['t'], ctl=cm, pct=cp))
    print(f"{line(name, s)} | random-long control {cm:+.3f}R, real at pctile {cp:.0f}", flush=True); return t
d = load15(); S = Setup(d)
print('=== BTC, one change at a time from TRAIL4H (bid entry, bullish 4h swing bias, arm 1R, 5-bar 4h swing lows, 30 days) ===')
go('BASE TRAIL4H', S, mkP())
go('4h trail swing length 3', S, mkP(), trail=('4h', 3))
go('4h trail swing length 9', S, mkP(), trail=('4h', 9))
go('trail starts at 0.5R', S, mkP(armR=0.5))
go('trail starts at 2R', S, mkP(armR=2))
go('trail starts immediately', S, mkP(armR=0))
go('trail on DAILY swing lows (5-bar)', S, mkP(), trail=('1D', 5))
go('trail on daily swing lows (3-bar)', S, mkP(), trail=('1D', 3))
go('chandelier 3xATR(14) 4h from highest close', S, mkP(use_trail=2))
go('chandelier, starts immediately', S, mkP(use_trail=2, armR=0))
go('entry at MARKET (0.14% in)', S, mkP(), market=True)
go('fill-bar stops counted as losses', S, mkP(), skip_fillstop=False)
go('only swing lows new after 1R', S, mkP(newonly=1))
go('BE+RUN', S, mkP(be=1))
go('no 30-day limit', S, mkP(maxbars=10**7))
go('10-day limit', S, mkP(maxbars=960))
print('--- bias variants ---')
S.ht['bull_ema'] = S.ht['ema_bull']
go('bias = 4h close above 50-bar EMA', S, mkP(), bias='ema_bull')
go('no clear bias', S, mkP(), bias='none')
go('against the bias (bearish)', S, mkP(), bias='bear')
go('no bias filter at all', S, mkP(), bias='all')
print('--- mirror shorts ---')
Sf = Setup(flip(d))
go('MIRROR shorts, bearish bias, mirrored 4h trail', Sf, mkP())
go('MIRROR shorts, chandelier', Sf, mkP(use_trail=2))
go('MIRROR shorts, daily swing trail', Sf, mkP(), trail=('1D', 5))
print('--- other coins (TRAIL4H base) and their mirrors ---')
pool = [S.entry(mkP()).assign(sym='BTC')]; poolm = [Sf.entry(mkP()).assign(sym='BTC')]
for sym in ['ETHUSDT', 'SOLUSDT', 'XRPUSDT', 'LINKUSDT']:
    dx = load15(sym); Sx = Setup(dx)
    pool.append(go(sym + ' long', Sx, mkP()).assign(sym=sym)); poolm.append(go(sym + ' mirror short', Setup(flip(dx)), mkP()).assign(sym=sym))
    c = dx.close.values; print(f'      {sym} buy and hold x{c[-1]/c[0]:.2f}; to 2023 x{dx.close[:"2023"].iloc[-1]/c[0]:.2f}; 2024-26 x{c[-1]/dx.close[:"2023"].iloc[-1]:.2f}')
for nm, pl in [('POOLED 5 coins long', pool), ('POOLED 4 alts long', pool[1:]), ('POOLED 5 coins mirror short', poolm)]:
    pp = pd.concat(pl).sort_values('et'); s = summ(pp); print(line(nm, s)); rows.append(dict(name=nm, n=s['n'], Rn=s['Rn'], h1=s['h1'], h2=s['h2'], t=s['t'], ctl=np.nan, pct=np.nan))
r = pd.DataFrame(rows); r.to_csv(HERE + 'robust.csv', index=False)
lg = r[~r.name.str.contains('MIRROR|mirror|POOLED')]
print(f"\nHONEST COUNT (long versions, excl. pooled): {len(lg)} run; positive net {int((lg.Rn>0).sum())}; positive in both halves {int(((lg.h1>0)&(lg.h2>0)).sum())}; "
      f"month-clustered t>=2: {int((lg.t>=2).sum())} (best t {lg.t.max():+.2f}); beat the matched random-long control at >=95th percentile: {int((lg.pct>=95).sum())}; >=90th: {int((lg.pct>=90).sum())}")
mi = r[r.name.str.contains('MIRROR|mirror') & ~r.name.str.contains('POOLED')]
print(f"MIRROR short versions: {len(mi)} run; positive net {int((mi.Rn>0).sum())}; both halves {int(((mi.h1>0)&(mi.h2>0)).sum())}")
print('time', time.time() - t0)
