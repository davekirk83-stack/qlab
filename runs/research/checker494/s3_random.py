"""Q4 gross edge, Q5 random-entry comparison, other coins, and an out-of-sample look at the best grid cell."""
import sys, time
sys.path.insert(0, '/home/claude/qlab/runs/research/checker494')
from lib import *
t0 = time.time()
rng = np.random.default_rng(494)
d = load15()
o, h, l, c = [d[x].values.tolist() for x in ['open', 'high', 'low', 'close']]
N = len(d); n7 = 672


def sim(j, e, st, tg, side=1):
    """enter at price e at close of bar j; side=1 long, -1 short. returns gross R"""
    risk = abs(e - st)
    for q in range(j + 1, min(j + n7 + 1, N)):
        if side == 1:
            if o[q] <= st: return (o[q] - e) / risk
            if l[q] <= st: return -1.0
            if h[q] >= tg: return (max(tg, o[q]) - e) / risk
        else:
            if o[q] >= st: return (e - o[q]) / risk
            if h[q] >= st: return -1.0
            if l[q] <= tg: return (e - min(tg, o[q])) / risk
    q = min(j + n7, N - 1)
    return side * (c[q] - e) / risk


print('=== Q4 GROSS v break-even, BTC 15m, 4h swing bias, longs ===')
for e in ['E1', 'E2']:
    for R in [1.0, 2.0, 3.0]:
        t = run(d, entry=e, tgtR=R)
        n = len(t); w = (t.etype == 1).mean(); be = 1 / (1 + R)
        se = np.sqrt(w * (1 - w) / n)
        cost = (t.Rg - t.Rn).mean()
        # net break-even win rate: w*R - (1-w)*(1+c_loss) - w*c_win = 0
        cw = (t.Rg - t.Rn)[t.etype == 1].mean(); cl = (t.Rg - t.Rn)[t.etype != 1].mean()
        be_net = (1 + cl) / (R + 1 + cl - cw)
        seR = t.Rg.std() / np.sqrt(n)
        print(f'{e} {R:.0f}R: n={n} win {w*100:.1f}% (+/-{1.96*se*100:.1f}) | gross break-even {be*100:.1f}% | net break-even {be_net*100:.1f}% | '
              f'gross mean {t.Rg.mean():+.3f}R (95% +/-{1.96*seR:.3f}) | cost {cost:.3f}R a trade | net {t.Rn.mean():+.3f}R')

print('\n=== Q5 RANDOM COMPARISON (gross R, 2R target, same % stop distance) ===')
ht = htf_state(d, '4h'); io = align(ht, d.index)
bull = np.where(io >= 0, ht.bull.values[np.maximum(io, 0)], False)
yr = d.index.year.values
for e in ['E1', 'E2']:
    t = run(d, entry=e)
    ej = t.ej.values; rp = t.riskpct.values
    # (a) same bar, same distance, both directions from the bar close
    L = np.array([sim(j, c[j], c[j] * (1 - r), c[j] * (1 + 2 * r), 1) for j, r in zip(ej, rp)])
    S = np.array([sim(j, c[j], c[j] * (1 + r), c[j] * (1 - 2 * r), -1) for j, r in zip(ej, rp)])
    print(f'{e}: actual gross {t.Rg.mean():+.3f}R win {(t.etype==1).mean()*100:.1f}% | at the SAME entry bars from the bar close with the same % distance: '
          f'long {L.mean():+.3f}R, short {S.mean():+.3f}R, coin-flip direction {(L.mean()+S.mean())/2:+.3f}R')
    # (b) random bar in the same bias state (bullish), same calendar year, same risk %, long; 40 draws per trade
    K = 40
    pools = {y: np.where(bull & (yr == y) & (np.arange(N) < N - 2))[0] for y in np.unique(yr)}
    poolsA = {y: np.where((yr == y) & (np.arange(N) < N - 2))[0] for y in np.unique(yr)}
    Rb = np.empty((len(t), K)); Ra = np.empty((len(t), K))
    for i, (j, r) in enumerate(zip(ej, rp)):
        y = yr[j]
        for k, q in enumerate(rng.choice(pools[y], K)):
            Rb[i, k] = sim(q, c[q], c[q] * (1 - r), c[q] * (1 + 2 * r), 1)
        for k, q in enumerate(rng.choice(poolsA[y], K)):
            sd = 1 if rng.random() < 0.5 else -1
            Ra[i, k] = sim(q, c[q], c[q] * (1 - sd * r), c[q] * (1 + sd * 2 * r), sd)
    mb = Rb.mean(0); ma = Ra.mean(0)      # K independent random portfolios of the same size
    print(f'   random bar in bullish-bias time, long, same year + same stop %: mean {Rb.mean():+.3f}R, win {(Rb>1.5).mean()*100:.1f}%; '
          f'{K} random portfolios of {len(t)} trades range {mb.min():+.3f}..{mb.max():+.3f} (sd {mb.std():.3f}); '
          f'actual beats {(t.Rg.mean() > mb).mean()*100:.0f}% of them')
    print(f'   random bar any time, coin-flip direction:                         mean {Ra.mean():+.3f}R, win {(Ra>1.5).mean()*100:.1f}%; '
          f'range {ma.min():+.3f}..{ma.max():+.3f} (sd {ma.std():.3f}); actual beats {(t.Rg.mean() > ma).mean()*100:.0f}% of them')
print('time', time.time() - t0)

print('\n=== OTHER COINS (15m from 5m), E2 2R and E1 2R, long and mirror short ===')
coins = {}
for s in ['ETHUSDT', 'SOLUSDT', 'XRPUSDT', 'LINKUSDT']:
    d5 = load5(s); coins[s] = d5
    dd = resample(d5, '15min')
    for e in ['E2', 'E1']:
        for side in ['long', 'short']:
            t = run(flip(dd) if side == 'short' else dd, entry=e)
            print(line(f'{s} {e} {side} ({dd.index[0].date()}..{dd.index[-1].date()})', summ(t)))

print('\n=== BEST GRID CELL (1h entry, 9-bar swings, daily bias, longs) on the other coins = unseen data ===')
allR = []
for s in ['BTCUSDT', 'ETHUSDT', 'SOLUSDT', 'XRPUSDT', 'LINKUSDT']:
    dd = resample(load15() if s == 'BTCUSDT' else coins[s], '1h')
    for e, R in [('E2', 2.0), ('E1', 3.0), ('E2', 3.0)]:
        for side in ['long', 'short']:
            t = run(flip(dd) if side == 'short' else dd, tfmin=60, swing_n=9, bias_rule='1D', entry=e, tgtR=R)
            print(line(f'{s} 1h sw9 biasD {e} {R:.0f}R {side}', summ(t)))
            if s != 'BTCUSDT' and side == 'long': allR.append((e, R, t))
for e, R in [('E2', 2.0), ('E1', 3.0), ('E2', 3.0)]:
    tt = pd.concat([t for a, b, t in allR if a == e and b == R])
    print(line(f'4 other coins pooled, long, {e} {R:.0f}R', summ(tt)))
print('time', time.time() - t0)
