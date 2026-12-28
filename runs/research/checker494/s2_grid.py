"""Robustness. Part A: one-at-a-time variations from the base (E1 and E2, long and mirror short).
Part B: factorial swing x entry TF x bias x target x entry x side. Usage: s2_grid.py A|B15|B60|B5"""
import sys, time
sys.path.insert(0, '/home/claude/qlab/runs/research/checker494')
from lib import *
from multiprocessing import Pool
part = sys.argv[1]
OUT = '/home/claude/qlab/runs/research/checker494/'
_d = {}


def data(tf, side):
    key = (tf, side)
    if key not in _d:
        if tf == 5: d = load5('BTCUSDT')
        elif tf == 15: d = load15()
        else: d = resample(load15(), '1h')
        _d[key] = flip(d) if side == 'short' else d
    return _d[key]


def job(a):
    name, tf, side, kw = a
    t = run(data(tf, side), tfmin=tf, **kw)
    s = summ(t)
    s.update(name=name, tf=tf, side=side, entry=kw.get('entry', 'E2'))
    return s


jobs = []
if part == 'A':
    var = [('base', 15, {}), ('swing 3', 15, dict(swing_n=3)), ('swing 9', 15, dict(swing_n=9)),
           ('entry TF 5m', 5, {}), ('entry TF 1h', 60, {}),
           ('bias daily swings', 15, dict(bias_rule='1D')), ('bias 4h close>EMA50', 15, dict(bias_mode='ema')),
           ('target 1R', 15, dict(tgtR=1.0)), ('target 3R', 15, dict(tgtR=3.0)),
           ('target = 4h swing high (>=1R)', 15, dict(tgt_mode='htf')),
           ('stop 1 ATR(14) under pb low', 15, dict(stop_mode='atr')),
           ('pullback into lower half of 4h swing', 15, dict(lower_half=True)),
           ('13:00-21:00 UTC signals only', 15, dict(session=(13, 21))),
           ('swing high must be inside pullback', 15, dict(sh_mode='inpb')),
           ('no bias filter', 15, dict(bias_all=True)),
           ('AGAINST the 4h bias', 15, dict(bias_side='bear'))]
    for nm, tf, kw in var:
        for e in ['E1', 'E2']:
            for side in ['long', 'short']:
                k = dict(kw); k['entry'] = e
                jobs.append((nm, tf, side, k))
else:
    tf = int(part[1:])
    for sw in [3, 5, 9]:
        for bn, bk in [('4h', {}), ('D', dict(bias_rule='1D')), ('EMA', dict(bias_mode='ema'))]:
            for R in [1.0, 2.0, 3.0]:
                for e in ['E1', 'E2']:
                    for side in ['long', 'short']:
                        k = dict(bk); k.update(swing_n=sw, tgtR=R, entry=e)
                        jobs.append((f'sw{sw} bias{bn} {R:.0f}R', tf, side, k))
t0 = time.time()
with Pool(2) as p:
    res = p.map(job, jobs, chunksize=1)
r = pd.DataFrame(res)
r.to_csv(OUT + f'grid_{part}.csv', index=False)
for s in res:
    print(line(f"{s['name']} | {s['entry']} {s['side']} tf{s['tf']}", s))
ok = r[r.n >= 30]
print(f"\nPART {part}: {len(r)} versions run, {len(ok)} with >=30 trades; net mean R > 0 in {(ok.Rn > 0).sum()}; "
      f"gross mean R > 0 in {(ok.Rg > 0).sum()}; positive net in BOTH halves: {((ok.h1 > 0) & (ok.h2 > 0)).sum()}; "
      f"both halves positive AND month-clustered t>2: {((ok.h1 > 0) & (ok.h2 > 0) & (ok.t > 2)).sum()}; "
      f"gross t>2: {(ok.tg > 2).sum()}; gross t<-2: {(ok.tg < -2).sum()}; median Rn {ok.Rn.median():+.3f}; median Rg {ok.Rg.median():+.3f}")
print('time', time.time() - t0)
