# Check 2: look-ahead. (a) truncate-and-recompute on a sample, (b) fill tag v placement tag, (c) ranges that end between placement and fill.
import sys; sys.path.insert(0, "runs/research/checker520")
from lib import *
T = pd.read_pickle(f"{CACHE}/camp.pkl"); rng = np.random.default_rng(520); mis = 0; tot = 0; near = 0
for c in COINS:
    d = bars(c); g = T[T.coin == c]; st = pd.read_pickle(f"{CACHE}/state_{c}.pkl"); d4 = four_hour(d); ct = st["ct"]
    # bars where the state changes (detections and breaks)
    live = np.isfinite(st["RH"]); chg = np.nonzero(np.r_[False, live[1:] != live[:-1]])[0]; cht = ct[chg]
    dist = np.array([np.abs((cht - t).total_seconds()).min() / 3600 for t in g.tfill]); pick = set(np.argsort(dist)[:15]) | set(rng.choice(len(g), 25, replace=False))
    for q in sorted(pick):
        row = g.iloc[q]
        for when, z0 in ((row.tfill, row.zone_fill), (row.t, row.zone_place)):
            i = ct.searchsorted(when, side="right") - 1; sub = d4.iloc[:i + 1]          # only 4h bars complete at the tag time
            assert sub.index[-1] + pd.Timedelta(hours=4) <= when
            s2 = state(None, d4=sub); z1 = tag(s2, when, row.px)[0]; tot += 1; mis += z1 != z0; near += dist[q] <= 8
            if z1 != z0: print("MISMATCH", c, when, z0, z1)
    print(c, "done", tot, mis, flush=True)
print(f"\n(a) truncate-and-recompute: {tot} tags on {tot // 2} campaigns (fill and placement), {near // 2} within 8h of a detection or break: {mis} mismatches")
N = T[T.coin != "BTC"]; uf = N.zone_fill == "range: upper half"; up = N.zone_place == "range: upper half"
print(f"\n(b) nine unseen coins: upper half at FILL {uf.sum()}, at PLACEMENT {up.sum()}, both {(uf & up).sum()}, fill only {(uf & ~up).sum()}, placement only {(~uf & up).sum()}; any zone differs {(N.zone_fill != N.zone_place).sum()} of {len(N)}")
lag = (N.tfill - N.t).dt.total_seconds() / 3600; print(f"    hours from placement to first fill: median {lag.median():.1f}, 75% {lag.quantile(.75):.1f}, 90% {lag.quantile(.9):.1f}, max {lag.max():.0f}; filled in the placement bar {(lag == 0).mean():.0%}")
for lab, m in (("fill only (tag appeared after placement)", uf & ~up), ("placement only (range gone or price moved zone by fill)", ~uf & up), ("both", uf & up)):
    g = N[m]; print(f"    {lab:55s} n{len(g):4d} mean {g.r.mean():+.3f} total {g.r.sum():+.1f}")
g = N[~uf & up]; print("    placement-only became at fill: " + ", ".join(f"{k} {v}" for k, v in g.zone_fill.value_counts().items()))
g = N[uf & ~up]; print("    fill-only was at placement: " + ", ".join(f"{k} {v}" for k, v in g.zone_place.value_counts().items()))
rl = N.zone_place.str.startswith("range"); ended = rl & ~N.zone_fill.str.startswith("range"); born = ~rl & N.zone_fill.str.startswith("range")
print(f"\n(c) range live at placement {rl.sum()}; of those the range had ENDED by the first fill {ended.sum()} ({ended.sum() / rl.sum():.1%}); a range was detected between placement and fill {born.sum()}")
print(f"    ended-before-fill campaigns: mean {N[ended].r.mean():+.3f} total {N[ended].r.sum():+.1f} | broke: " + ", ".join(f"{k} {v}" for k, v in N[ended].zone_fill.value_counts().items()))
# position above the range high is counted as 'upper half' by the owner's rule
for nm, col, pc in (("fill", "zone_fill", "pos_fill"), ("placement", "zone_place", "pos_place")):
    u = N[N[col] == "range: upper half"]; ab = u[u[pc] > 1]; print(f"    {nm}: 'upper half' includes first rung ABOVE the range high in {len(ab)} of {len(u)} (mean {ab.r.mean():+.3f}); inside 0.5-1.0: {len(u) - len(ab)} at {u[u[pc] <= 1].r.mean():+.3f}")
h = N.t.median(); print("\nMARKS re-scored with the PLACEMENT tag:")
print(f"  (1) below the rest in both halves: first {N[up & (N.t < h)].r.mean():+.3f} v {N[~up & (N.t < h)].r.mean():+.3f}; second {N[up & (N.t >= h)].r.mean():+.3f} v {N[~up & (N.t >= h)].r.mean():+.3f}")
print(f"  (2) their total {N[up].r.sum():+.1f}")
k = [c for c in ALTS if N[(N.coin == c) & up].r.mean() < N[(N.coin == c) & ~up].r.mean()]; print(f"  (3) coins with upper half below own rest: {len(k)} of 9 ({' '.join(k)})")
