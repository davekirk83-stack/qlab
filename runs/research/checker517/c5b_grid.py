# The 4-hour grid is an arbitrary choice (bars starting 00,04,.. UTC). Same test on the three other grids, and on trades by how many grids agree.
import sys; sys.path.insert(0, "runs/research/checker517"); from lib import *
rng = np.random.default_rng(99); H = {k: bars(k) for k in MK}; base = {k: simulate(H[k], k) for k in MK}; cols = {}
for off in (0, 1, 2, 3):
    lv, Tall, sums = [], [], []
    st = {k: range_state(four_hour(H[k], off))[0] for k in MK}; T = pd.concat([tag(base[k], st[k]) for k in MK], ignore_index=True); cols[off] = T
    a, b = T[T.live].R, T[~T.live].R; d = a.mean() - b.mean(); t = d / np.sqrt(a.var() / len(a) + b.var() / len(b))
    T["ym"] = T.t.dt.strftime("%Y-%m"); g = np.array([(x.R[x.live].sum(), x.live.sum(), x.R[~x.live].sum(), (~x.live).sum()) for _, x in T.groupby("ym")], float); bs = []
    for _ in range(4000): s = g[rng.integers(0, len(g), len(g))].sum(0); bs.append(s[0] / s[1] - s[2] / s[3])
    pl = []
    for _ in range(1000):
        o = int(rng.integers(180, 1801)) * rng.choice([-1, 1]); tot = 0.0
        for k in MK: x = T[T.mkt == k]; tot += x.R.values[np.roll(st[k].live.values, o)[x.k4.values]].sum()
        pl.append(tot)
    nar = T[T.live & (T.wid < 6)]; far = T[T.live & (T.pos >= 0.8)]
    print(f"grid +{off}h: live n {len(a)} {a.mean():+.3f} (sum {a.sum():+.1f}) | none {b.mean():+.3f} (sum {b.sum():+.1f}) | diff {d:+.3f} Welch t {t:.2f} | month-bootstrap share diff>=0 {(np.array(bs) >= 0).mean():.3f} | placebo (same offset all markets) removing as much: {(np.array(pl) <= a.sum()).sum()}/1000 | narrow<6: n {len(nar)} {nar.R.mean():+.3f} | far edge: n {len(far)} {far.R.mean():+.3f} | live 20-22 {a[T.t < '2023'].mean():+.3f} 23-Oct25 {a[(T.t >= '2023') & (T.t < '2025-11-01')].mean():+.3f} Nov25+ {a[T.t >= '2025-11-01'].mean():+.3f}")
M = cols[0][["t", "mkt", "R"]].copy(); M["n"] = sum(cols[o].live.values.astype(int) for o in cols)
print("\nagreement of the four grids on the same 1,710 trades (number of grids calling a range live):")
for n_ in range(5): g = M[M.n == n_]; print(f"  live in {n_} of 4 grids: n {len(g):4d} | {g.R.mean():+.3f} | sum {g.R.sum():+7.1f} | 20-22 {g[g.t < '2023'].R.mean():+.3f} | 23-26 {g[g.t >= '2023'].R.mean():+.3f}")
print("  tag identical in all four grids: %.0f%% of trades; pairwise agreement with the owner's grid: " % (100 * M.n.isin([0, 4]).mean()) + ", ".join(f"+{o}h {100 * (cols[o].live.values == cols[0].live.values).mean():.0f}%" for o in (1, 2, 3)))
print("  average of the four grids: live %+.3f, none %+.3f, diff %+.3f" % (np.mean([cols[o][cols[o].live].R.mean() for o in cols]), np.mean([cols[o][~cols[o].live].R.mean() for o in cols]), np.mean([cols[o][cols[o].live].R.mean() - cols[o][~cols[o].live].R.mean() for o in cols])))
g = M[M.n >= 2]; h_ = M[M.n < 2]; print(f"  majority rule (live in 2+ grids): n {len(g)} {g.R.mean():+.3f} sum {g.R.sum():+.1f} | rest n {len(h_)} {h_.R.mean():+.3f} sum {h_.R.sum():+.1f}")
g = M[M.n >= 1]; h_ = M[M.n < 1]; print(f"  any grid live: n {len(g)} {g.R.mean():+.3f} sum {g.R.sum():+.1f} | rest n {len(h_)} {h_.R.mean():+.3f} sum {h_.R.sum():+.1f}")
