# Small extras: flagged means against ZERO (what matters for a skip), BTC discovery significance, speed measure by halves on fixed first-half cut.
import sys; sys.path.insert(0, "runs/research/checker520")
from lib import *
T = pd.read_pickle(f"{CACHE}/camp.pkl"); N = T[T.coin != "BTC"].reset_index(drop=True); B = T[T.coin == "BTC"].reset_index(drop=True); h = N.t.median()
def m0(g): b, se, t = ols_cluster(g.r.values, np.ones((len(g), 1)), g.week.values); return f"n {len(g):4d} mean {b[0]:+.3f} se {se[0]:.3f} t v zero {t[0]:+.2f}"
BG = pd.read_pickle(f"{CACHE}/grid_BTC.pkl").set_index("t").zone
print("Means against zero, week clusters, nine unseen coins, placement tag")
print("  all campaigns            ", m0(N)); print("  upper half               ", m0(N[N.zone_place == "range: upper half"])); print("  up-break <10d            ", m0(N[N.zone_place == "no range: broke UP <10d ago"]))
print("  up-break <10d (fill tag) ", m0(N[N.zone_fill == "no range: broke UP <10d ago"])); print("  BTC in its upper half    ", m0(N[(N.btc_zone == "range: upper half")])); print("  any range live           ", m0(N[N.zone_place.str.startswith("range")])); print("  no range live            ", m0(N[~N.zone_place.str.startswith("range")]))
f = (B.zone_fill == "range: upper half").values; b, se, t = cluster_diff(B.r.values, f, B.week.values); print(f"\nBTC discovery: upper half {B.r[f].mean():+.3f} (n {f.sum()}) v rest {B.r[~f].mean():+.3f}: diff {b:+.3f}, week-clustered t {t:+.2f}; flagged mean v zero: {m0(B[f])}")
print("\n'Fall into the bid over the prior 4 hours' (placement), cut fixed on the FIRST half only (lowest 12.7% of first-half campaigns), applied to the second half:")
for col, lab in (("fall4_place", "fall prior 4h"), ("rv24", "realised vol 24h"), ("atrp", "14-day ATR %")):
    q = N[col][N.t < h].quantile(0.127); a = N[(N.t >= h) & (N[col] <= q)]; r_ = N[(N.t >= h) & (N[col] > q)]; b1 = N[(N.t < h) & (N[col] <= q)]
    print(f"  {lab:18s} cut {q:.4f}: first half n {len(b1)} {b1.r.mean():+.3f} | second half n {len(a)} {a.r.mean():+.3f} total {a.r.sum():+.1f} v rest {r_.r.mean():+.3f} | coins lower in 2nd half {sum(1 for c in ALTS if a.r[a.coin == c].mean() < r_.r[r_.coin == c].mean())}/9")
