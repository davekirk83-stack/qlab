import sys, pandas as pd, time
from lib import *
t0 = time.time()
TS = ['15:00', '15:30', '15:40', '15:50', '15:55', '15:58', '16:00']
for src in ['daily', 'minute']:
  for re in [False, True]:
    print(f'\n=== ATR source: {src}; re-enter on exit day: {re} ===')
    allt = {T: [] for T in TS}
    for mk in SYMS:
        M = Mkt(mk, src)
        if src == 'daily' and not re:
            print(mk, 'full sessions', len(M.days), M.days[0].date(), M.days[-1].date())
        print(mk)
        for T in TS:
            t = run(M, T, reenter_same_day=re); t['mkt'] = mk; allt[T].append(t)
            print(f'  T {T}  {summ(t)}')
            if src == 'daily' and not re: t.to_csv(f'{HERE}/trades_{mk}_{T.replace(":","")}.csv', index=False)
    print('POOLED')
    for T in TS:
        print(f'  T {T}  {summ(pd.concat(allt[T]))}')
print('secs', time.time() - t0)
