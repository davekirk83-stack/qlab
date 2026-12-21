"""Checker 412: are the missing weekdays unusual? Return across each block of missing weekdays (last bar before -> first bar after)."""
import sys, numpy as np, pandas as pd
sys.path.insert(0, "/home/claude/qlab/runs/research/checker412")
from load import load
d = load(); cnt = pd.Series(1, index=d.index).resample("D").sum(); wk = cnt[cnt.index.dayofweek < 5]; z = wk[wk == 0].index
hol = {(1, 1), (12, 25), (12, 24)}; good_fri = {"2020-04-10", "2021-04-02", "2022-04-15", "2023-04-07", "2024-03-29", "2025-04-18", "2026-04-03"}
rows = []
for day in z:
    a = d[:day - pd.Timedelta(minutes=1)].iloc[-1]; b = d[day + pd.Timedelta(days=1):].iloc[0]
    kind = "holiday" if ((day.month, day.day) in hol or str(day.date()) in good_fri or str(day.date()) == "2023-07-04") else "data gap"
    rows.append((str(day.date()), kind, a.name, b.name, 1e4 * (b.open / a.close - 1)))
r = pd.DataFrame(rows, columns=["day", "kind", "last_before", "first_after", "ret_bp"]); r = r.drop_duplicates("last_before")
print(r.to_string(index=False)); g = r[r.kind == "data gap"]
print(f"\ndata-gap blocks {len(g)}: mean move across the hole {g.ret_bp.mean():+.1f}bp, median {g.ret_bp.median():+.1f}, mean |move| {g.ret_bp.abs().mean():.0f}bp, sum {g.ret_bp.sum():+.0f}bp")
dr = 1e4 * d.close.resample("D").last().dropna().pct_change().dropna(); print(f"normal daily move: mean {dr.mean():+.1f}bp, mean |move| {dr.abs().mean():.0f}bp")
