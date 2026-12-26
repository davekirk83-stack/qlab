"""Checker 26 Dec: break down coil K2 vs K0 from the saved trade lists (runs/research/us_open_window_coil_K*.csv)."""
import numpy as np, pandas as pd
D = "/home/claude/qlab/runs/research/"
L = {k: pd.read_csv(f"{D}us_open_window_coil_{k}.csv", parse_dates=["t"]) for k in ("K0", "K1", "K2", "K3")}
for k, T in L.items():
    T["ig"] = T.pts - np.where(T.cash, 1.2, 2.2); ny = T.t.dt.tz_convert("America/New_York"); T["nym"] = ny.dt.hour * 60 + ny.dt.minute
    T["per"] = np.where(T.t < "2025-01-01", "H1 2024", np.where(T.t < "2025-12-01", "H2 2025-01..11", "TEST"))
    T["key"] = T.t.astype(str) + T.side.astype(str)
tt = lambda x: x.mean() / x.std() * np.sqrt(len(x)) if len(x) > 1 else np.nan
# 1. recompute the summary independently
for k, T in L.items():
    tr = T[T.t < "2025-12-01"]; mon = tr.groupby(tr.t.dt.strftime("%Y-%m")).ig.sum()
    print(k, "TRAIN n", len(tr), "mean %.2f total %.0f" % (tr.ig.mean(), tr.ig.sum()), {p: round(g.ig.mean(), 2) for p, g in T.groupby("per")},
          "TEST n", (T.per == "TEST").sum(), "worst TRAIN month %.1f (%s)" % (mon.min(), mon.idxmin()), "gross TRAIN mean %.2f" % tr.pts.mean())
K0, K2 = L["K0"], L["K2"]
# 2. window boundary check: K0 trades missing in K2 must all have NY fill in [510,600); none in K2 there
print("K2 trades with NY fill 08:30-09:59:", ((K2.nym >= 510) & (K2.nym < 600)).sum(), "| K1:", ((L["K1"].nym >= 570) & (L["K1"].nym < 600)).sum())
gone = K0[~K0.key.isin(K2.key)]; new = K2[~K2.key.isin(K0.key)]
print("K0 trades not in K2:", len(gone), "of which in window:", ((gone.nym >= 510) & (gone.nym < 600)).sum(), "| K2 trades not in K0 (freed slot):", len(new))
inw = K0[(K0.nym >= 510) & (K0.nym < 600)]
for lab, lo, hi in (("08:30-09:29", 510, 570), ("09:30-09:59", 570, 600), ("08:30-09:59", 510, 600)):
    x = K0[(K0.nym >= lo) & (K0.nym < hi)]
    print(f"K0 trades filled {lab}: " + " | ".join(f"{p} n {len(g)} mean {g.ig.mean():+.2f} gross {g.pts.mean():+.2f} sum {g.ig.sum():+.0f} t {tt(g.ig):+.2f}" for p, g in x.groupby("per")))
print("freed-slot trades in K2: " + " | ".join(f"{p} n {len(g)} mean {g.ig.mean():+.2f} sum {g.ig.sum():+.0f}" for p, g in new.groupby("per")))
# 3. by year/quarter and side, K0 vs K2
for col in ("Q", "side"):
    for k in ("K0", "K2"): L[k]["Q"] = L[k].t.dt.tz_convert(None).dt.to_period("Q").astype(str)
    a = L["K0"].groupby(col).ig.agg(["count", "mean", "sum"]); b = L["K2"].groupby(col).ig.agg(["count", "mean", "sum"])
    j = a.join(b, lsuffix="_K0", rsuffix="_K2").round(2); j["d_mean"] = (j.mean_K2 - j.mean_K0).round(2); j["d_sum"] = (j.sum_K2 - j.sum_K0).round(0); print(j.to_string())
for p in ("H1 2024", "H2 2025-01..11", "TEST"):
    for s in (1, -1):
        a = K0[(K0.per == p) & (K0.side == s)].ig; b = K2[(K2.per == p) & (K2.side == s)].ig
        print(p, "side", s, f"K0 {a.mean():+.2f} (n {len(a)}) K2 {b.mean():+.2f} (n {len(b)})")
# 4. daily difference: concentration and paired test
day = lambda T: T.groupby(T.t.dt.tz_convert("America/New_York").dt.date).ig.sum()
d = day(K2).subtract(day(K0), fill_value=0); d = d[d != 0]; d.index = pd.to_datetime(d.index)
print("days that differ:", len(d), "total diff %+.0f" % d.sum(), "TRAIN %+.0f TEST %+.0f" % (d[d.index < "2025-12-01"].sum(), d[d.index >= "2025-12-01"].sum()))
s = d.sort_values(); print("top 10 days for K2:", s.tail(10).round(0).to_dict()); print("worst 10 days:", s.head(10).round(0).to_dict())
for n in (5, 10, 20): print(f"diff without best {n} days: {s.iloc[:-n].sum():+.0f}")
print("share of differing days K2 better: %.2f" % (d > 0).mean())
rng = np.random.default_rng(1); v = d.values; bs = np.array([rng.choice(v, len(v)).sum() for _ in range(20000)]); print("bootstrap P(total diff <= 0) over differing days: %.3f" % (bs <= 0).mean())
for lab, dd in (("TRAIN", d[d.index < "2025-12-01"]), ("TEST", d[d.index >= "2025-12-01"])):
    v = dd.values; bs = np.array([rng.choice(v, len(v)).sum() for _ in range(20000)]); print(lab, "days", len(v), "diff %+.0f" % v.sum(), "P(<=0) %.3f" % (bs <= 0).mean(), "t %.2f" % tt(dd))
# 5. cost check: gross (no cost) and flat 1.7 cost
for k in ("K0", "K2"):
    T = L[k]; tr = T[T.t < "2025-12-01"]; te = T[T.t >= "2025-12-01"]
    print(k, "gross mean TRAIN %.2f TEST %.2f | flat 2.2 cost TRAIN %.2f TEST %.2f | h1 %.2f h2 %.2f (gross)" % (tr.pts.mean(), te.pts.mean(), tr.pts.mean() - 2.2, te.pts.mean() - 2.2,
          T[T.per == "H1 2024"].pts.mean(), T[T.per == "H2 2025-01..11"].pts.mean()))
# 6. data-release days: K0 trades in 08:30-09:29 by fill minute bucket
x = K0[(K0.nym >= 510) & (K0.nym < 570)].copy(); x["b"] = (x.nym // 15) * 15
print(x.groupby("b").ig.agg(["count", "mean", "sum"]).round(2).rename(index=lambda m: f"{m//60:02d}:{m%60:02d}").to_string())
print("exit types in K0 08:30-09:29:", x.how.value_counts().to_dict(), "| all K0:", (K0.how.value_counts(normalize=True).round(2)).to_dict())
