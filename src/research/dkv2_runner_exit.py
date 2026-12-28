"""Doc 496 - DK v2 paper book: should the last part of a winning ladder be left to run? (DK 28 Dec 16:40 Barbados: "Crack on"; follows doc 495: with a fixed
target the profit is capped at +3%; the long runs are where the money was.) RULES FIXED BEFORE THE RUN.
BTC 15-min to 28 Dec 2026, from 2021. Entry exactly as the paper book (07:00 / 13:00 UTC, level = 24h low x 0.997, deep flush on the last daily close or uptrend,
four resting bids 20/30/30/20 a volatility step apart, stop one step under rung 4). Revolut X costs. % of one ladder budget.
 BASE  a third off at +1.5% over the average, the rest at +3%; flat before CPI; 7 days.
 R1    a third at +1.5%, the remaining two thirds trailed: no target; from the +1.5% partial the stop is raised under each new known 4-hour swing low
       (5-bar swings, known 2 bars later, x 0.999, never lowered); 30 days; flat before CPI as now.
 R2    a third at +1.5%, a third at +3%, the last third trailed as R1 with the stop at the average entry from +3%.
 R2x   as R2 but the trailed third is NOT closed before CPI.
 R2d   as R2 with the trail under DAILY swing lows (5 daily bars).
 R3    a third at +1.5%, a third at +3%, a third at +6% (no trail).
 FREE  variants marked 'f': a new ladder may be set once only the trailed third is left (the runner does not block new campaigns).
PASS: total and total/worst-fall above BASE in both halves (to 2023 / 2024-26) and the last 24 months not worse than BASE. Independent check before any paper change.
The checker is to say how much of any gain is BTC's own rise (random long entries with the same runner exit; the years BTC fell)."""
import warnings; warnings.filterwarnings("ignore")
import numpy as np, pandas as pd
TAKER, SLIP = 0.0009, 0.0005; MK = (1 - TAKER) * (1 - SLIP)
d = pd.read_csv("data_binance/BTCUSDT_15m_taker.csv.gz", index_col=0, parse_dates=True); d.index = d.index.tz_localize("UTC") if d.index.tz is None else d.index
x = d.loc["2021":]; O, H, L, C = x.open.values, x.high.values, x.low.values, x.close.values; U = x.index; N = len(C)
dl = pd.DataFrame({"h": d.high.resample("1D").max(), "l": d.low.resample("1D").min(), "c": d.close.resample("1D").last()}).dropna()
tr = np.maximum(dl.h - dl.l, np.maximum((dl.h - dl.c.shift()).abs(), (dl.l - dl.c.shift()).abs())); day = U.floor("1D")
ATRP = (tr.rolling(14).mean() / dl.c).shift(1).reindex(day).values; DC = dl.c.shift(1).reindex(day).values
UPT = ((dl.c > dl.c.rolling(50).mean()) & (dl.c > dl.c.rolling(200, min_periods=120).mean())).shift(1).reindex(day).fillna(False).values; HI20 = dl.h.rolling(20).max().shift(1).reindex(day).values
CPI = pd.DatetimeIndex(sorted(pd.Timestamp(s + " 08:30", tz="America/New_York").tz_convert("UTC") for s in open("data_cpi_dates.txt").read().split())); cpi = np.searchsorted(U.values, CPI.values)
g4 = d.low.resample("4h").min().dropna(); SL4 = g4.where(g4 == g4.rolling(5, center=True).min()).shift(3).ffill().reindex(U, method="ffill").values
gd = dl.l; SLD = gd.where(gd == gd.rolling(5, center=True).min()).shift(3).ffill().reindex(day).values
def dd(r): cs = r.cumsum(); return (cs - cs.cummax()).min()
def line(nm, rows):
    R = pd.Series([v for _, v in rows], index=pd.DatetimeIndex([t for t, _ in rows])).sort_index(); mid = pd.Timestamp("2024-01-01", tz="UTC"); a, b = R[R.index < mid], R[R.index >= mid]
    f = lambda z: (z.sum() / -dd(z)) if len(z) and dd(z) < 0 else 99; m = R.groupby(R.index.to_period("M")).sum(); y = R.groupby(R.index.year).sum()
    print(f" {nm:44s} n{len(R):4d} win {(R > 0).mean():.0%} total {R.sum():+7.1f} | to 2023 {a.sum():+6.1f} ({f(a):4.1f}) 2024-26 {b.sum():+6.1f} ({f(b):4.1f}) | worst fall {dd(R):+6.1f} last24m {R[R.index >= R.index[-1] - pd.Timedelta(days=730)].sum():+5.1f} month-t {m.mean() / m.std() * len(m) ** .5:+.1f} best {R.max():+.1f} | " + " ".join(f"{k % 100}:{v:+.0f}" for k, v in y.items()), flush=True)
def run(mode, free=False):
    out = []; busy = -1; w = (.2, .3, .3, .2); trail = SLD if mode == "R2d" else SL4
    for j in np.where(np.isin(U.hour, (7, 13)) & (U.minute == 0))[0]:
        if j < 96 * 30 or j >= N - 96 * 31 or j <= busy or not np.isfinite(ATRP[j]) or not np.isfinite(HI20[j]): continue
        lvl = L[j - 96:j].min() * 0.997
        if C[j - 1] > lvl * 1.03 or not (DC[j] <= HI20[j] * 0.85 or UPT[j]): continue
        step = float(np.clip(0.3 * ATRP[j], 0.006, 0.03)); rungs = [lvl * (1 - step * r) for r in range(4)]; stop = rungs[-1] * (1 - step)
        ii = np.searchsorted(cpi, j + 1); nc = cpi[ii] if ii < len(cpi) else 10 ** 9
        qty = cost = pnl = 0.0; done = [False] * 4; k1 = None; res = None; p1 = p2 = False; q0 = None; avg0 = None; kfree = None
        kend = min(N - 1, j + 96 * (7 if mode in ("BASE", "R3") else 30)); k = j
        for k in range(j, kend + 1):
            if not p1:
                for r in range(4):
                    if not done[r] and k <= j + 192 and L[k] <= rungs[r]: done[r] = True; qty += w[r]; cost += w[r] * rungs[r]; k1 = k1 if k1 is not None else k
            if qty <= 0:
                if k > j + 192: break
                continue
            avg = cost / qty if not p1 else avg0
            if L[k] <= stop: res = pnl + qty * (min(stop, O[k]) * MK - avg); break
            runner_only = p2 and mode in ("R2", "R2x", "R2d")
            if k >= nc - 1 and not (mode == "R2x" and runner_only):
                if mode == "R2x" and not runner_only: res = pnl + qty * (C[k] * MK - avg); break
                if mode != "R2x": res = pnl + qty * (C[k] * MK - avg); break
            if mode == "R2x" and runner_only and k >= nc - 1: ii2 = np.searchsorted(cpi, k + 2); nc = cpi[ii2] if ii2 < len(cpi) else 10 ** 9
            if k > k1 and not p1 and H[k] >= avg * 1.015:
                avg0 = avg; q0 = qty; q = q0 / 3; pnl += q * avg0 * 0.015; qty -= q; p1 = True
            if p1:
                if mode == "BASE":
                    if H[k] >= avg0 * 1.03: res = pnl + qty * avg0 * 0.03; break
                elif mode == "R1":
                    if np.isfinite(trail[k]) and trail[k] * 0.999 < C[k]: stop = max(stop, trail[k] * 0.999)
                elif mode in ("R2", "R2x", "R2d", "R3"):
                    if not p2 and H[k] >= avg0 * 1.03: q = q0 / 3; pnl += q * avg0 * 0.03; qty -= q; p2 = True; stop = max(stop, avg0); kfree = k
                    if p2 and mode == "R3" and H[k] >= avg0 * 1.06: res = pnl + qty * avg0 * 0.06; break
                    if p2 and mode != "R3" and np.isfinite(trail[k]) and trail[k] * 0.999 < C[k]: stop = max(stop, trail[k] * 0.999)
        if qty <= 0 and res is None: continue
        if res is None: res = pnl + qty * (C[kend] * MK - (avg0 if p1 else cost / qty))
        out.append((U[j], res / lvl * 100)); busy = max((kfree if (free and kfree is not None) else k), j + 96)
    return out
for nm, m, fr in (("BASE third +1.5%, rest +3%", "BASE", False), ("R1 third +1.5%, two thirds on the 4h trail", "R1", False), ("R2 thirds: +1.5%, +3%, 4h trail", "R2", False), ("R2f same, runner does not block", "R2", True),
                  ("R2x runner held through CPI", "R2x", False), ("R2xf held through CPI, does not block", "R2x", True), ("R2d thirds, DAILY trail", "R2d", False), ("R2df daily trail, does not block", "R2d", True), ("R3 thirds: +1.5%, +3%, +6%", "R3", False)):
    line(nm, run(m, fr))
