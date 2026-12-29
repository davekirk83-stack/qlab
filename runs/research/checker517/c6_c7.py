import sys; sys.path.insert(0, "runs/research/checker517"); from lib import *
rng = np.random.default_rng(6); H = {k: bars(k) for k in MK}; base = {k: simulate(H[k], k) for k in MK}
print("=== grids: unanimous trades, and narrow / wide by grid ===")
cols = {}; sts = {}
for off in (0, 1, 2, 3): sts[off] = {k: range_state(four_hour(H[k], off))[0] for k in MK}; cols[off] = pd.concat([tag(base[k], sts[off][k]) for k in MK], ignore_index=True)
n = sum(cols[o].live.values.astype(int) for o in cols); R = cols[0].R.values; a, b = R[n == 4], R[n == 0]
print("  live in all 4 grids %+.3f (n%d) v live in none %+.3f (n%d): diff %+.3f, Welch t %.2f" % (a.mean(), len(a), b.mean(), len(b), a.mean() - b.mean(), (a.mean() - b.mean()) / np.sqrt(a.var() / len(a) + b.var() / len(b))))
for off in cols:
    T = cols[off]; nar = T.live & (T.wid < 6); wide = T.live & (T.wid >= 6); x, y = T[nar].R, T[~nar].R; pl = []
    for _ in range(1000):
        o = int(rng.integers(180, 1801)) * rng.choice([-1, 1]); tot = 0.0
        for k in MK:
            s = sts[off][k]; m = np.roll((s.live & ((s.RH - s.RL) / s.A < 6)).values, o); q = T[T.mkt == k]; tot += q.R.values[m[q.k4.values]].sum()
        pl.append(tot)
    print(f"  grid +{off}h: narrow (<6 ATR) n {nar.sum()} {x.mean():+.3f} sum {x.sum():+.1f} [20-22 {T[nar & (T.t < '2023')].R.mean():+.3f}, 23-Oct25 {T[nar & (T.t >= '2023') & (T.t < '2025-11-01')].R.mean():+.3f}, Nov25+ {T[nar & (T.t >= '2025-11-01')].R.mean():+.3f}; mkts neg {sum(T[nar & (T.mkt == m)].R.sum() < 0 for m in MK)}/4] | wide n {wide.sum()} {T[wide].R.mean():+.3f} | everything else (wide + none) n {len(y)} {y.mean():+.3f} sum {y.sum():+.1f} | t narrow v rest {(x.mean() - y.mean()) / np.sqrt(x.var() / len(x) + y.var() / len(y)):.2f} | placebo as bad: {(np.array(pl) <= x.sum()).sum()}/1000")
print("  width cut tried at other values, owner's grid (live and narrower than X): " + ", ".join(f"<{w}: n{(lambda g: '%d %+.2f' % (len(g), g.R.mean()))(cols[0][cols[0].live & (cols[0].wid < w)])}" for w in (4, 5, 6, 7, 8, 10)))
print("  same, average of 4 grids: " + ", ".join(f"<{w}: {np.mean([cols[o][cols[o].live & (cols[o].wid < w)].R.mean() for o in cols]):+.2f}" for w in (4, 5, 6, 7, 8, 10)))

print("\n=== 6. how much 4-hour history does the range state need? (state recomputed from only the last N 4h bars before each sampled entry) ===")
E = pd.read_pickle(f"{OUT}/base_trades.pkl"); res = {N: [0, 0, 0, 0] for N in (125, 250, 500, 1000, 2000)}
for k in MK:
    d4 = four_hour(H[k]); comp = d4.index + pd.Timedelta(hours=4); T = E[(E.mkt == k) & (E.k4 > 2100)]; T = T.iloc[rng.choice(len(T), 60, replace=False)]
    for r in T.itertuples():
        for N in res:
            sub = d4.iloc[r.k4 - N + 1:r.k4 + 1]; closed, cur, X = S.walk(sub); lv = cur is not None; res[N][0] += 1; res[N][1] += (lv == r.live); res[N][2] += (lv and not r.live); res[N][3] += (r.live and not lv)
for N, v in res.items(): print(f"  last {N:4d} 4h bars (~{N / 6:.0f} trading days): agrees with full history {v[1]}/{v[0]} ({100 * v[1] / v[0]:.0f}%); says live when full says none {v[2]}; misses a live range {v[3]}")
print("  the demo engine itself holds 6,000 five-minute bars = 500 hours = about 125 four-hour bars")

print("\n=== 7. range ladder (owner's csv) ===")
import os
f = "runs/research/maps/ladder_by_structure.csv"
if os.path.exists(f):
    Ld = pd.read_csv(f); Ld["t"] = pd.to_datetime(Ld.t, utc=True); Ld["live"] = Ld.live.astype(bool); a, b = Ld[Ld.live].r * 100, Ld[~Ld.live].r * 100
    print(f"  {len(Ld)} ladders; live n {len(a)} {a.mean():+.4f}% (sd {a.std():.3f}) | none n {len(b)} {b.mean():+.4f}% | diff {a.mean() - b.mean():+.4f}%, Welch t {(a.mean() - b.mean()) / np.sqrt(a.var() / len(a) + b.var() / len(b)):.2f}; won {100 * (a > 0).mean():.0f}% v {100 * (b > 0).mean():.0f}%")
    Ld["ym"] = Ld.t.dt.strftime("%Y-%m"); g = np.array([(x.r[x.live].sum(), x.live.sum(), x.r[~x.live].sum(), (~x.live).sum()) for _, x in Ld.groupby("ym")], float) ; bs = []
    for _ in range(3000): s = g[rng.integers(0, len(g), len(g))].sum(0); bs.append(100 * (s[0] / s[1] - s[2] / s[3]))
    print(f"  month-cluster bootstrap of the difference: 95% {np.percentile(bs, 2.5):+.4f}% to {np.percentile(bs, 97.5):+.4f}%")
    for m, x in Ld.groupby("mkt"): print(f"    {m:7s} live n {x.live.sum():5d} {100 * x[x.live].r.mean():+.4f}% | none n {(~x.live).sum():5d} {100 * x[~x.live].r.mean():+.4f}%")
    for s_, x in Ld.groupby("side"): print(f"    side {s_:+d} live {100 * x[x.live].r.mean():+.4f}% | none {100 * x[~x.live].r.mean():+.4f}%")
    for lab, c in (("2020-22", Ld.t < "2023"), ("2023-26", Ld.t >= "2023")): x = Ld[c]; print(f"    {lab} live {100 * x[x.live].r.mean():+.4f}% | none {100 * x[~x.live].r.mean():+.4f}%")
    print("    by exit: " + str((100 * Ld.groupby(["live", "why"]).r.mean()).round(3).to_dict()) + " ; exit mix live " + str(Ld[Ld.live].why.value_counts(normalize=True).round(3).to_dict()) + " none " + str(Ld[~Ld.live].why.value_counts(normalize=True).round(3).to_dict()))
    print("    typical |result| per ladder %.3f%% ; cost-free comparison not possible from the csv (columns: %s)" % (100 * Ld.r.abs().mean(), ",".join(Ld.columns)))
