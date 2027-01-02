"""Re-audit: gold London-session opening-range breakout (doc 195 rule, unchanged) on XAUUSD 1-minute bars 2020-26 (was judged on 7 months).
Session 08:00-16:30 London. Range = first 30 minutes. First 15-minute close beyond it within 3 hours of the open -> enter at that close; stop the other side of
the range; target 2R; out at the session end; inside a bar the stop comes first. Cost in points, round trip: 0.3 (doc 195) and 0.6. Also a NY-session row (08:00-17:00 NY)."""
import glob, numpy as np, pandas as pd
x = pd.concat([pd.read_csv(f, index_col=0, parse_dates=True) for f in sorted(glob.glob("data_dukas/XAUUSD_20*_1m.csv.gz"))]).sort_index(); x = x[~x.index.duplicated()]; x.index = x.index.tz_localize("UTC")
def run(tz, a, b, cost):
    q = x.copy(); q.index = q.index.tz_convert(tz); mm = q.index.hour * 60 + q.index.minute; q = q[(mm >= a) & (mm < b) & (q.index.weekday < 5)]
    B = q.resample("15min").agg({"open": "first", "high": "max", "low": "min", "close": "last"}).dropna(); out = []
    for day, g in B.groupby(B.index.date):
        if len(g) < 20: continue
        m = g.index.hour * 60 + g.index.minute
        if m[0] != a: continue
        hi, lo = g.high.iloc[:2].max(), g.low.iloc[:2].min(); H, L, C = g.high.values, g.low.values, g.close.values; side = 0
        for i in range(2, len(g)):
            if side == 0:
                if m[i] >= a + 180: break
                if C[i] > hi: side, e, st = 1, C[i], lo
                elif C[i] < lo: side, e, st = -1, C[i], hi
                if side: R = abs(e - st); tp = e + side * 2 * R; res = None
                continue
            if (side > 0 and L[i] <= st) or (side < 0 and H[i] >= st): res = st; break
            if (side > 0 and H[i] >= tp) or (side < 0 and L[i] <= tp): res = tp; break
        if side and R > 0:
            if res is None: res = C[-1]
            out.append((pd.Timestamp(day), side, ((res - e) * side - cost) / R, ((res - e) * side - cost) / e * 1e4))
    return pd.DataFrame(out, columns=["d", "side", "R", "bp"]).set_index("d")
f = lambda v: f"n {len(v):4d} {v.R.mean():+.3f}R {v.bp.mean():+5.1f}bp t {v.R.mean() / v.R.std() * np.sqrt(len(v)):+4.1f} win {(v.R > 0).mean():.0%}"
for lab, tz, a, b in (("London 08:00-16:30", "Europe/London", 480, 990), ("New York 08:00-17:00", "America/New_York", 480, 1020)):
    for cost in (0.3, 0.6):
        t = run(tz, a, b, cost); y = t.groupby(t.index.year).R.sum().round(0).astype(int).to_dict()
        print(f"{lab} cost {cost}: all {f(t)} | 2020-22 {f(t[t.index.year <= 2022])} | 2023-26 {f(t[t.index.year >= 2023])} | 2025-26 {f(t[t.index.year >= 2025])} | long {t[t.side > 0].R.mean():+.3f} short {t[t.side < 0].R.mean():+.3f}\n   R by year {y}; worst run of R: {(t.R.cumsum() - t.R.cumsum().cummax()).min():.1f}")
