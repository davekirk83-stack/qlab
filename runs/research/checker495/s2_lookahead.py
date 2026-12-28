"""Look-ahead audit of the 4h trail. (1) truncation test: every array the engine reads at bar j is recomputed on data
cut off at bar j and must be identical. (2) independent pure-python re-simulation of every TRAIL4H trade with 4h swings
built a different way, logging every stop raise with the time the swing became known."""
import time; t0 = time.time()
from lib495 import *
d = load15(); S = Setup(d)
TL, TLid, c4, a4, id4 = S.trail('4h', 5); bo, bc = S.bias('bull')
rng = np.random.default_rng(1); bad = 0; n = 0
for j in rng.integers(5000, S.N - 1, 60):
    Sj = Setup(d.iloc[:j + 1]); a = Sj.trail('4h', 5); b = Sj.bias('bull')
    for full, cut in [(TL, a[0]), (TLid, a[1]), (c4, a[2]), (a4, a[3]), (bo, b[0]), (bc, b[1]), (S.SLl, Sj.SLl), (S.SHl, Sj.SHl)]:
        x, y = full[j], cut[j]; n += 1
        if not (x == y or (x != x and y != y) or abs(x - y) < 1e-9 * max(1, abs(x))): bad += 1; print('MISMATCH at', j, x, y)
print(f'truncation test: {n} values at 60 random bars, mismatches {bad}', time.time() - t0, flush=True)

# independent re-simulation
t = pd.read_csv(HERE + 'trades_TRAIL4H.csv', parse_dates=['et', 'xt'])
T = d.index; o, h, l, c = S.o, S.h, S.l, S.c
g = d.groupby(d.index.floor('4h')).agg(low=('low', 'min'))
lo = g.low.values; st = g.index
sw = []   # (known_time, swing_low, bar start)
for i in range(2, len(lo) - 2):
    if lo[i] < lo[i - 1] and lo[i] < lo[i - 2] and lo[i] <= lo[i + 1] and lo[i] <= lo[i + 2]:
        sw.append((st[i + 2] + pd.Timedelta('4h'), lo[i], st[i]))
kt = np.array([x[0] for x in sw], dtype='datetime64[ns]'); kv = np.array([x[1] for x in sw])
closeT = (T + pd.Timedelta('15min')).values
ks = np.searchsorted(kt, closeT, side='right') - 1     # last swing known at each 15m close
maxdiff = 0; nraise = 0; minlag = pd.Timedelta('999D'); gaps = 0; ex = []
for r in t.itertuples():
    j0 = r.ej; ent = r.entry; stop = r.stop; R = ent - stop; armed = False; j = j0; log = []
    while True:
        if j > j0 and not armed and h[j] >= ent + R: armed = True
        if armed and ks[j] >= 0:
            lv = kv[ks[j]] * 0.999
            if kv[ks[j]] < c[j] and lv > stop:
                lag = closeT[j] - np.datetime64(sw[ks[j]][2]); assert kt[ks[j]] <= closeT[j]
                assert lag >= np.timedelta64(12, 'h'); minlag = min(minlag, pd.Timedelta(lag)); nraise += 1
                log.append((pd.Timestamp(closeT[j]), stop, lv, sw[ks[j]][2])); assert lv > stop; stop = lv
        j += 1
        if j >= len(c): px = c[-1]; break
        if o[j] <= stop: px = o[j]; gaps += 1; break
        if l[j] <= stop: px = stop; break
        if j - j0 >= 2880: px = c[j]; break
    Rn = (px - ent - COST * px) / R
    maxdiff = max(maxdiff, abs(Rn - r.Rn)); assert j == r.xj or j >= len(c), (j, r.xj)
    if len(log) >= 3 and len(ex) < 3: ex.append((r, log, px))
print(f'independent re-sim of {len(t)} trades: max |R difference| vs C engine {maxdiff:.2e}; stop raises {nraise}; '
      f'smallest gap between swing-bar START and the 15m close that used it: {minlag} (must be >= 12h); exits filled at a gap open: {gaps}')
for r, log, px in ex:
    print(f'\nexample: filled {r.et} at {r.entry:.2f}, stop {r.stop:.2f}; exit {r.xt} at {px:.2f} R net {r.Rn:+.2f}')
    for a_ in log: print(f'   {a_[0]}  stop {a_[1]:.2f} -> {a_[2]:.2f}  (4h swing-low bar started {a_[3]})')
print('time', time.time() - t0)
