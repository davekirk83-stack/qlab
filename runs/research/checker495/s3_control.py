"""THE CONTROL: same exit (1R then 4h swing-low trail, 30-day limit, same costs, one at a time, fill-bar stops skipped)
on RANDOM long entries; mirror shorts; buy and hold."""
import time; t0 = time.time()
from lib495 import *
NP = 1000
d = load15(); S = Setup(d); Sf = Setup(flip(d))
split = int(np.searchsorted(S.T.values, np.datetime64('2024-01-01')))
rng = np.random.default_rng(495)

def stats(res):
    R = (res[:, 4] - res[:, 5]) / (res[:, 2] - res[:, 3]); ej = res[:, 0]
    return R, ej

def ctrl(name, Sx, p, real, gen, trail=('4h', 5), n_port=NP):
    N = len(real); out = []; ns = []
    for k in range(n_port):
        cand, rp = gen()
        res = Sx.random(p, cand, rp, trail=trail, fin=False)
        R, ej = stats(res)
        if len(R) > N:
            keep = np.sort(rng.choice(len(R), N, replace=False)); R = R[keep]; ej = ej[keep]
        ns.append(len(R))
        srt = np.sort(R)
        out.append((R.mean(), R.sum(), R[ej < split].sum(), R[ej >= split].sum(), (R > 0).mean(), srt[:-5].sum(), np.median(R), (res[:, 1] - res[:, 0]).mean()))
    out = np.array(out); m = out[:, 0]
    rm = real.Rn.mean(); pct = (m < rm).mean() * 100
    r5 = np.sort(real.Rn.values)[:-5].sum(); h2 = real.Rn[real.ej >= split].sum(); h1 = real.Rn[real.ej < split].sum()
    print(f"{name:<58} trades/portfolio {np.mean(ns):4.0f} (min {np.min(ns)}) | random mean R: avg {m.mean():+.3f} median {np.median(m):+.3f} 5%..95% {np.percentile(m,5):+.3f}..{np.percentile(m,95):+.3f} "
          f"| random win rate {out[:,4].mean()*100:.1f}% | share of random portfolios > 0: {(m>0).mean()*100:.0f}%\n"
          f"{'':<58} REAL {rm:+.3f} is at percentile {pct:.1f} | to-2023 total real {h1:+.0f} v random avg {out[:,2].mean():+.0f} (pctile {(out[:,2]<h1).mean()*100:.0f}) | "
          f"2024-26 real {h2:+.0f} v random avg {out[:,3].mean():+.0f} (pctile {(out[:,3]<h2).mean()*100:.0f}) | total ex-top-5 real {r5:+.0f} v random avg {out[:,5].mean():+.0f} (pctile {(out[:,5]<r5).mean()*100:.0f})",
          flush=True)
    return out

def gen_pool(pool, rps, M):
    def g():
        c = np.sort(rng.choice(pool, M, replace=False)); return c, rng.choice(rps, M)
    return g

def gen_year(pool, real, Sx, mult=1.5):
    yr = Sx.T.year.values; py = yr[pool]; ry = yr[real.ej.values]; rps = real.riskpct.values
    def g():
        cs = [rng.choice(pool[py == y], int(mult * (ry == y).sum()) + 1, replace=False) for y in np.unique(ry)]
        c = np.sort(np.concatenate(cs)); return c, rng.choice(rps, len(c))
    return g

def gen_shift(real, lo=96, hi=480, reps=3):
    ej = np.tile(real.ej.values, reps); rp = np.tile(real.riskpct.values, reps)
    def g():
        s = rng.integers(lo, hi + 1, len(ej)) * rng.choice([-1, 1], len(ej)); c = ej + s
        ok = (c > 10) & (c < S.N - 2); c = c[ok]; r = rp[ok]; o_ = np.argsort(c, kind='stable'); return c[o_], r[o_]
    return g

for label, p in [('TRAIL4H', mkP()), ('BE+RUN', mkP(be=1)), ('TIME7', mkP(use_trail=0, maxbars=672, armR=1e9))]:
    real = S.entry(p); N = len(real); rps = real.riskpct.values
    print(f'\n===== {label}: real {line("", summ(real)).strip()}')
    bo, _ = S.bias('bull'); pool_bull = np.where(bo == 1)[0]; pool_bull = pool_bull[(pool_bull > 10) & (pool_bull < S.N - 2)]
    pool_all = np.arange(600, S.N - 2)
    ctrl('(a) random bars while 4h bias bullish', S, p, real, gen_pool(pool_bull, rps, int(N * 3.0)))
    ctrl('(a2) same, same number of trades per calendar year', S, p, real, gen_year(pool_bull, real, S, 3.0))
    ctrl('(b) random bars any time', S, p, real, gen_pool(pool_all, rps, int(N * 3.0)))
    ctrl('(b2) any time, same number per calendar year', S, p, real, gen_year(pool_all, real, S, 3.0))
    ctrl('(c) real entry bars shifted +/- 1-5 days, own stop %', S, p, real, gen_shift(real))
    if label == 'TRAIL4H':
        ctrl('(c2) real entry bars shifted +/- 1-12 hours', S, p, real, gen_shift(real, 4, 48))
        ctrl('(c3) real entry bars shifted +/- 5-20 days', S, p, real, gen_shift(real, 480, 1920))
    # MIRROR: shorts, bearish bias, mirrored trail (engine on -price)
    realm = Sf.entry(p)   # 'bull' on flipped data = bearish 4h bias
    print(f'  MIRROR shorts with bearish bias: {line("", summ(realm)).strip()}')
    bof, _ = Sf.bias('bull'); pool_bear = np.where(bof == 1)[0]; pool_bear = pool_bear[(pool_bear > 10) & (pool_bear < S.N - 2)]
    ctrl('(m-a) random SHORTS while 4h bias bearish, mirrored exit', Sf, p, realm, gen_pool(pool_bear, realm.riskpct.values, int(len(realm) * 3.0)))
    ctrl('(m-b) random SHORTS any time, mirrored exit', Sf, p, realm, gen_pool(pool_all, realm.riskpct.values, int(len(realm) * 3.0)))
    ctrl('(m-c) mirror entry bars shifted +/- 1-5 days', Sf, p, realm, gen_shift(realm))
    if label == 'TRAIL4H':
        rl = S.entry(p, bias='bear'); print(f'  longs AGAINST bias (bearish): {line("", summ(rl)).strip()}')
        ctrl('(x) random LONGS while 4h bias bearish', S, p, rl, gen_pool(pool_bear, rl.riskpct.values, int(len(rl) * 3.0)))
        rs = Sf.entry(p, bias='bear'); print(f'  shorts AGAINST bias (bullish): {line("", summ(rs)).strip()}')
        ctrl('(y) random SHORTS while 4h bias bullish', Sf, p, rs, gen_pool(pool_bull, rs.riskpct.values, int(len(rs) * 3.0)))
    print('time', time.time() - t0, flush=True)

# buy and hold for scale
real = S.entry(mkP()); c = S.c
lr = np.diff(np.log(c)); tot = np.log(c[-1] / c[0]); yrs = (S.T[-1] - S.T[0]).days / 365.25
inmk = real.bars.sum() / S.N
bo, _ = S.bias('bull'); bof, _ = Sf.bias('bull')
print(f'\nBUY AND HOLD: BTC {c[0]:.0f} -> {c[-1]:.0f} = x{c[-1]/c[0]:.2f} ({(c[-1]/c[0]-1)*100:+.0f}%, log {tot:.2f}) over {yrs:.2f} years')
print(f'TRAIL4H time in market {inmk*100:.1f}% ({real.bars.sum()/96:.0f} days). Buy-and-hold pro rata for that time: log {tot*inmk:.3f} = {np.expm1(tot*inmk)*100:+.1f}%.')
print(f'TRAIL4H sum of net % per trade on an unleveraged position (100% of pot each trade, not compounded): {real.pct.sum()*100:+.1f}% ; compounded {(np.prod(1+real.pct)-1)*100:+.1f}%')
held = np.zeros(S.N, bool)
for a, b in zip(real.ej.values, real.xj.values): held[a:b] = True
print(f'BTC log return actually earned bar-to-bar while a TRAIL4H trade was open (close to close): {lr[held[:-1]].sum():+.3f} ; while flat {lr[~held[:-1]].sum():+.3f}')
print(f'BTC log return while 4h bias bullish ({bo.mean()*100:.0f}% of bars): {lr[bo[1:]==1].sum():+.2f}; bearish ({bof.mean()*100:.0f}%): {lr[bof[1:]==1].sum():+.2f}; neither: {lr[(bo[1:]==0)&(bof[1:]==0)].sum():+.2f}')
for a, b, nm in [('2020', '2024', 'to 2023'), ('2024', '2027', '2024-26')]:
    m = (S.T.values >= np.datetime64(a + '-01-01')) & (S.T.values < np.datetime64(b + '-01-01')); cc = c[m]
    print(f'   {nm}: BTC x{cc[-1]/cc[0]:.2f}')
print(real.groupby(real.et.dt.year).agg(n=('Rn', 'size'), R=('Rn', 'sum'), pct=('pct', 'sum')).round(2).to_string())
yr = pd.Series(c, index=S.T).resample('YE').last(); print('BTC year-end closes', yr.round(0).to_dict())
print('time', time.time() - t0)
