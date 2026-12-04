"""Standing event check for any trade list (DK 4 Dec 11:36-11:37: test each strategy for whether missing high-volatility events improves it; "It may be the
difference between a pass and a fail for marginal cases"). Usage: python src/research/event_check_trades.py <trades.csv> [t0 col] [t1 col] [bp col].
Events: CPI days, FOMC statement days (from 2018), payrolls (first Friday). A trade is an event trade if an event day falls between its entry and exit day (NY dates).
A sit-out is only PROPOSED when event trades are worse than the rest in BOTH halves of the history; the re-scored result is then shown with the monthly t."""
import sys, numpy as np, pandas as pd
sys.path.insert(0, "src"); import fomc
f = sys.argv[1]; c0, c1, cb = (sys.argv[2:5] + ["t0", "t1", "bp"][len(sys.argv) - 2:])[:3]
T = pd.read_csv(f); t0 = pd.to_datetime(T[c0], utc=True).dt.tz_convert("America/New_York"); t1 = pd.to_datetime(T[c1], utc=True).dt.tz_convert("America/New_York"); T["d0"] = t0.dt.date; T["d1"] = t1.dt.date; T["bp"] = T[cb]
cpi = set(pd.to_datetime(open("data_cpi_dates.txt").read().split()).date); fo = set(pd.DatetimeIndex(fomc.FOMC).date); nfp = set(d.date() for d in pd.date_range("2016-01-01", "2026-12-31", freq="B") if d.dayofweek == 4 and d.day <= 7)
def mt(x, t):
    m = x.groupby(t.dt.strftime("%Y-%m")).sum().reindex(pd.period_range(t0.min().strftime("%Y-%m"), t0.max().strftime("%Y-%m"), freq="M").strftime("%Y-%m"), fill_value=0.0); return m.mean() / m.std() * np.sqrt(len(m))
half = t0.sort_values().iloc[len(T) // 2].date(); print(f"{f}: trades {len(T)} mean {T.bp.mean():+.2f} sum {T.bp.sum():+.0f} monthly t {mt(T.bp, t0):.2f} | halves split at {half}")
for ev, S in {"CPI": cpi, "FOMC": fo, "Payrolls": nfp, "Any": cpi | fo | nfp}.items():
    hit = np.array([any(a <= x <= b for x in S) for a, b in zip(T.d0, T.d1)]); h1 = (T.d0 < half).values; e, o = T[hit], T[~hit]
    a1, b1, a2, b2 = T[hit & h1].bp.mean(), T[~hit & h1].bp.mean(), T[hit & ~h1].bp.mean(), T[~hit & ~h1].bp.mean(); both = (a1 < b1) and (a2 < b2)
    print(f"  {ev:8s}: event n {len(e):4d} mean {e.bp.mean():+8.2f} | rest n {len(o):5d} mean {o.bp.mean():+7.2f} | halves: {a1:+.1f} vs {b1:+.1f}, {a2:+.1f} vs {b2:+.1f} | worse in both halves: {'YES' if both else 'no'}"
          f" | sitting out: sum {o.bp.sum():+.0f}, monthly t {mt(o.bp, t0[~hit]):.2f}")

# ---- EX-ANTE version (known at entry): event day is the entry day or one of the next K trading days (K = 5th argument, default 2). And calendar months.
K = int(sys.argv[5]) if len(sys.argv) > 5 else 2; bd = pd.bdate_range("2015-12-01", "2027-01-31"); pos = {d.date(): i for i, d in enumerate(bd)}
def ahead(d, S): i = pos.get(d); return i is not None and any(bd[j].date() in S for j in range(i, min(i + K + 1, len(bd))))
print(f"\nEX-ANTE (event on the entry day or within the next {K} trading days; decided when the trade is opened):")
for ev, S in {"CPI": cpi, "FOMC": fo, "Payrolls": nfp, "Any": cpi | fo | nfp}.items():
    hit = np.array([ahead(a, S) for a in T.d0]); h1 = (T.d0 < half).values; e, o = T[hit], T[~hit]
    a1, b1, a2, b2 = T[hit & h1].bp.mean(), T[~hit & h1].bp.mean(), T[hit & ~h1].bp.mean(), T[~hit & ~h1].bp.mean()
    print(f"  {ev:8s}: n {len(e):4d} mean {e.bp.mean():+8.2f} | rest n {len(o):5d} mean {o.bp.mean():+7.2f} | halves: {a1:+.1f} vs {b1:+.1f}, {a2:+.1f} vs {b2:+.1f} | worse in both: {'YES' if (a1 < b1 and a2 < b2) else 'no'} | sitting out: sum {o.bp.sum():+.0f}, monthly t {mt(o.bp, t0[~hit]):.2f}")
print("\nCALENDAR MONTHS (n, mean; first half / second half means):"); mth = t0.dt.month.values; h1 = (T.d0 < half).values
for m in range(1, 13):
    g = T[mth == m]; print(f"  {m:2d}: n {len(g):4d} mean {g.bp.mean():+7.2f} sum {g.bp.sum():+6.0f} | {T[(mth == m) & h1].bp.mean():+7.1f} / {T[(mth == m) & ~h1].bp.mean():+7.1f}" + ("   <- negative in both halves" if (T[(mth == m) & h1].bp.mean() < 0 and T[(mth == m) & ~h1].bp.mean() < 0) else ""))
dow = t0.dt.dayofweek.values; print("ENTRY WEEKDAY (n, mean):", {["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"][k]: (int((dow == k).sum()), round(T[dow == k].bp.mean(), 1)) for k in range(7) if (dow == k).sum()})
