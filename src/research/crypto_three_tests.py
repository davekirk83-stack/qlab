"""Doc 491 - the three tests left open in doc 490 (DK 28 Dec 08:07 Barbados: "Test these please"). RULES FIXED BEFORE THE RUN. BTC 15-min with taker flow
(data_binance/BTCUSDT_15m_taker.csv.gz), 2021 - Dec 2026 for T1, 2020 - Dec 2026 for T2/T3. Revolut X costs: resting bids/targets free; market orders 0.09% + 0.05%.
T1 DK v2 (paper-book rule: flush test on the last DAILY close; weights 20/30/30/20) with an ADD ON CONFIRMATION (Trader_XO: 'start small, add once price confirms').
   base   4 resting bids 20/30/30/20, stop one step under rung 4.
   A      bids on rungs 1-3 (20/30/30); the last 20% is bought at market on the first 15-min close back above the level (rung 1) after any fill. Stop as base.
   B      one third at rung 1 only; the other two thirds at market on the first close back above the level after price has been at least half a step below it;
          stop half a step under the lowest low since the first fill (trailing down only until the add, then fixed).
   C      no bids: full size at market on the first close back above the level after price has been at least half a step below it (within 48h); stop half a step
          under the low since the ladder time.
   Exits for all: a third off at +1.5% over the average, the rest at +3%, CPI flat, 7 days.
   PASS: total and total/worst-fall above base in BOTH halves.
T2 LIQUIDATION LADDER with volatility-scaled distances (the book uses fixed -1/-2/-3% rungs, 4% stop, +3% target). Toxic-selling filter on (engine default).
   fixed  as the paper book.   V1 rungs at level x (1 - step x r), step = 0.3 x 14-day ATR% clipped 0.6%-3%, stop one step under rung 4, target +3%.
   V2 as V1 with target = 3 steps over the average.   PASS: total and total/worst-fall above 'fixed' in both halves.
T3 ABSORPTION at a cluster (XO: 'heavy one-sided aggression that can't break through'). Every first tap of a long liquidation level (bar j). Absorption = the tap
   bar's own taker flow is heavy selling (delta/volume in the lowest 20% of the previous 2880 bars) AND the bar closes at or above the level.
   Trade: buy at the close of bar j at market; target +3% (resting), stop 4% under the level, 7 days. Compared with the same trade on taps that are NOT absorption
   (close above the level without heavy selling) and on taps that close below the level. One trade per 24h.
   PASS: absorption net > 0 in both halves, month-clustered t >= 2, and better than the non-absorption taps in both halves."""
import warnings; warnings.filterwarnings("ignore")
import sys, io, contextlib; sys.path.insert(0, "src")
import numpy as np, pandas as pd
TAKER, SLIP = 0.0009, 0.0005; MK = (1 - TAKER) * (1 - SLIP)
def dd(r): cs = r.cumsum(); return (cs - cs.cummax()).min()
def line(nm, R):
    R = R.sort_index(); mid = R.index[0] + (R.index[-1] - R.index[0]) / 2; a, b = R[R.index < mid], R[R.index >= mid]; m = R.groupby(R.index.to_period("M")).sum()
    f = lambda x: (x.sum() / -dd(x)) if dd(x) < 0 else 99
    print(f" {nm:30s} n{len(R):5d} mean {R.mean():+.3f} win {(R > 0).mean():.0%} total {R.sum():+7.1f} | halves total {a.sum():+6.1f}/{b.sum():+6.1f} tot/fall {f(a):4.1f}/{f(b):4.1f} | worst fall {dd(R):+6.1f} month-t {m.mean() / m.std() * len(m) ** .5:+.1f} last24m {R[R.index >= R.index[-1] - pd.Timedelta(days=730)].sum():+.1f}", flush=True)
d = pd.read_csv("data_binance/BTCUSDT_15m_taker.csv.gz", index_col=0, parse_dates=True); d.index = d.index.tz_localize("UTC") if d.index.tz is None else d.index
# ---------------- T1
x = d.loc["2021":]; O, H, L, C = x.open.values, x.high.values, x.low.values, x.close.values; U = x.index; N = len(C)
dl = pd.DataFrame({"h": d.high.resample("1D").max(), "l": d.low.resample("1D").min(), "c": d.close.resample("1D").last()}).dropna()
tr = np.maximum(dl.h - dl.l, np.maximum((dl.h - dl.c.shift()).abs(), (dl.l - dl.c.shift()).abs())); day = U.floor("1D")
ATRP = (tr.rolling(14).mean() / dl.c).shift(1).reindex(day).values; DC = dl.c.shift(1).reindex(day).values
UPT = ((dl.c > dl.c.rolling(50).mean()) & (dl.c > dl.c.rolling(200, min_periods=120).mean())).shift(1).reindex(day).fillna(False).values; HI20 = dl.h.rolling(20).max().shift(1).reindex(day).values
CPI = pd.DatetimeIndex(sorted(pd.Timestamp(s + " 08:30", tz="America/New_York").tz_convert("UTC") for s in open("data_cpi_dates.txt").read().split())); cpi = np.searchsorted(U.values, CPI.tz_localize(None).values if U.tz is None else CPI.values)
def v2(mode):
    out = []; busy = -1
    for j in np.where(np.isin(U.hour, (7, 13)) & (U.minute == 0))[0]:
        if j < 96 * 30 or j >= N - 96 * 8 or j <= busy or not np.isfinite(ATRP[j]) or not np.isfinite(HI20[j]): continue
        lvl = L[j - 96:j].min() * 0.997
        if C[j - 1] > lvl * 1.03 or not (DC[j] <= HI20[j] * 0.85 or UPT[j]): continue
        step = float(np.clip(0.3 * ATRP[j], 0.006, 0.03)); rungs = [lvl * (1 - step * r) for r in range(4)]; stop = rungs[-1] * (1 - step)
        w = {"base": (.2, .3, .3, .2), "A": (.2, .3, .3, 0), "B": (1 / 3, 0, 0, 0), "C": (0, 0, 0, 0)}[mode]
        ii = np.searchsorted(cpi, j + 1); nc = cpi[ii] if ii < len(cpi) else 10 ** 9
        qty = cost = pnl = 0.0; part = False; done = [False] * 4; k1 = None; res = None; kend = min(N - 1, j + 96 * 7); added = False; lo = np.inf; k = j
        for k in range(j, kend + 1):
            lo = min(lo, L[k])
            for r in range(4):
                if w[r] > 0 and not done[r] and k <= j + 192 and L[k] <= rungs[r]: done[r] = True; qty += w[r]; cost += w[r] * rungs[r]; k1 = k1 if k1 is not None else k
            if mode != "base" and not added and k <= j + 192 and C[k] > lvl:
                trig = (qty > 0 and k > k1) if mode == "A" else (lo <= lvl * (1 - 0.5 * step) and (mode == "C" or (qty > 0 and k > k1)))
                if trig:
                    aw = {"A": 0.2, "B": 2 / 3, "C": 1.0}[mode]; px = C[k] / MK; qty += aw; cost += aw * px; added = True; k1 = k1 if k1 is not None else k
                    if mode in ("B", "C"): stop = lo * (1 - 0.5 * step)
                    continue
            if qty <= 0:
                if k > j + 192: break
                continue
            if mode == "B" and not added: stop = lo * (1 - 0.5 * step)
            avg = cost / qty
            if L[k] <= stop and not (mode == "B" and not added and L[k] > stop): res = pnl + qty * (min(stop, O[k]) * MK - avg); break
            if k >= nc - 1: res = pnl + qty * (C[k] * MK - avg); break
            if not part and k > k1 and H[k] >= avg * 1.015: q = qty / 3; pnl += q * avg * 0.015; qty -= q; cost = avg * qty; part = True
            if k > k1 and H[k] >= avg * 1.03: res = pnl + qty * avg * 0.03; break
        if qty <= 0 and res is None: continue
        if res is None: avg = cost / qty; res = pnl + qty * (C[kend] * MK - avg)
        out.append((U[j], res / lvl * 100)); busy = max(k, j + 96)
    return pd.Series([v for _, v in out], index=pd.DatetimeIndex([t for t, _ in out]))
print("T1 DK v2, add on confirmation (% of the ladder budget)")
for nm, m in (("base 20/30/30/20", "base"), ("A last 20% on reclaim", "A"), ("B third, then 2/3 on reclaim", "B"), ("C all on reclaim", "C")): line(nm, v2(m))
# ---------------- T2 / T3 (cluster engine)
with contextlib.redirect_stdout(io.StringIO()): import liq_book as LB; import liq_session_test as S; import toxicity_test as TX
H2, L2, C2, O2, N2 = LB.H, LB.L, LB.C, LB.O, LB.N; U2 = pd.DatetimeIndex(LB.IX); E = LB.events(cpi=True)
c2 = pd.Series(C2, index=U2); dl2 = pd.DataFrame({"h": pd.Series(H2, index=U2).resample("1D").max(), "l": pd.Series(L2, index=U2).resample("1D").min(), "c": c2.resample("1D").last()}).dropna()
tr2 = np.maximum(dl2.h - dl2.l, np.maximum((dl2.h - dl2.c.shift()).abs(), (dl2.l - dl2.c.shift()).abs())); A2 = (tr2.rolling(14).mean() / dl2.c).shift(1).reindex(U2.floor("1D")).values
def lad(j, lvl, mode):
    if mode == "fixed": rungs = [lvl, lvl * .99, lvl * .98, lvl * .97]; stop = lvl * .96; tp = 0.03
    else:
        if not np.isfinite(A2[j]): return None
        st = float(np.clip(0.3 * A2[j], 0.006, 0.03)); rungs = [lvl * (1 - st * r) for r in range(4)]; stop = rungs[-1] * (1 - st); tp = 0.03 if mode == "V1" else 3 * st
    w = (.1, .2, .3, .4); end = min(N2 - 1, j + 96 * 7); qty = cost = 0.0; f = [False] * 4
    for k in range(j, end + 1):
        for r in range(4):
            if not f[r] and L2[k] <= rungs[r] and k <= j + 192: f[r] = True; qty += w[r]; cost += w[r] * rungs[r]
        if qty == 0:
            if k > j + 192: return None
            continue
        avg = cost / qty
        if L2[k] <= stop: return qty * (stop * MK / avg - 1) * 100
        if k > j and H2[k] >= avg * (1 + tp): return qty * tp * 100
    return qty * (C2[end] * MK / (cost / qty) - 1) * 100
print("T2 liquidation ladder, volatility-scaled (toxic filter on)")
for mode in ("fixed", "V1", "V2"):
    rows = []; busy = -1
    for j, lvl, tgt, near in E.values:
        j = int(j)
        if j <= busy: continue
        r = lad(j, lvl, mode)
        if r is None: continue
        rows.append((U2[j], r)); busy = j + 96
    line({"fixed": "fixed 1% rungs, 4% stop", "V1": "V1 scaled rungs+stop, +3%", "V2": "V2 scaled, target 3 steps"}[mode], pd.Series([v for _, v in rows], index=pd.DatetimeIndex([t for t, _ in rows])))
print("T3 absorption at the cluster (buy the close of the tap bar; +3% / stop 4% under the level / 7 days; % of the trade)")
bd = (TX.q.delta / TX.q.vol.replace(0, np.nan)).values; heavy = pd.Series(bd).rolling(2880, min_periods=500).rank(pct=True).values <= 0.2
taps = sorted({int(j): float(l) for j, l in sorted(zip(S.TL, S.LL), key=lambda z: (z[0], z[1]))}.items())     # highest level per bar wins (sorted ascending, last kept)
def t3(j, lvl):
    e = C2[j] / MK; stop = lvl * 0.96; end = min(N2 - 1, j + 96 * 7)
    for k in range(j + 1, end + 1):
        if L2[k] <= stop: return (min(stop, O2[k]) * MK / e - 1) * 100
        if H2[k] >= e * 1.03: return 3.0
    return (C2[end] * MK / e - 1) * 100
G = {"absorption (heavy selling, held)": [], "held, no heavy selling": [], "closed below the level": []}; last = {k: -999 for k in G}
for j, lvl in taps:
    if j < 3000 or j >= N2 - 96 * 8: continue
    g = "closed below the level" if C2[j] < lvl else ("absorption (heavy selling, held)" if heavy[j] else "held, no heavy selling")
    if j - last[g] < 96: continue
    last[g] = j; G[g].append((U2[j], t3(j, lvl)))
for g, rows in G.items(): line(g, pd.Series([v for _, v in rows], index=pd.DatetimeIndex([t for t, _ in rows])))
