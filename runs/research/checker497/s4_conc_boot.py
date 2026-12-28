import numpy as np, pandas as pd
rng = np.random.default_rng(11); NM = 83  # Jan 2020 .. Nov 2026
def losing_run(x):
    best = cur = 0
    for v in x:
        cur = cur + 1 if v <= 0 else 0; best = max(best, cur)
    return best
def block(name, sets):
    T = pd.concat([pd.read_csv(f'trades_{s}.csv', parse_dates=['et']) for s in sets]).sort_values('et')
    Z = [np.load(f'ctl_{s}.npz') for s in sets]
    mr = sum(z['monreal'] for z in Z)[:NM]
    print(f'\n===== {name} =====  n={len(T)} total net {T.Rn.sum():+.1f}R mean {T.Rn.mean():+.3f}R')
    s = T.Rn.sort_values(ascending=False).values
    for k in [5, 10, 20, 50]: print(f'  without best {k:2d} trades: total {s[k:].sum():+7.1f}R mean {s[k:].mean():+.3f}R   (best {k} = {s[:k].sum():+.1f}R)')
    print(f'  best trade {s[0]:+.1f}R; top 1% of trades ({len(s)//100}) = {s[:len(s)//100].sum():+.1f}R; median trade {np.median(s):+.2f}R')
    print(f'  months: {NM}, positive {(mr>0).mean()*100:.0f}%, median month {np.median(mr):+.1f}R, best {mr.max():+.1f}R, worst {mr.min():+.1f}R; without best 3 months total {np.sort(mr)[:-3].sum():+.1f}R')
    print(f'  longest losing run: {losing_run(T.Rn.values)} trades (by entry time, pooled); longest run of losing months {losing_run(mr)}; max drawdown {(np.cumsum(mr)-np.maximum.accumulate(np.cumsum(mr))).min():+.1f}R (monthly)')
    yr = np.arange(NM) // 12 + 2020
    B = 20000; idx = rng.integers(0, NM, (B, NM))
    tot = mr[idx].sum(1)
    print(f'  bootstrap by month, TOTAL: median {np.median(tot):+.0f}R, 5-95% {np.percentile(tot,5):+.0f}..{np.percentile(tot,95):+.0f}R, chance <=0: {np.mean(tot<=0)*100:.1f}%')
    m2 = mr[48:]; t2 = m2[rng.integers(0, len(m2), (B, len(m2)))].sum(1)
    print(f'  bootstrap by month, 2024-26 TOTAL ({m2.sum():+.1f}R): 5-95% {np.percentile(t2,5):+.0f}..{np.percentile(t2,95):+.0f}R, chance <=0: {np.mean(t2<=0)*100:.1f}%')
    for k in ['b_anyday', 'bm_samemonth']:
        mc = sum(z['mon_' + k] for z in Z)[:, :NM]              # portfolios x months
        ex = mr[None, :] - mc
        pi = rng.integers(0, mc.shape[0], B)
        e = ex[pi[:, None], idx].sum(1)
        e2i = rng.integers(48, NM, (B, NM - 48)); e2 = ex[pi[:, None], e2i].sum(1)
        print(f'  EXCESS over random-long {k:<13}: actual {mr.sum()-mc.sum(1).mean():+.0f}R (control avg {mc.sum(1).mean():+.0f}R); bootstrap 5-95% {np.percentile(e,5):+.0f}..{np.percentile(e,95):+.0f}R, chance <=0: {np.mean(e<=0)*100:.1f}% | 2024-26 excess {mr[48:].sum()-mc[:,48:].sum(1).mean():+.0f}R, chance <=0: {np.mean(e2<=0)*100:.1f}%')
        print('     by year  real / control avg / excess: ' + '  '.join(f'{y}: {mr[yr==y].sum():+.0f}/{mc[:,yr==y].sum(1).mean():+.0f}/{mr[yr==y].sum()-mc[:,yr==y].sum(1).mean():+.0f}' for y in range(2020, 2027)))
block('MAIN 4 coins LONG (the owner result)', ['main_long'])
block('UNSEEN 6 coins LONG', ['unseen_long'])
block('ALL 10 coins LONG', ['main_long', 'unseen_long'])
block('MAIN 4 coins SHORT (mirror)', ['main_short'])
block('UNSEEN 6 coins SHORT (mirror)', ['unseen_short'])
