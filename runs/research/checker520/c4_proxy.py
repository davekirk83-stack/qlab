# Check 4: is 'upper half of a live range' a proxy for something simpler? Placement-time tag and placement-time measures. Nine unseen coins.
import sys; sys.path.insert(0, "runs/research/checker520")
from lib import *
T = pd.read_pickle(f"{CACHE}/camp.pkl"); N = T[T.coin != "BTC"].reset_index(drop=True); h = N.t.median()
N["tagU"] = (N.zone_place == "range: upper half").astype(float); N["tagB"] = (N.zone_place == "no range: broke UP <10d ago").astype(float); N["live"] = N.zone_place.str.startswith("range").astype(float)
N["deep"] = (N.d_hi20 <= -0.15).astype(float)            # roughly the book's 'deep flush' entry branch (first rung 15%+ under the 20-day high)
N["btc_upper"] = (N.btc_zone == "range: upper half").astype(float); N["btc_live"] = N.btc_zone.astype(str).str.startswith("range").astype(float)
F = ["d_hi20", "ema_up", "sma_up", "fall4_place", "rv24", "atrp", "ret20", "gap", "btc_ema_up", "btc_ret20", "btc_upper"]
LAB = dict(d_hi20="first rung v 20-day high", ema_up="daily EMA50 > EMA200", sma_up="book's own up-trend flag", fall4_place="fall into the bid, prior 4h", rv24="realised vol, prior 24h", atrp="14-day ATR %",
           ret20="coin 20-day return", gap="last price above first rung", btc_ema_up="BTC EMA50 > EMA200", btc_ret20="BTC 20-day return", btc_upper="BTC itself in upper half of a range")
print("What the flagged campaigns look like (mean, flagged v rest):")
for nm, tg in (("upper half", "tagU"), ("up-break <10d", "tagB")):
    print(f"  {nm}: " + " | ".join(f"{LAB[f]} {N[f][N[tg] == 1].mean():+.3f} v {N[f][N[tg] == 0].mean():+.3f}" for f in F))
Z = N[F].copy()
for f in F:
    if Z[f].nunique() > 2: Z[f] = (Z[f] - Z[f].mean()) / Z[f].std()
ok = Z.notna().all(1).values; y = N.r.values[ok]; g = N.week.values[ok]
def reg(cols, extra=None):
    X = np.column_stack([np.ones(ok.sum())] + [N[c].values[ok] if c in ("tagU", "tagB", "live", "deep") else Z[c].values[ok] for c in cols]); b, se, t = ols_cluster(y, X, g); return b[1:], t[1:]
for tg, nm in (("tagU", "UPPER HALF"), ("tagB", "UP-BREAK <10d"), ("live", "ANY RANGE LIVE")):
    b, t = reg([tg]); print(f"\n{nm}: alone {b[0]:+.3f} (t {t[0]:+.2f}), week-clustered")
    for f in F: b, t = reg([tg, f]); print(f"   + {LAB[f]:34s} tag {b[0]:+.3f} (t {t[0]:+.2f}) | measure {b[1]:+.3f} per sd/flag (t {t[1]:+.2f})")
    b, t = reg([tg] + F); print(f"   + ALL eleven: tag {b[0]:+.3f} (t {t[0]:+.2f}); measures with |t| > 1.5: " + (", ".join(f"{LAB[f]} {bb:+.3f} (t {tt:+.2f})" for f, bb, tt in zip(F, b[1:], t[1:]) if abs(tt) > 1.5) or "none"))
b, t = reg(["tagU", "tagB"] + F); print(f"\nBoth tags + all: upper half {b[0]:+.3f} (t {t[0]:+.2f}), up-break {b[1]:+.3f} (t {t[1]:+.2f})")
b, t = reg(["tagU", "tagB"]); print(f"Both tags only: upper half {b[0]:+.3f} (t {t[0]:+.2f}), up-break {b[1]:+.3f} (t {t[1]:+.2f})")
print("\nThe book's two entry branches (deep flush 15%+ under the 20-day high / up-trend):")
for lab, m in (("deep flush", N.deep == 1), ("up-trend branch", N.deep == 0)):
    g_ = N[m]; print(f"  {lab:16s} n {len(g_):4d} mean {g_.r.mean():+.3f} | upper half n {int(g_.tagU.sum()):3d} {g_.r[g_.tagU == 1].mean():+.3f} v rest {g_.r[g_.tagU == 0].mean():+.3f} | up-break n {int(g_.tagB.sum()):3d} {g_.r[g_.tagB == 1].mean():+.3f} v rest {g_.r[g_.tagB == 0].mean():+.3f} | range live {g_.r[g_.live == 1].mean():+.3f} v none {g_.r[g_.live == 0].mean():+.3f}")
print("\nSimple filters removing the same share as the tag (12.7%), from whichever tail loses more (whole-sample cut, which flatters them). Removed mean / total / halves:")
sh = N.tagU.mean(); a = N[N.tagU == 1]; print(f"  {'upper half tag':36s} n {len(a):4d} {a.r.mean():+.3f} / {a.r.sum():+6.1f} / {a.r[a.t < h].mean():+.3f} {a.r[a.t >= h].mean():+.3f}")
for f in F:
    if N[f].nunique() <= 2:
        for v in (0, 1): a = N[N[f] == v]; print(f"  {LAB[f] + ' = ' + str(v):36s} n {len(a):4d} {a.r.mean():+.3f} / {a.r.sum():+6.1f} / {a.r[a.t < h].mean():+.3f} {a.r[a.t >= h].mean():+.3f} | share also upper-half {a.tagU.mean():.0%}")
        continue
    lo = N[N[f] <= N[f].quantile(sh)]; hi = N[N[f] >= N[f].quantile(1 - sh)]; a, side = (lo, "low") if lo.r.mean() < hi.r.mean() else (hi, "high")
    print(f"  {LAB[f] + ' (' + side + ')':36s} n {len(a):4d} {a.r.mean():+.3f} / {a.r.sum():+6.1f} / {a.r[a.t < h].mean():+.3f} {a.r[a.t >= h].mean():+.3f} | share also upper-half {a.tagU.mean():.0%}")
print("\nDistance of first rung under the 20-day high, bands (all campaigns | flagged upper half | not):")
for lab, g_ in N.groupby(pd.cut(N.d_hi20, [-1, -.25, -.15, -.10, -.06, -.03, 1])): print(f"  {str(lab):16s} n {len(g_):4d} {g_.r.mean():+.3f} | upper n {int(g_.tagU.sum()):3d} {g_.r[g_.tagU == 1].mean():+.3f} | not {g_.r[g_.tagU == 0].mean():+.3f}")
print("\nBTC state at the slot (alts' campaigns): " + " | ".join(f"{z} n{len(g_)} {g_.r.mean():+.3f}" for z, g_ in N.groupby("btc_zone")))
