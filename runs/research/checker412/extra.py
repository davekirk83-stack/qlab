"""Checker 412 extras: (a) the claim's bar convention (close of the 19:00 bar -> close of the 08:00 bar); (b) recent stretch; (c) gap by weekday (rollover carry signature)."""
import sys, numpy as np, pandas as pd
sys.path.insert(0, "/home/claude/qlab/runs/research/checker412")
from load import load
d = load(); idx = d.index.values.astype("datetime64[ns]"); cl = d.close.values; op = d.open.values; tol = np.timedelta64(10, "m")
days = pd.date_range("2020-01-01", "2026-11-27", freq="D"); U = lambda t: t.tz_convert("UTC").tz_localize(None).values.astype("datetime64[ns]")
e = U((days - pd.Timedelta(days=1)).tz_localize("America/New_York") + pd.Timedelta(hours=19)); x = U(days.tz_localize("Europe/London") + pd.Timedelta(hours=8))
p = np.clip(np.searchsorted(idx, e, "left"), 0, len(idx) - 1); pe = np.where(idx[p] - e <= tol, cl[p], np.nan)
q = np.clip(np.searchsorted(idx, x, "right") - 1, 0, len(idx) - 1); px = np.where(x - idx[q] <= tol, cl[q], np.nan)
s = pd.Series(1e4 * (px / pe - 1), index=days); s = s[(days.dayofweek >= 1) & (days.dayofweek <= 4)].dropna(); y = s.groupby(s.index.year).mean()
print(f"(a) claim's convention: n {len(s)} gross {s.mean():+.2f} t {s.mean()/(s.std()/len(s)**.5):+.2f} net {s.mean()-1.37:+.2f} t {(s.mean()-1.37)/(s.std()/len(s)**.5):+.2f} years net [{' '.join(f'{v-1.37:+.1f}' for v in y)}] %/yr {(s.mean()-1.37)*len(s)/6.9/100:+.2f}")
n = pd.read_csv("/home/claude/qlab/runs/research/checker412/asia_nightly_net.csv", index_col=0, parse_dates=True).net_bp
for a, b in [("2026-04-01", "2026-11-30"), ("2026-07-01", "2026-11-30"), ("2025-12-01", "2026-11-30")]:
    z = n[a:b]; print(f"(b) net {a}..{b}: n {len(z)} mean {z.mean():+.2f}bp sum {z.sum():+.0f}bp sd {z.std():.0f}")
print("    nightly sd by year:", n.groupby(n.index.year).std().round(0).to_dict())
q4 = n.groupby([n.index.year, n.index.quarter]).sum().round(0); print("    net bp by quarter:", " ".join(f"{a}Q{b}:{v:+.0f}" for (a, b), v in q4.items()))
# (c) gap by weekday and year, using open of first bar after 16:30 / 19:00 NY
g0 = U(days.tz_localize("America/New_York") + pd.Timedelta(hours=16, minutes=30)); g1 = U(days.tz_localize("America/New_York") + pd.Timedelta(hours=19))
a_ = np.clip(np.searchsorted(idx, g0, "left"), 0, len(idx) - 1); b_ = np.clip(np.searchsorted(idx, g1, "left"), 0, len(idx) - 1)
g = pd.Series(1e4 * (np.where(idx[b_] - g1 <= tol, op[b_], np.nan) / np.where(idx[a_] - g0 <= tol, op[a_], np.nan) - 1), index=days).dropna(); g = g[g.index.dayofweek < 4]
t = g.groupby([g.index.year, g.index.dayofweek]).mean().unstack().round(1); print("(c) gap 16:30->19:00 NY mean bp by year and weekday (Wed carries the 3-day roll):"); print(t.to_string())
print("    Wed minus other days:", round(g[g.index.dayofweek == 2].mean() - g[g.index.dayofweek != 2].mean(), 2), "bp; one day of carry at 4-5% a year = 1.1-1.4bp, so 2 extra days = 2.2-2.8bp")
