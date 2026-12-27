"""Doc 485 - IBS dealing time. Checker 484's side finding: on IBS signal days the market falls from 15:40 New York to the close, so the job gives up 0.1-0.25%
a trade against the close the rule was built on. CAUTION fixed before the run: a day only counts as a signal on the daily rule BECAUSE it closed low, so that
fall is partly selection. The fair test decides AND deals at the same time T with only what is known at T.
RULES FIXED BEFORE THE RUN. Dukascopy 1-min US 500, US Tech 100, Russell 2000 CFDs, 2020 - Nov 2026. For T in 15:00, 15:30, 15:40 (today), 15:50, 15:55, 15:58, 16:00:
 signal = (price at T - session low) / (session high - low) < 0.20, range 09:30 to T; buy at T; exit at T on the first day the price at T is above the previous
 day's full cash-session high, or after 5 trading days; stop 5 x ATR(20, previous close, from the daily file) watched on every minute; cost 0.04% + 0.025% a night
 (checker 484's costs). Same code for every T. Also shown: Russell at 0.10 (its demo setting).
 Halves: 2020 to mid-2023, mid-2023 to Nov 2026.
PASS for a change of dealing time (to demo first, never straight to live; DK decides): a later T beats 15:40 on net % a trade AND on total, pooled, in BOTH halves,
 by at least 0.05% a trade pooled, and the neighbouring times agree in direction (no single lucky minute). First look; independent check before any change."""
import numpy as np, pandas as pd, glob, sys
sys.path.insert(0, "runs/research/checker484"); from chk_daily import load, prep
def minute(sym):
    d = pd.concat([pd.read_csv(f, usecols=["ts", "open", "high", "low", "close"], parse_dates=["ts"]) for f in sorted(glob.glob(f"data_dukas/{sym}_*1m.csv.gz"))])
    d = d.drop_duplicates("ts").sort_values("ts").reset_index(drop=True); d["ny"] = d.ts.dt.tz_localize("UTC").dt.tz_convert("America/New_York").dt.tz_localize(None).values; return d
def run(m, D, T, thr):
    ny = m.ny.values; o, h, l = m.open.values, m.high.values, m.low.values; rec = []
    for day in [x for x in D.index if x >= pd.Timestamp("2020-01-02")]:
        a = np.searchsorted(ny, np.datetime64(day + pd.Timedelta("9h30m"))); b = np.searchsorted(ny, np.datetime64(day + pd.Timedelta(minutes=T))); e = np.searchsorted(ny, np.datetime64(day + pd.Timedelta("16h00m")))
        if e - a < 380 or b >= len(ny) or ny[b] > np.datetime64(day + pd.Timedelta(minutes=T + 5)): continue      # full sessions only, same days for every T
        rec.append((day, b, o[b], h[a:b].max(), l[a:b].min(), h[a:e].max()))
    S = pd.DataFrame(rec, columns=["day", "ib", "p", "hi", "lo", "fullhi"]).set_index("day"); ibs = ((S.p - S.lo) / (S.hi - S.lo)).values; ap = D.atrp.shift(1).reindex(S.index).values
    p, ib, ph, idx, n = S.p.values, S.ib.values, S.fullhi.values, S.index, len(S); rows = []; i = 1
    while i < n - 1:
        if ibs[i] < thr and not np.isnan(ap[i]):
            e_ = p[i]; stop = e_ * (1 - 5 * ap[i] / 100); x = None
            for j in range(i + 1, min(i + 5, n - 1) + 1):
                hit = np.nonzero(l[ib[j - 1] + 1: ib[j]] <= stop)[0]
                if len(hit): x = min(stop, o[ib[j - 1] + 1 + hit[0]]); break
                if p[j] > ph[j - 1] or j == i + 5: x = p[j]; break
            if x is None: break
            rows.append((idx[i], (x / e_ - 1) * 100 - 0.04 - 0.025 * (idx[j] - idx[i]).days)); i = j
        else: i += 1
    return pd.Series(dict(rows))
SY = {"SPX": "USA500IDXUSD", "NDX": "USATECHIDXUSD", "RUT": "USSC2000IDXUSD"}; M = {k: minute(v) for k, v in SY.items()}; DD = {k: prep(load(k), True) for k in SY}
TS = [900, 930, 940, 950, 955, 958, 960]; lab = lambda T: f"{T // 60}:{T % 60:02d}"; res = {}
for T in TS:
    for k in SY: res[(T, k)] = run(M[k], DD[k], T, 0.20)
    res[(T, "RUT10")] = run(M["RUT"], DD["RUT"], T, 0.10)
def line(x): a, b = x[:"2023-06-30"], x["2023-07-01":]; return f"n{len(x):4d} {x.mean():+.3f}% total {x.sum():+6.1f} | h1 n{len(a)} {a.mean():+.3f} tot {a.sum():+5.1f} | h2 n{len(b)} {b.mean():+.3f} tot {b.sum():+5.1f}"
for g in ("POOLED", "SPX", "NDX", "RUT", "RUT10"):
    print(g)
    for T in TS:
        x = pd.concat([res[(T, k)] for k in SY]).sort_index() if g == "POOLED" else res[(T, g)]; print(f"  T {lab(T)}  {line(x)}  t {x.mean() / x.std() * len(x) ** .5:+.1f}")
