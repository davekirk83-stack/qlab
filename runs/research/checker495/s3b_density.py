"""Why the control's answer depends on how the random portfolios are built: candidate density under one-at-a-time,
and the independent (every random entry simulated on its own) population."""
import time; t0 = time.time()
from lib495 import *
import ctypes as ct
d = load15(); S = Setup(d); rng = np.random.default_rng(7)
p = mkP(); real = S.entry(p); N = len(real); rps = real.riskpct.values; rm = real.Rn.mean()
bo, _ = S.bias('bull'); pool_bull = np.where(bo == 1)[0]; pool_bull = pool_bull[(pool_bull > 10) & (pool_bull < S.N - 2)]
pool_all = np.arange(600, S.N - 2)
print(f'REAL: n {N}, mean {rm:+.3f}R, mean bars held {real.bars.mean():.0f}, time in market {real.bars.sum()/S.N*100:.0f}%')
# independent population: one random-stop long at EVERY bar, each simulated alone (call run_random one candidate at a time via chunks of non-overlap is not possible -> loop single calls)
def indep(pool, reps=1):
    out = []
    TL, TLid, c4, a4, id4 = S.trail('4h', 5)
    for r in range(reps):
        rp = rng.choice(rps, len(pool)); res = np.zeros(8)
        cand = np.ascontiguousarray(pool, np.int32)
        R = np.full(len(pool), np.nan); B = np.zeros(len(pool))
        for i in range(len(pool)):
            n = L.run_random(S.N, S.o, S.h, S.l, S.c, TL, TLid, c4, a4, id4, ct.byref(p), 1, cand[i:i+1], rp[i:i+1], 1, res)
            if n: R[i] = (res[4] - res[5]) / (res[2] - res[3]); B[i] = res[1] - res[0]
        out.append((R, B))
    return out
for nm, pool in [('bullish-bias bars', pool_bull), ('all bars', pool_all[::2])]:
    R, B = indep(pool)[0]; ok = ~np.isnan(R); R = R[ok]; B = B[ok]; pl = pool[ok]
    print(f'\nINDEPENDENT random longs, {nm}: population {len(R)} entries, mean {R.mean():+.3f}R, win {100*(R>0).mean():.1f}%, mean bars {B.mean():.0f}', flush=True)
    yr = S.T.year.values[pl]
    print('   by year mean R:', {int(y): round(float(R[yr == y].mean()), 3) for y in np.unique(yr)})
    m = np.array([R[rng.choice(len(R), N, replace=False)].mean() for _ in range(2000)])
    print(f'   portfolios of {N} drawn from it (overlap allowed): 5%..95% {np.percentile(m,5):+.3f}..{np.percentile(m,95):+.3f}; REAL at percentile {(m<rm).mean()*100:.1f}')
    # blocks of time: moving-block style to respect clustering -> draw by calendar month
    for mult in [0.5, 1.0, 1.25, 1.5, 2, 3, 6]:
        ms = []; ns = []; bs = []; sub = []
        for k in range(400):
            M = int(N * mult); c = np.sort(rng.choice(pool, M, replace=False)); res = S.random(p, c, rng.choice(rps, M), fin=False)
            Rr = (res[:, 4] - res[:, 5]) / (res[:, 2] - res[:, 3]); ms.append(Rr.mean()); ns.append(len(Rr)); bs.append((res[:, 1] - res[:, 0]).sum() / S.N)
        ms = np.array(ms)
        print(f'   one-at-a-time, {mult:>4} x {N} candidates: trades taken {np.mean(ns):4.0f}, time in market {np.mean(bs)*100:3.0f}%, mean R avg {ms.mean():+.3f} 5%..95% {np.percentile(ms,5):+.3f}..{np.percentile(ms,95):+.3f}; REAL at percentile {(ms<rm).mean()*100:.1f}', flush=True)
print('time', time.time() - t0)
