import numpy as np, pandas as pd, pickle, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from core import load, tox

HERE = os.path.dirname(os.path.abspath(__file__))
d = load()
ev = pickle.load(open(os.path.join(HERE, 'taps.pkl'), 'rb'))['ev']
J = ev.j.values
rng = np.random.default_rng(490)
out = []


def P(*a):
    s = ' '.join(str(x) for x in a)
    print(s); out.append(s)


def flag(W=12, thr=0.8, lag=1, cool=True, mirror=False):
    T, sign, rank, cl = tox(d, W)
    t = J - lag
    f = (rank[t] >= thr) & ((sign[t] > 0) if mirror else (sign[t] < 0))
    if cool:
        f &= ~cl[t]
    return f


def lad_sel(keep):
    """one ladder started per 24h among kept taps -> boolean mask"""
    sel = np.zeros(len(J), bool); last = -10**9
    for k in np.where(keep)[0]:
        if J[k] - last >= 96:
            sel[k] = True; last = J[k]
    return sel


def stats(x, t):
    x = np.asarray(x); n = len(x)
    if n == 0:
        return dict(n=0)
    cs = np.cumsum(x); dd = (cs - np.maximum.accumulate(np.maximum(cs, 0))).min()
    h = n // 2
    return dict(n=n, mean=x.mean(), tot=x.sum(), h1=x[:h].mean(), h2=x[h:].mean(), dd=dd)


def line(nm, x, t, years=True):
    s = stats(x, t)
    if s['n'] == 0:
        P(f'{nm:34s} n 0'); return s
    yr = pd.Series(np.asarray(x), index=pd.DatetimeIndex(t).year).groupby(level=0).sum()
    ys = ' '.join(f'{y % 100}:{v:+.0f}' for y, v in yr.items()) if years else ''
    P(f"{nm:34s} n {s['n']:5d} mean {s['mean']:+.3f} tot {s['tot']:+7.1f} halves {s['h1']:+.2f}/{s['h2']:+.2f} fall {s['dd']:+7.1f} | {ys}")
    return s


def run_lad(keep, col='lad'):
    sel = lad_sel(keep)
    return ev[col].values[sel], ev.time.values[sel], sel


def run_sgl(keep, col='sgl'):
    sel = keep & ev.gate.values
    return ev[col].values[sel], ev.time.values[sel], sel


ALL = np.ones(len(J), bool)
F = flag()
P(f'taps {len(J)}; flagged by filter (j-1) {F.sum()} = {F.mean():.1%}; gated taps {ev.gate.sum()}, flagged among gated {(F & ev.gate.values).sum()}')

P('\n== 1. REPRODUCTION ==')
for col in ('lad', 'lad_strict'):
    line(f'LADDER {col} no filter', *run_lad(ALL, col)[:2])
    line(f'LADDER {col} filter', *run_lad(~F, col)[:2])
for col in ('sgl', 'sgl_held', 'sgl_fb', 'sgl_b48'):
    line(f'SINGLE {col} no filter', *run_sgl(ALL, col)[:2])
    line(f'SINGLE {col} filter', *run_sgl(~F, col)[:2])
P('exit reasons ladder (filtered):', dict(ev.lad_why[lad_sel(~F)].value_counts()))
P('exit reasons single (filtered):', dict(ev.sgl_why[(~F) & ev.gate.values].value_counts()))

P('\n== 2. LOOK-AHEAD: filter state taken later-runner style ==')
for lag in (1, 2, 4):
    f = flag(lag=lag)
    line(f'LADDER filter at j-{lag} (rm {f.sum()})', *run_lad(~f)[:2])
    line(f'SINGLE filter at j-{lag} (rm {(f & ev.gate.values).sum()})', *run_sgl(~f)[:2])
f0 = flag(lag=0)
line('LADDER filter at j (CHEAT, for scale)', *run_lad(~f0)[:2])
line('SINGLE filter at j (CHEAT, for scale)', *run_sgl(~f0)[:2])

P('\n== 3. THE FILTERED-OUT TAPS ON THEIR OWN ==')
line('LADDER flagged taps, own 24h rule', *run_lad(F)[:2])
selU = lad_sel(ALL)
line('LADDER unfiltered campaigns flagged', ev.lad.values[selU & F], ev.time.values[selU & F])
line('LADDER all flagged taps (no 24h)', ev.lad.values[F], ev.time.values[F])
line('LADDER all unflagged taps (no 24h)', ev.lad.values[~F], ev.time.values[~F])
g = ev.gate.values
line('SINGLE flagged gated taps', ev.sgl.values[F & g], ev.time.values[F & g])
line('SINGLE flagged UNgated taps', ev.sgl.values[F & ~g], ev.time.values[F & ~g])
line('SINGLE unflagged UNgated taps', ev.sgl.values[~F & ~g], ev.time.values[~F & ~g])
for nm, m, col in (('SINGLE gated flagged', F & g, 'sgl'), ('LADDER flagged (no 24h)', F, 'lad')):
    s = pd.Series(ev[col].values[m], index=pd.DatetimeIndex(ev.time.values[m]))
    day = s.groupby(s.index.normalize()).sum().sort_values()
    mon = s.groupby(s.index.to_period('M')).sum()
    P(f'{nm}: total {s.sum():+.1f} over {len(day)} days / {len(mon)} months; worst 5 days: ' +
      ', '.join(f'{k.date()} {v:+.1f}' for k, v in day.head(5).items()))
    P(f'   worst 5 days = {day.head(5).sum():+.1f}; worst 10 = {day.head(10).sum():+.1f}; total without worst 10 days {s.sum() - day.head(10).sum():+.1f}; '
      f'losing months {int((mon < 0).sum())}/{len(mon)}; share of flagged trades that lose {float((s < 0).mean()):.0%} vs unflagged {(ev[col].values[(~F) & (g if col == "sgl" else ALL)] < 0).mean():.0%}')
    crash = s[(s.index.strftime('%Y-%m').isin(['2020-03', '2021-05'])) | (s.index.year == 2022)]
    P(f'   from Mar-2020 + May-2021 + all 2022: {crash.sum():+.1f} of {s.sum():+.1f}')


def boot(xa, ta, xb, tb, lo=None, nb=10000):
    """month-block bootstrap of total(b) - total(a)"""
    a = pd.Series(xa, index=pd.DatetimeIndex(ta).to_period('M')).groupby(level=0).sum()
    b = pd.Series(xb, index=pd.DatetimeIndex(tb).to_period('M')).groupby(level=0).sum()
    months = pd.period_range('2020-01', '2026-12', freq='M')
    if lo:
        months = months[months >= pd.Period(lo)]
    dm = (b.reindex(months).fillna(0) - a.reindex(months).fillna(0)).values
    bm = b.reindex(months).fillna(0).values
    idx = rng.integers(0, len(dm), (nb, len(dm)))
    s = dm[idx].sum(1); sb = bm[idx].sum(1)
    return dm.sum(), np.percentile(s, [5, 50, 95]), (s <= 0).mean(), bm.sum(), np.percentile(sb, [5, 95]), (sb <= 0).mean()


P('\nMonth-block bootstrap, filtered minus unfiltered total (10,000 draws):')
for nm, fn in (('LADDER', run_lad), ('SINGLE', run_sgl)):
    xa, ta, _ = fn(ALL); xb, tb, _ = fn(~F)
    for lab, lo in (('all years', None), ('2024-26', '2024-01')):
        dsum, q, p0, bs, qb, pb = boot(xa, ta, xb, tb, lo)
        P(f'  {nm} {lab}: diff {dsum:+.1f}, 5/50/95% {q[0]:+.1f}/{q[1]:+.1f}/{q[2]:+.1f}, P(diff<=0) {p0:.3f} || filtered book itself {bs:+.1f}, 90% range {qb[0]:+.1f}..{qb[1]:+.1f}, P(total<=0) {pb:.3f}')

P('\n== 4. ROBUSTNESS ==')
for thr in (0.7, 0.8, 0.9):
    for W in (8, 12, 16):
        f = flag(W=W, thr=thr)
        a = stats(*run_lad(~f)[:2]); b = stats(*run_sgl(~f)[:2])
        P(f'rank>={thr} window {W:2d}: removed {f.mean():.1%} | LADDER n {a["n"]} mean {a["mean"]:+.3f} tot {a["tot"]:+.1f} fall {a["dd"]:+.1f} | SINGLE n {b["n"]} mean {b["mean"]:+.3f} tot {b["tot"]:+.1f} fall {b["dd"]:+.1f}')
for nm, f in (('no not-cooling condition', flag(cool=False)), ('MIRROR toxic buying (placebo)', flag(mirror=True)),
              ('mirror, no cooling cond', flag(mirror=True, cool=False))):
    a = stats(*run_lad(~f)[:2]); b = stats(*run_sgl(~f)[:2])
    P(f'{nm}: removed {f.mean():.1%} | LADDER n {a["n"]} mean {a["mean"]:+.3f} tot {a["tot"]:+.1f} fall {a["dd"]:+.1f} | SINGLE n {b["n"]} mean {b["mean"]:+.3f} tot {b["tot"]:+.1f} fall {b["dd"]:+.1f}')
    P(f'    the removed taps themselves: ladder mean {ev.lad.values[f].mean():+.3f} (n {f.sum()}), single gated mean {ev.sgl.values[f & g].mean():+.3f} (n {(f & g).sum()})')

# random filter, same number removed
nF = int(F.sum()); nFg = int((F & g).sum())
la = stats(*run_lad(~F)[:2]); sa = stats(*run_sgl(~F)[:2])
RL = []; RS = []
gi = np.where(g)[0]
for _ in range(1000):
    k = np.ones(len(J), bool); k[rng.choice(len(J), nF, replace=False)] = False
    s = stats(*run_lad(k)[:2]); RL.append((s['tot'], s['dd'], s['mean']))
    k = np.ones(len(J), bool); k[rng.choice(gi, nFg, replace=False)] = False
    s = stats(*run_sgl(k)[:2]); RS.append((s['tot'], s['dd'], s['mean']))
RL = np.array(RL); RS = np.array(RS)
P(f'RANDOM filter 1000 draws, LADDER (remove {nF} taps): total mean {RL[:,0].mean():+.1f}, 5..95% {np.percentile(RL[:,0],5):+.1f}..{np.percentile(RL[:,0],95):+.1f}, max {RL[:,0].max():+.1f}; real filter {la["tot"]:+.1f} -> beaten by {(RL[:,0] >= la["tot"]).mean():.3f} of draws; fall: random median {np.median(RL[:,1]):+.1f}, real {la["dd"]:+.1f}, beaten by {(RL[:,1] >= la["dd"]).mean():.3f}')
P(f'RANDOM filter 1000 draws, SINGLE (remove {nFg} gated taps): total mean {RS[:,0].mean():+.1f}, 5..95% {np.percentile(RS[:,0],5):+.1f}..{np.percentile(RS[:,0],95):+.1f}, max {RS[:,0].max():+.1f}; real filter {sa["tot"]:+.1f} -> beaten by {(RS[:,0] >= sa["tot"]).mean():.3f}; fall: random median {np.median(RS[:,1]):+.1f}, real {sa["dd"]:+.1f}, beaten by {(RS[:,1] >= sa["dd"]).mean():.3f}')

P('\n== 5. SIZE ==')
yrs = (d.index[-1] - d.index[2000]).days / 365.25
x, t, sel = run_lad(~F)
yr = pd.Series(x, index=pd.DatetimeIndex(t).year).groupby(level=0).agg(['sum', 'size'])
hold = (ev.lad_x.values[sel] - J[sel]) / 96
P(f'LADDER filtered: mean {x.mean():+.3f}%/campaign, {len(x)/yrs:.0f} campaigns/yr, {x.sum()/yrs:+.1f}%/yr of ONE ladder budget (sum of campaign results), worst year {yr["sum"].idxmin()} {yr["sum"].min():+.1f}, avg hold {hold.mean():.2f}d')
# overlapping ladders: max concurrently open
def conc(sel, xcol):
    a = J[sel]; b = ev[xcol].values[sel]
    e = np.concatenate([np.c_[a, np.ones(len(a))], np.c_[b + 1, -np.ones(len(b))]])
    e = e[np.lexsort((e[:, 1], e[:, 0]))]
    c = np.cumsum(e[:, 1]); return int(c.max()), e, c
mx, e, c = conc(sel, 'lad_x')
P(f'   max ladders open at once {mx}; so with capital for {mx} budgets the yearly return on committed capital is {x.sum()/yrs/mx:+.2f}%/yr')
se = x.std() / np.sqrt(len(x)); P(f'   t-stat of mean (naive) {x.mean()/se:.2f}; win rate {(x>0).mean():.0%}; avg win {x[x>0].mean():+.2f} avg loss {x[x<=0].mean():+.2f}')
x, t, sel = run_sgl(~F)
yr = pd.Series(x, index=pd.DatetimeIndex(t).year).groupby(level=0).agg(['sum', 'size'])
mx, e, c = conc(sel, 'sgl_x')
dur = np.diff(e[:, 0]); avgopen = (c[:-1] * dur).sum() / (d.shape[0] - 2000)
P(f'SINGLE filtered: mean {x.mean():+.3f}%/trade, {len(x)/yrs:.0f} trades/yr, sum {x.sum()/yrs:+.1f}%/yr in units of ONE trade budget, worst year {yr["sum"].idxmin()} {yr["sum"].min():+.1f}')
P(f'   max trades open at once {mx}, average open {avgopen:.2f}; p95/p99 of concurrent count at entry: {np.percentile(c[e[:,1]>0],95):.0f}/{np.percentile(c[e[:,1]>0],99):.0f}')
for cap in (3, 5, 10, mx):
    P(f'   if the pot is split into {cap} trade budgets (ignoring trades beyond the cap is NOT modelled): about {x.sum()/yrs/cap:+.1f}%/yr on the pot')
se = x.std() / np.sqrt(len(x)); P(f'   naive t {x.mean()/se:.2f}; win rate {(x>0).mean():.0%}')
s = pd.Series(x, index=pd.DatetimeIndex(t)); day = s.groupby(s.index.normalize()).sum()
P(f'   worst day {day.idxmin().date()} {day.min():+.1f}; day-clustered t-stat {day.mean()/(day.std()/np.sqrt(len(day))):.2f} over {len(day)} days')

P('\n== EXTRA: claims on reweighting and cluster merge ==')
line('LADDER 20/30/30/20 filter', *run_lad(~F, 'lad_2332')[:2])
line('LADDER 20/30/30/20 no filter', *run_lad(ALL, 'lad_2332')[:2])
# merge clusters within 1.5%: skip a tap if a kept tap within the previous 24h had a level within 1.5%
def merge(keep):
    sel = np.zeros(len(J), bool); lv = ev.lv.values
    kept = []
    for k in np.where(keep & g)[0]:
        kept = [(jj, l) for jj, l in kept if J[k] - jj < 96]
        if any(abs(lv[k] / l - 1) <= 0.015 for jj, l in kept):
            continue
        sel[k] = True; kept.append((J[k], lv[k]))
    return sel
for nm, k in (('no filter', ALL), ('filter', ~F)):
    m = merge(k)
    s = line(f'SINGLE merged 1.5% {nm}', ev.sgl.values[m], ev.time.values[m])
    ss = pd.Series(ev.sgl.values[m], index=pd.DatetimeIndex(ev.time.values[m])); dd_ = ss.groupby(ss.index.normalize()).sum()
    P(f'    worst day {dd_.idxmin().date()} {dd_.min():+.1f}; total/|fall| {s["tot"]/abs(s["dd"]):.2f}')
x, t, _ = run_sgl(~F); s0 = stats(x, t); P(f'    (unmerged filtered total/|fall| {s0["tot"]/abs(s0["dd"]):.2f})')
open(os.path.join(HERE, 'numbers.txt'), 'w').write('\n'.join(out))
