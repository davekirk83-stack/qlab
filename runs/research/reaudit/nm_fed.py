import pandas as pd, numpy as np
T = pd.read_csv("runs/research/nm_exit_fixes_base_trades.csv"); T["d"] = pd.to_datetime(T.entry_t, utc=True).dt.tz_convert("America/New_York").dt.normalize().dt.tz_localize(None)
F = sorted(pd.Timestamp(l.split("#")[0].strip()) for l in open("runs/fomc_dates.txt") if len(l.split("#")[0].strip()) == 10)
import exchange_calendars as xc
S = xc.get_calendar("XNYS").sessions_in_range("2015-06-01", "2026-12-31").tz_localize(None); pos = {d: i for i, d in enumerate(S)}
lab = {}
for f in F:
    if f in pos:
        for k in (0, 1, 2): lab[S[pos[f] - k]] = k
T["k"] = T.d.map(lab); bp = T.ret * 1e4
f = lambda v: f"n {len(v):4d} mean {v.mean():+6.2f}bp total {v.sum() / 100:+6.2f}% t {v.mean() / v.std() * np.sqrt(len(v)):+.1f}" if len(v) > 2 else f"n {len(v)}"
print("all      ", f(bp)); print("outside  ", f(bp[T.k.isna()])); print("inside   ", f(bp[T.k.notna()]))
for k, nm in ((0, "decision day"), (1, "day before"), (2, "two days before")): print(f"  {nm:16s}", f(bp[T.k == k]))
for a, b in ((2016, 2020), (2021, 2026)):
    m = (T.d.dt.year >= a) & (T.d.dt.year <= b); print(f"{a}-{b}: inside {f(bp[m & T.k.notna()])} | outside {f(bp[m & T.k.isna()])}")
    for k in (0, 1, 2): print(f"     k={k}: {f(bp[m & (T.k == k)])}")
print("inside total % by year:", (bp[T.k.notna()].groupby(T.d.dt.year).sum() / 100).round(2).to_dict())
yrs = (T.d.max() - T.d.min()).days / 365.25; print(f"gain from sitting out the window: {-bp[T.k.notna()].sum() / 100 / yrs:+.2f}% a year of the position; decision day only {-bp[T.k == 0].sum() / 100 / yrs:+.2f}%")
