# Check 5 (variants), plus robustness of the split and the filter applied properly inside the simulation.
import sys; sys.path.insert(0, "runs/research/checker517"); from lib import *
H = {k: bars(k) for k in MK}; ST = {k: range_state(four_hour(H[k]))[0] for k in MK}
VAR = {"BASE": {}, "T2": dict(tgt=2.0), "T4": dict(tgt=4.0), "NOEXT": dict(noext=True), "FRESH": dict(fresh=True), "CASH": dict(cash=True)}
def skiparr(h, st):   # per signal bar: is a range live at the last 4h bar completed by the signal hour's close
    tc = h.index + pd.Timedelta(hours=1); k = st.index.searchsorted(tc, side="right") - 1; return np.where(k >= 0, st.live.values[np.clip(k, 0, None)], False)
def per(g, a, b): x = g[(g.t >= a) & (g.t < b)]; return x.R.mean() if len(x) else np.nan, x.R.sum(), len(x)
def row(lab, g):
    p1 = per(g, "2020", "2023"); p2 = per(g, "2023", "2030"); p2a = per(g, "2023", "2025-11-01"); p3 = per(g, "2025-11-01", "2030"); ms = {m: g[g.mkt == m].R.sum() for m in MK}
    ok = p1[1] > 0 and p2[1] > 0 and sum(v > 0 for v in ms.values()) >= 3
    print(f"  {lab:34s} n {len(g):4d} | {g.R.mean():+.3f} sum {g.R.sum():+7.1f} | 20-22 {p1[0]:+.3f} ({p1[1]:+.0f}) | 23-26 {p2[0]:+.3f} ({p2[1]:+.0f}) [23-Oct25 {p2a[0]:+.3f}, Nov25+ {p3[0]:+.3f}] | " + " ".join(f"{m} {v:+.0f}" for m, v in ms.items()) + (" | PASSES both periods + 3 of 4" if ok else "")); return ok
print("=== 5. each variant, tagged (map) and with the filter applied in the simulation ===")
keep = {}
for v, kw in VAR.items():
    T = pd.concat([tag(simulate(H[k], k, **kw), ST[k]) for k in MK], ignore_index=True)
    F = pd.concat([simulate(H[k], k, skip=skiparr(H[k], ST[k]), **kw) for k in MK], ignore_index=True); keep[v] = (T, F)
    print(v); row("all", T); row("range live", T[T.live]); row("no range (tag)", T[~T.live]); row("filter applied in the sim", F)
    a, b = T[T.live].R, T[~T.live].R; print(f"      diff {a.mean() - b.mean():+.3f}, Welch t {(a.mean() - b.mean()) / np.sqrt(a.var() / len(a) + b.var() / len(b)):.2f}")
print("\n=== no-range mean and t against zero, by variant (month-cluster bootstrap 95%) ===")
rng = np.random.default_rng(1)
for v, (T, F) in keep.items():
    g = F.groupby(F.t.dt.strftime("%Y-%m")).R.agg(["sum", "size"]).values; bs = [(lambda s: s[:, 0].sum() / s[:, 1].sum())(g[rng.integers(0, len(g), len(g))]) for _ in range(4000)]
    print(f"  {v:6s} filtered: {F.R.mean():+.3f} a trade, 95% {np.percentile(bs, 2.5):+.3f} to {np.percentile(bs, 97.5):+.3f}; share of draws above zero {(np.array(bs) > 0).mean():.2f}; by year " + str(F.groupby(F.t.dt.year).R.sum().round(0).to_dict()))

print("\n=== robustness of the BASE split ===")
B = keep["BASE"][0]
def split(lab, T): a, b = T[T.live], T[~T.live]; print(f"  {lab:52s} live n {len(a):3d} {a.R.mean():+.3f} sum {a.R.sum():+7.1f} [20-22 {a[a.t < '2023'].R.mean():+.3f} | 23-26 {a[a.t >= '2023'].R.mean():+.3f}] | none n {len(b):4d} {b.R.mean():+.3f} sum {b.R.sum():+6.1f} [20-22 {b[b.t < '2023'].R.mean():+.3f} | 23-26 {b[b.t >= '2023'].R.mean():+.3f}] | mkts live<none {sum(a[a.mkt == m].R.mean() < b[b.mkt == m].R.mean() for m in MK)}/4")
split("as the owner ran it", B)
base = {k: simulate(H[k], k) for k in MK}
for off in (1, 2, 3): split(f"4-hour bars started {off}h later", pd.concat([tag(base[k], range_state(four_hour(H[k], off))[0]) for k in MK]))
split("4-hour bars from weekdays only (scanner's own loader)", pd.concat([tag(base[k], range_state(four_hour(H[k], 0, True))[0]) for k in MK]))
split("tag delayed by one more 4h bar", pd.concat([tag(base[k], ST[k].set_axis(ST[k].index + pd.Timedelta(hours=4))) for k in MK]))
split("tag delayed by one day (6 bars)", pd.concat([tag(base[k], ST[k].set_axis(ST[k].index + pd.Timedelta(hours=24))) for k in MK]))
split("exit after 48 clock hours (as the engine) not 48 bars", pd.concat([tag(simulate(H[k], k, clock48=True), ST[k]) for k in MK]))
split("costs doubled", pd.concat([tag(simulate(H[k], k, cost_mult=2.0), ST[k]) for k in MK]))
split("no costs (spread 0; financing kept)", pd.concat([tag(simulate(H[k], k, cost_mult=0.0), ST[k]) for k in MK]))
# scanner v1 settings
old = (S.MIN_SW, S.MAX_SLOPE, S.MIN_AGE, S.MAX_OUT, S.MIN_W, S.MAX_W); S.MIN_SW, S.MAX_SLOPE, S.MIN_AGE, S.MAX_OUT, S.MIN_W, S.MAX_W = 2, 0.45, 36, 0.05, 2.5, 16.0
split("scanner v1 settings (looser ranges)", pd.concat([tag(base[k], range_state(four_hour(H[k]))[0]) for k in MK]))
S.MIN_SW, S.MAX_SLOPE, S.MIN_AGE, S.MAX_OUT, S.MIN_W, S.MAX_W = 3, 0.22, 60, 0.02, 2.5, 12.0
split("stricter than v2 (slope .22, age 60, out .02, max 12)", pd.concat([tag(base[k], range_state(four_hour(H[k]))[0]) for k in MK]))
S.MIN_SW, S.MAX_SLOPE, S.MIN_AGE, S.MAX_OUT, S.MIN_W, S.MAX_W = old
# cross-market: tag each market's trades with ANOTHER market's range state
print("  cross-tag (trades of row market, range state of column market): live mean / none mean")
for a in MK: print("   ", a, " | ".join(f"{b}: {(lambda T: '%+.2f / %+.2f' % (T[T.live].R.mean(), T[~T.live].R.mean()))(tag(base[a], ST[b]))}" for b in MK))
F = keep["BASE"][1]; print(f"\n  BASE with the filter applied in the simulation: {len(F)} trades (the tag alone leaves 1040; {len(F) - 1040} extra trades become possible because a skipped trade no longer blocks the market)")
print("  filtered BASE by year: " + str(F.groupby(F.t.dt.year).R.agg(['size', 'sum']).round(1).to_dict('index')))
eq = F.sort_values("t").R.cumsum(); print("  filtered BASE worst fall %.1f ATR; unfiltered worst fall %.1f ATR" % ((eq - eq.cummax()).min(), (lambda e: (e - e.cummax()).min())(B.sort_values("t").R.cumsum())))
