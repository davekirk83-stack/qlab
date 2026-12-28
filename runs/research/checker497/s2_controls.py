"""Controls. usage: s2_controls.py SET NPORT   SET in main_long, main_short, unseen_long, unseen_short"""
import sys, time, numpy as np, pandas as pd
from lib497 import *
SET = sys.argv[1]; NP = int(sys.argv[2]) if len(sys.argv) > 2 else 600
syms = MAIN if SET.startswith('main') else UNSEEN; short = SET.endswith('short')
rng = np.random.default_rng(497 + hash(SET) % 1000 if False else {'main_long': 1, 'main_short': 2, 'unseen_long': 3, 'unseen_short': 4}[SET])
M0 = pd.Period('2020-01', 'M'); NM = 84
CT = ['a_sameday', 'b_anyday', 'bm_samemonth', 'd_randlevel', 'd2_randlevel_Pstop']

def st4(C, r, sb):
    risk = r[:, 2] - r[:, 3]; Rn = (r[:, 4] - r[:, 2] - r[:, 6]) / risk; m = r[:, 0] >= sb
    return np.array([len(Rn), Rn.sum(), m.sum(), Rn[m].sum()]), Rn

t0 = time.time(); res = {}; real = {}; cdet = {}; mon = {k: np.zeros((NP, NM)) for k in CT}; monreal = np.zeros(NM); trs = []
for s in syms:
    C = Coin(s, short=short)
    mid = ((C.T.year - 2020) * 12 + C.T.month - 1).values
    sb = int(np.searchsorted(C.T.values, np.datetime64('2024-01-01')))
    b, st, rp, _ = C.pivot_stops(C.first_close_above(C.R1))
    r = C.sim(b, st, raw=True); real[s], Rn = st4(C, r, sb); np.add.at(monreal, mid[r[:, 0].astype(int)], Rn); trs.append(C.frame(r))
    # (c) plain breakout of yesterday's high, stop at P
    bc, stc, rpc, _ = C.pivot_stops(C.first_close_above(C.pH)); rc = C.sim(bc, stc, raw=True); cdet[s] = st4(C, rc, sb)[0]
    cdet[s] = np.r_[cdet[s], rpc.mean() * 100]
    days = C.dayid[b]; dlen = C.de[days] - C.ds[days]
    mstart = np.searchsorted(mid, np.arange(NM)); mend = np.searchsorted(mid, np.arange(NM), side='right')
    cm = mid[b]; lo = np.maximum(mstart[cm], C.first_ok); hi = np.minimum(mend[cm], C.N - 1)
    okd = np.flatnonzero(C.ok & ~np.isnan(C.R1)); dist = (C.R1[okd] - C.dO[okd]) / np.abs(C.dO[okd])
    out = {k: np.zeros((NP, 4)) for k in CT}
    absc = np.abs(C.c)
    for i in range(NP):
        # (a) random bar (not bar 0) on the same days, same stop distance as that day's real signal
        ba = (C.ds[days] + 1 + (rng.random(len(days)) * (dlen - 1)).astype(int)).astype(np.int32)
        ra = C.sim(ba, C.c[ba] - rp * absc[ba], raw=True); out['a_sameday'][i], Rn = st4(C, ra, sb); np.add.at(mon['a_sameday'][i], mid[ra[:, 0].astype(int)], Rn)
        # (b) random bars on any day, stop distances = the real ones shuffled
        bb = np.sort(rng.choice(np.arange(C.first_ok, C.N - 1), len(b), replace=False)).astype(np.int32); rpb = rng.permutation(rp)
        rb = C.sim(bb, C.c[bb] - rpb * absc[bb], raw=True); out['b_anyday'][i], Rn = st4(C, rb, sb); np.add.at(mon['b_anyday'][i], mid[rb[:, 0].astype(int)], Rn)
        # (bm) random bar in the same calendar month as each real signal, that signal's stop distance
        bm = (lo + (rng.random(len(b)) * (hi - lo)).astype(int)); o_ = np.argsort(bm, kind='stable'); bm = bm[o_].astype(np.int32); rpm = rp[o_]
        rm = C.sim(bm, C.c[bm] - rpm * absc[bm], raw=True); out['bm_samemonth'][i], Rn = st4(C, rm, sb); np.add.at(mon['bm_samemonth'][i], mid[rm[:, 0].astype(int)], Rn)
        # (d) random level: R1's distance from the open, shuffled among days within 30-day blocks
        dperm = dist.copy()
        for k in range(0, len(dperm), 30): dperm[k:k + 30] = rng.permutation(dperm[k:k + 30])
        lvl = np.full(C.nd, np.nan); lvl[okd] = C.dO[okd] + dperm * np.abs(C.dO[okd])
        fb = C.first_close_above(lvl); bd = fb[fb >= C.first_ok].astype(np.int32)
        rpd = rng.choice(rp, len(bd))
        rd = C.sim(bd, C.c[bd] - rpd * absc[bd], raw=True); out['d_randlevel'][i], Rn = st4(C, rd, sb); np.add.at(mon['d_randlevel'][i], mid[rd[:, 0].astype(int)], Rn)
        b2, s2, _, _ = C.pivot_stops(fb); r2 = C.sim(b2, s2, raw=True); out['d2_randlevel_Pstop'][i], Rn = st4(C, r2, sb); np.add.at(mon['d2_randlevel_Pstop'][i], mid[r2[:, 0].astype(int)], Rn)
    res[s] = out
    print(f'# {s} done {time.time()-t0:.0f}s', file=sys.stderr)

def pct(x, dist): return (dist < x).mean() * 100
def show(name, rl, ctl, cd):
    print(f'\n== {name} ==   REAL: n={int(rl[0])} mean net {rl[1]/rl[0]:+.3f}R total {rl[1]:+.1f}R | 2024-26: n={int(rl[2])} mean {rl[3]/max(rl[2],1):+.3f}R total {rl[3]:+.1f}R')
    for k in CT:
        o = ctl[k]; m = o[:, 1] / o[:, 0]; m2 = o[:, 3] / np.maximum(o[:, 2], 1)
        print(f'  {k:<20} n~{o[:,0].mean():5.0f} mean R: avg {m.mean():+.3f} (5-95%: {np.percentile(m,5):+.3f}..{np.percentile(m,95):+.3f}) real pctile {pct(rl[1]/rl[0], m):5.1f} | '
              f'total: avg {o[:,1].mean():+7.1f} real pctile {pct(rl[1], o[:,1]):5.1f} || 2024-26 mean avg {m2.mean():+.3f} pctile {pct(rl[3]/max(rl[2],1), m2):5.1f}; total avg {o[:,3].mean():+7.1f} pctile {pct(rl[3], o[:,3]):5.1f}')
    print(f'  c_break_yday_high    n={int(cd[0]):5d} mean R {cd[1]/cd[0]:+.3f} total {cd[1]:+7.1f} | 2024-26 n={int(cd[2])} mean {cd[3]/max(cd[2],1):+.3f} total {cd[3]:+7.1f}')

print(f'SET {SET}  portfolios={NP}  (percentile = share of random portfolios the real result beats; mean net R per trade and total net R)')
pr = sum(real[s] for s in syms); pc_ = {k: sum(res[s][k] for s in syms) for k in CT}; pcd = sum(cdet[s][:4] for s in syms)
show('POOLED', pr, pc_, pcd)
for s in syms: show(s, real[s], res[s], cdet[s])
np.savez(f'ctl_{SET}.npz', monreal=monreal, **{'mon_' + k: v for k, v in mon.items()}, **{'tot_' + k: pc_[k] for k in CT}, real=pr)
pd.concat(trs).to_csv(f'trades_{SET}.csv', index=False)
