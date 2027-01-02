"""Second attempt (doc 557 rule): the commonly published form - break of the ASIAN range (00:00-08:00 London) during London morning (first 15-minute close beyond it, 08:00-11:00),
stop the middle of the range (A) or the other side (B), target 2R or 1R, out 16:30 London. Cost 0.3 / 0.6 points."""
import glob, numpy as np, pandas as pd
x = pd.concat([pd.read_csv(f, index_col=0, parse_dates=True) for f in sorted(glob.glob("data_dukas/XAUUSD_20*_1m.csv.gz"))]).sort_index(); x = x[~x.index.duplicated()]; x.index = x.index.tz_localize("UTC").tz_convert("Europe/London")
x = x[x.index.weekday < 5]; B = x.resample("15min").agg({"open": "first", "high": "max", "low": "min", "close": "last"}).dropna(); B["m"] = B.index.hour * 60 + B.index.minute
def run(stopmid, tg, cost):
    out = []
    for day, g in B.groupby(B.index.date):
        a = g[g.m < 480]; s = g[(g.m >= 480) & (g.m < 990)]
        if len(a) < 20 or len(s) < 20: continue
        hi, lo = a.high.max(), a.low.min(); H, L, C, M = s.high.values, s.low.values, s.close.values, s.m.values; side = 0
        for i in range(len(s)):
            if side == 0:
                if M[i] >= 660: break
                if C[i] > hi: side, e = 1, C[i]
                elif C[i] < lo: side, e = -1, C[i]
                if side: st = (hi + lo) / 2 if stopmid else (lo if side > 0 else hi); R = abs(e - st); tp = e + side * tg * R; res = None
                continue
            if (side > 0 and L[i] <= st) or (side < 0 and H[i] >= st): res = st; break
            if (side > 0 and H[i] >= tp) or (side < 0 and L[i] <= tp): res = tp; break
        if side and R > 0:
            if res is None: res = C[-1]
            out.append((pd.Timestamp(day), ((res - e) * side - cost) / R, ((res - e) * side - cost) / e * 1e4))
    return pd.DataFrame(out, columns=["d", "R", "bp"]).set_index("d")
f = lambda v: f"n {len(v):4d} {v.R.mean():+.3f}R {v.bp.mean():+5.1f}bp t {v.R.mean() / v.R.std() * np.sqrt(len(v)):+4.1f}"
for sm in (True, False):
    for tg in (2, 1):
        for cost in (0.3, 0.6):
            t = run(sm, tg, cost); print(f"stop {'mid' if sm else 'far'} target {tg}R cost {cost}: all {f(t)} | 2020-22 {f(t[t.index.year <= 2022])} | 2023-26 {f(t[t.index.year >= 2023])} | by year {t.groupby(t.index.year).bp.sum().round(0).astype(int).to_dict()}")
