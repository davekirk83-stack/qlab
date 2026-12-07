"""DK 7 Dec 15:57: "BTC absolutely tanked over the weekend. I doubt its over, since the low was on a weekend."
Descriptive check of that belief, not a book. Bitcoin spot, hourly, Jan 2018-Nov 2026 (Coinbase 2018-20 + data_long/btc_1m.parquet).
A SELL-OFF LOW = a UTC day whose low is the lowest of the previous 30 days and is not undercut on the following 2 days (so it is known two days
later - where we stand on Monday 7 Dec with a Saturday 5 Dec low). Split by the day of the low: weekend (Sat/Sun UTC) or weekday.
Measured from the close of day+2: was the low undercut within 7 / 14 / 30 days; the deepest fall below the low in 30 days; price 7 / 30 days on.
Also the same split restricted to big sell-offs (low at least 20% below the 30-day high)."""
import pandas as pd, numpy as np
a = pd.read_csv("data_long/btc_cb_1h_2018_2020.csv", index_col=0, parse_dates=True); a.index = pd.to_datetime(a.index, utc=True)
b = pd.read_parquet("data_long/btc_1m.parquet"); b.index = pd.DatetimeIndex(b.index).tz_localize("UTC")
cols = [c for c in ("open", "high", "low", "close") if c in a.columns and c in b.columns]; x = pd.concat([a[cols], b[cols]]); x = x[~x.index.duplicated()].sort_index()
d = x.resample("1D").agg({"open": "first", "high": "max", "low": "min", "close": "last"}).dropna(); print("days", len(d), d.index[0].date(), d.index[-1].date())
lo, hi, cl = d.low.values, d.high.values, d.close.values; n = len(d); R = []
for i in range(30, n - 32):
    if lo[i] < lo[i - 30:i].min() and lo[i + 1] > lo[i] and lo[i + 2] > lo[i]:
        ref = cl[i + 2]; f = lambda k: lo[i + 3:i + 3 + k].min()
        R.append(dict(day=d.index[i], wk=d.index[i].dayofweek >= 5, depth=lo[i] / hi[i - 30:i + 1].max() - 1, u7=f(7) < lo[i], u14=f(14) < lo[i], u30=f(30) < lo[i],
                      worst30=min(f(30) / lo[i] - 1, 0), r7=cl[i + 9] / ref - 1, r30=cl[i + 32] / ref - 1, bounce=ref / lo[i] - 1))
T = pd.DataFrame(R)
def show(lab, q):
    for nm, g in (("weekend low", q[q.wk]), ("weekday low", q[~q.wk])):
        if not len(g): print(f"  {lab} {nm}: none"); continue
        print(f"  {lab} {nm}: n {len(g):3d} | undercut within 7d {g.u7.mean():.0%}, 14d {g.u14.mean():.0%}, 30d {g.u30.mean():.0%} | median further fall below the low in 30d {g.worst30.median():+.1%} (mean {g.worst30.mean():+.1%}) | "
              f"from day+2 close: 7d {g.r7.median():+.1%} median, 30d {g.r30.median():+.1%} median, up after 30d {(g.r30 > 0).mean():.0%}")
print("ALL 30-day sell-off lows that held for 2 days:"); show("all", T)
print("BIG ones (low >= 20% below the 30-day high):"); show("big", T[T.depth <= -0.20])
print("VERY big (>= 30% below):"); show("30%+", T[T.depth <= -0.30])
B = T[T.depth <= -0.25]; print("\nevery case >= 25% below the 30-day high:"); print(B.assign(day=B.day.dt.strftime("%Y-%m-%d %a")).round(3)[["day", "depth", "bounce", "u7", "u30", "worst30", "r7", "r30"]].to_string(index=False))
