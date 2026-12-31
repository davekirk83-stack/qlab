from common import *
import warnings; warnings.filterwarnings("ignore")
out = []
def P(*a):
    s = " ".join(str(x) for x in a); print(s, flush=True); out.append(s)
q = load_alpaca("QQQ"); S = [(day, m, o, h, l, c, v) for day, m, o, h, l, c, v, ok in days_cash(q) if ok]
DEC = [29 + 30 * k for k in range(12)]   # 1-minute bars whose close is 10:00 ... 15:30
# closes at decision minutes (last bar at or before), per day
def at(m, c, mm):
    i = int(np.searchsorted(m, mm, side="right")) - 1; return c[i], i
moves = []; rows = []; prev_close = None
for day, m, o, h, l, c, v in S:
    O = o[0]; cm = np.array([at(m, c, mm)[0] for mm in DEC]); mv = np.abs(cm / O - 1)
    if len(moves) >= 14 and prev_close is not None:
        sig = np.mean(moves[-14:], axis=0); tp = (h + l + c) / 3; vv = v.astype(float); vw = np.cumsum(tp * vv) / np.maximum(np.cumsum(vv), 1)
        pos = 0; e = None; pnl = 0.0; ntr = 0; first = 0; fmin = np.nan; sides = set(); held = np.zeros(len(c), int)
        for a, mm in enumerate(DEC):
            cl, i = at(m, c, mm); ub = max(O, prev_close) * (1 + sig[a]); lb = min(O, prev_close) * (1 - sig[a]); s = 1 if cl > ub else (-1 if cl < lb else 0); stopped = 0
            fill = o[i + 1] if i + 1 < len(c) else cl
            if pos == 1 and cl < max(ub, vw[i]): pnl += fill / e - 1 - 2 * C1; stopped = 1; pos = 0
            elif pos == -1 and cl > min(lb, vw[i]): pnl += -(fill / e - 1) - 2 * C1; stopped = -1; pos = 0
            if pos == 0 and s != 0 and s != stopped:
                pos = s; e = fill; ntr += 1; sides.add(s)
                if first == 0: first = s; fmin = mm + 1
            held[i + 1:] = pos
        if pos != 0: pnl += pos * (c[-1] / e - 1) - 2 * C1
        rows.append(dict(day=day, y=day.year, nm=pnl * 1e4, nm_n=ntr, nm_first=first, nm_fmin=fmin, nm_long=1 in sides, nm_short=-1 in sides, held=held, mser=m))
    moves.append(mv); prev_close = c[-1]
N = pd.DataFrame(rows).set_index("day"); tr = N[N.nm_n > 0]
ann = N.nm.sum() / 1e4 / ((N.index[-1] - N.index[0]).days / 365.25); sh = N.nm.mean() / N.nm.std() * 252 ** .5
P(f"MY noise momentum (QQQ 1m, band + VWAP stop, 100% notional, 0.87bp a side): days {len(N)}, traded {len(tr)} ({len(tr)/len(N):.0%}), trades {int(N.nm_n.sum())}, {ann:+.1%} a year (simple), Sharpe {sh:.2f}, per traded day {tr.nm.mean():+.2f}bp t {tstat(tr.nm):+.2f}   [engine doc: ~11%/yr, Sharpe ~1.25, 2,417 trades]")
E = pd.read_csv(ROOT + "runs/research/maps/nm_by_open_days.csv", parse_dates=["ts"]).set_index("ts"); J = N.join(E[["ret", "traded", "fside"]], how="inner")
P(f"  check against the engine's own day file: common days {len(J)}, correlation of daily results {J.nm.corr(J.ret):.3f}, same traded/not flag {((J.nm_n>0)==J.traded).mean():.1%}, first side agrees on traded days {(J[J.traded & (J.nm_n>0)].nm_first==J[J.traded & (J.nm_n>0)].fside).mean():.1%}")
T = pd.read_csv(HERE + "p1_qqq_table.csv", parse_dates=["day"]).set_index("day"); B = T.dropna(subset=["bp"]); W = B[B.f15 == B.side].join(N, how="inner", rsuffix="_n")
P(f"\nP1 trades with a noise-momentum reading: {len(W)} of {(B.f15 == B.side).sum()} (the first 14 sessions have no band)")
same = W.nm_first == W.side; anysame = np.where(W.side == 1, W.nm_long, W.nm_short); anyopp = np.where(W.side == 1, W.nm_short, W.nm_long); notr = W.nm_n == 0
# time overlap: share of P1's holding minutes during which NM held the same side
ov = []; before = []
for day, r in W.iterrows():
    held = r.held; ms = r.mser; k0 = int(np.searchsorted(ms, r.k)); seg = held[k0:]; ov.append((seg == r.side).mean() if len(seg) else np.nan)
    before.append((r.nm_first == r.side) and (r.nm_fmin <= r.k))
W["ov"] = ov; W["nm_before"] = before
def ln(lab, x): P(f"  {lab:66s} n {len(x):4d} ({len(x)/len(W):4.0%}) | P1 {x.bp.mean():+6.2f}bp t {tstat(x.bp):+5.2f} | noise momentum that day {x.nm.mean():+6.2f}bp")
ln("all P1 days", W); ln("noise momentum had NO trade that day", W[notr]); ln("noise momentum traded", W[~notr])
ln("   its FIRST trade was the SAME direction as P1", W[same]); ln("   its first trade was the OPPOSITE direction", W[(~notr) & (~same)])
ln("   it held the same direction at some point", W[anysame.astype(bool)]); ln("   it only ever held the opposite direction", W[anyopp.astype(bool) & ~anysame.astype(bool)])
ln("   it was already in, same direction, BEFORE P1's break", W[W.nm_before]); ln("NOT covered: no trade or opposite-only", W[notr | (anyopp.astype(bool) & ~anysame.astype(bool))])
P(f"  share of P1's holding time during which noise momentum held the same side: mean {W.ov.mean():.0%}, median {W.ov.median():.0%}")
P(f"  correlation of the two results on P1 days: {W.bp.corr(W.nm):+.2f}; on days both traded: {W[~notr].bp.corr(W[~notr].nm):+.2f}")
# daily series, all days
D = N[["nm", "y"]].join(B[B.f15 == B.side].bp.rename("p1"), how="left").fillna({"p1": 0})
P(f"  all {len(D)} days (P1 = 0 when it has no trade): correlation {D.nm.corr(D.p1):+.2f}")
X = np.c_[np.ones(len(W)), W.nm.values]; b, res, rk, sv = np.linalg.lstsq(X, W.bp.values, rcond=None); r = W.bp.values - X @ b; se = np.sqrt(np.diag(np.linalg.inv(X.T @ X) * r.var(ddof=2)))
P(f"  regression on P1 days: P1 = {b[0]:+.2f}bp + {b[1]:.2f} x noise momentum; intercept t {b[0]/se[0]:+.2f}, slope t {b[1]/se[1]:+.1f}  (the intercept is what P1 makes that noise momentum does not explain)")
sp = lambda x: x.mean() / x.std() * 252 ** .5
P(f"  daily Sharpe: noise momentum alone {sp(D.nm):.2f}; P1 alone {sp(D.p1):.2f}; both at full size {sp(D.nm + D.p1):.2f}; noise momentum + half-size P1 {sp(D.nm + .5 * D.p1):.2f}")
for lab, m_ in (("2016-20", D.y <= 2020), ("2021-26", D.y >= 2021)): P(f"     {lab}: NM {sp(D.nm[m_]):.2f}, P1 {sp(D.p1[m_]):.2f}, both {sp((D.nm + D.p1)[m_]):.2f}")
# 'against' breaks and NM
A = B[B.f15 == -B.side].join(N, how="inner", rsuffix="_n"); P(f"  for comparison, breaks AGAINST the first 15 minutes: noise momentum traded on {(A.nm_n>0).mean():.0%}, first trade same direction as the break on {(A.nm_first==A.side).mean():.0%}; corr {A.bp.corr(A.nm):+.2f}")
# ---------- cost out of hours: the futures file's own spread column
import glob
fs = sorted(glob.glob(ROOT + "data_nq_cache/nq_5m_20*.csv.gz")) + [ROOT + "data_nq_cache/nq_5m.csv"]; n = pd.concat([pd.read_csv(x, usecols=["ts", "close", "spread"]) for x in fs]); n["ts"] = pd.to_datetime(n.ts, utc=True); n = n.drop_duplicates("ts").set_index("ts"); n.index = n.index.tz_convert(NY)
n["sbp"] = n.spread / n.close * 1e4; hh = n.index.hour; P("\nCOST CHECK - the futures/CFD file's own quoted spread (Dukascopy), FULL spread in bp of price (a side = half):")
for lab, mk in (("New York 09:30-16:00", ((hh * 60 + n.index.minute) >= 570) & (hh < 16)), ("London 03:00-09:30", (hh >= 3) & ((hh * 60 + n.index.minute) < 570)), ("Asia 19:00-03:00", (hh >= 19) | (hh < 3)), ("18:00-19:00", hh == 18)):
    x = n.sbp[mk]; P(f"  {lab:22s} median {x.median():.2f}bp, mean {x.mean():.2f}bp | by year median: " + ", ".join(f"{y} {g.median():.2f}" for y, g in x.groupby(x.index.year)))
P("  the study charges 1.74bp round trip in New York and 3.48bp outside. IG's own US Tech 100 spread is 1 point in cash hours, 2 points out of hours, more overnight: at 25,000 that is 0.4bp / 0.8bp round trip; at the 2020 level of 9,000 it was 1.1bp / 2.2bp.")
open(HERE + "out_s5.txt", "w").write("\n".join(out))
