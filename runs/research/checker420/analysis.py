import numpy as np, pandas as pd
pd.set_option("display.width", 250); pd.set_option("display.max_rows", 200)
rng = np.random.default_rng(420)
def load(p):
    T = pd.read_csv(p); T["t"] = pd.to_datetime(T.t, utc=True); T["h"] = T.t.dt.hour; T["lh"] = T.t.dt.tz_convert("Europe/London").dt.hour
    T["nh"] = T.t.dt.tz_convert("America/New_York").dt.hour; T["yr"] = T.t.dt.year; T["half"] = T.yr.astype(str) + "H" + ((T.t.dt.month > 6) + 1).astype(str); return T
A = load("runs/research/coil_gov_control_2024.csv"); B = load("runs/research/coil_gov_control_2020.csv")
def sess(h): return np.where(h < 7, "1 Asia 00-07", np.where(h < 13, "2 Europe 07-13", np.where(h < 21, "3 US 13-21", "4 late 21-24")))
def tstat(T, mask):
    """per-trade mean of masked trades, SE clustered by day"""
    X = T[mask]; n = len(X); m = X.ig.mean(); g = X.groupby("day").ig.agg(["sum", "count"]); G = len(g)
    se = np.sqrt(((g["sum"] - m * g["count"]) ** 2).sum() * G / (G - 1)) / n; return n, X.ig.sum(), m, m / se
print("=== 1. SESSION TABLES ===")
for nm, T in (("2024-26", A), ("2020-23", B)):
    T["s"] = sess(T.h); print(nm, "total n", len(T), "ig %.0f" % T.ig.sum(), "mean %.2f" % T.ig.mean(), "win%% %.1f" % (100 * (T.ig > 0).mean()))
    print(T.groupby("s").ig.agg(["count", "sum", "mean"]).round(2).to_string()); print(T.pivot_table(index="s", columns="yr", values="ig", aggfunc="sum").round(0).to_string()); print()
Lv = pd.read_csv("runs/ig_live/coil_trades.csv"); Lv["t"] = pd.to_datetime(Lv.opened, utc=True); Lv["h"] = Lv.t.dt.hour; Lv["s"] = sess(Lv.h)
print("LIVE n", len(Lv), "pts %.1f" % Lv.pts.sum(), "winners", (Lv.pts > 0).sum(), "avg win %.1f" % Lv.pts[Lv.pts > 0].mean(), "avg loss %.1f" % Lv.pts[Lv.pts < 0].mean(), "mean abs slip %.2f mean slip %.2f" % (Lv.entry_slip.abs().mean(), Lv.entry_slip.mean()))
print(Lv.groupby("s").pts.agg(["count", "sum", "mean"]).round(1).to_string()); print(Lv.groupby("h").pts.agg(["count", "sum"]).round(1).T.to_string())
print("\n=== 2. HOUR BY HOUR (UTC) ===")
hh = pd.concat({n: T.groupby("h").ig.agg(["count", "sum", "mean"]) for n, T in (("24-26", A), ("20-23", B))}, axis=1).round(1); print(hh.to_string())
print("corr of hourly means across periods: %.2f ; hourly sums: %.2f" % (np.corrcoef(hh[("24-26", "mean")], hh[("20-23", "mean")])[0, 1], np.corrcoef(hh[("24-26", "sum")], hh[("20-23", "sum")])[0, 1]))
print("\nLondon-hour:"); print(pd.concat({n: T.groupby("lh").ig.agg(["count", "sum", "mean"]) for n, T in (("24-26", A), ("20-23", B))}, axis=1).round(1).to_string())
print("\nNew-York-hour:"); print(pd.concat({n: T.groupby("nh").ig.agg(["count", "sum", "mean"]) for n, T in (("24-26", A), ("20-23", B))}, axis=1).round(1).to_string())
print("\n--- windows: n, sum, mean, t (day-clustered) ; and t of (window mean - rest mean) ---")
def diff_t(T, mask):
    m1 = T[mask].ig.mean(); m0 = T[~mask].ig.mean(); z = np.where(mask, (T.ig - m1) / mask.sum(), -(T.ig - m0) / (~mask).sum()); g = pd.Series(z).groupby(T.day.values).sum(); return (m1 - m0), (m1 - m0) / np.sqrt((g ** 2).sum())
W = [("UTC 07-13", "h", 7, 13), ("UTC 06-12", "h", 6, 12), ("UTC 07-12", "h", 7, 12), ("UTC 08-13", "h", 8, 13), ("UTC 07-14", "h", 7, 14), ("UTC 07-10", "h", 7, 10), ("UTC 10-13", "h", 10, 13), ("LON 07-13", "lh", 7, 13), ("LON 08-13", "lh", 8, 13), ("LON 08-14", "lh", 8, 14), ("LON 07-12", "lh", 7, 12), ("UTC 00-07", "h", 0, 7), ("UTC 13-21", "h", 13, 21)]
for nm, c, a, b in W:
    r = []
    for T in (A, B):
        mk = ((T[c] >= a) & (T[c] < b)).values; n, s, m, t = tstat(T, mk); d, dt = diff_t(T, mk); r.append(f"n {n:4d} sum {s:+7.0f} mean {m:+5.2f} t {t:+5.2f} | vs rest {d:+5.2f} t {dt:+5.2f}")
    print(f"{nm:10s} 2024-26: {r[0]}   ||  2020-23: {r[1]}")
print("\n--- 07-13 UTC per year / half-year ---")
AB = pd.concat([B, A]); E = AB[(AB.h >= 7) & (AB.h < 13)]; R = AB[~((AB.h >= 7) & (AB.h < 13))]
print(pd.concat({"win n": E.groupby("yr").ig.count(), "win sum": E.groupby("yr").ig.sum().round(0), "win mean": E.groupby("yr").ig.mean().round(2), "rest sum": R.groupby("yr").ig.sum().round(0), "rest mean": R.groupby("yr").ig.mean().round(2)}, axis=1).to_string())
hy = pd.concat({"win n": E.groupby("half").ig.count(), "win sum": E.groupby("half").ig.sum().round(0), "win mean": E.groupby("half").ig.mean().round(2), "rest mean": R.groupby("half").ig.mean().round(2)}, axis=1); print(hy.to_string())
print("half-years window negative: %d of %d ; window mean below rest mean: %d of %d" % ((hy["win sum"] < 0).sum(), len(hy), (hy["win mean"] < hy["rest mean"]).sum(), len(hy)))
EL = AB[(AB.lh >= 7) & (AB.lh < 13)]; print("London 07-13 per year:", EL.groupby("yr").ig.sum().round(0).to_dict())
print("summer vs winter (BST = london hour != utc hour), UTC 07-13:"); AB["bst"] = AB.lh != AB.h; print(AB[(AB.h >= 7) & (AB.h < 13)].groupby(["bst", "h"]).ig.agg(["count", "sum", "mean"]).round(1).to_string())
print("\n--- exits by session (share of trades, mean) ---")
for nm, T in (("2024-26", A), ("2020-23", B)):
    print(nm); print(T.groupby(["s", "how"]).ig.agg(["count", "mean"]).round(1).unstack(0).to_string()); print("win% by session:", (T.ig > 0).groupby(T.s).mean().round(3).to_dict()); print("side by session sum:", T.groupby(["s", "side"]).ig.sum().round(0).to_dict())
print("\n=== 3. MULTIPLE COMPARISONS ===")
sa = A.groupby("s").ig.mean(); sb = B.groupby("s").ig.mean(); print("session means 24-26:", sa.round(2).to_dict(), "\nsession means 20-23:", sb.round(2).to_dict()); print("under no effect P(worst of 4 in A is worst in B) = 0.25 (by mean); by sum depends on counts")
def perm(T, mask_col="s", N=5000):
    """shuffle ig among trades within the same trading day; statistic: window sum, window-rest mean diff, is-window-worst-session-by-mean"""
    ig = T.ig.values.copy(); days = T.day.values; idx = np.arange(len(T)); order = np.argsort(days, kind="stable"); bounds = np.flatnonzero(np.r_[True, days[order][1:] != days[order][:-1], True])
    mk = (T.s == "2 Europe 07-13").values; S = pd.Categorical(T.s).codes; obs_sum = ig[mk].sum(); obs_d = ig[mk].mean() - ig[~mk].mean(); cs = 0; cd = 0; cw = 0
    for _ in range(N):
        p = ig.copy()
        for a, b in zip(bounds[:-1], bounds[1:]):
            ix = order[a:b]; p[ix] = ig[rng.permutation(ix)]
        cs += p[mk].sum() <= obs_sum; cd += (p[mk].mean() - p[~mk].mean()) <= obs_d; m = np.bincount(S, p) / np.bincount(S); cw += m.argmin() == 1
    return obs_sum, obs_d, cs / N, cd / N, cw / N
for nm, T in (("2024-26 (selected on - biased)", A), ("2020-23 (holdout, one pre-specified window)", B)):
    o, d, ps, pd_, pw = perm(T); print(f"{nm}: window sum {o:+.0f}, mean minus rest {d:+.2f}; within-day shuffle p(sum<=obs) {ps:.4f}, p(diff<=obs) {pd_:.4f}, P(window is worst-mean session under shuffle) {pw:.3f}")
# all 24 six-hour windows by removal: rank of 07-13
print("\nall 6h windows (start hour UTC): sum of ig in window, both periods"); rows = []
for s0 in range(24):
    hs = [(s0 + k) % 24 for k in range(6)]; rows.append((s0, A[A.h.isin(hs)].ig.sum(), A[A.h.isin(hs)].ig.mean(), B[B.h.isin(hs)].ig.sum(), B[B.h.isin(hs)].ig.mean()))
print(pd.DataFrame(rows, columns=["start", "A sum", "A mean", "B sum", "B mean"]).round(1).to_string(index=False))
print("\n=== 6. LIVE RECORD vs BACKTEST (2024-26 list) ===")
x = A.ig.values; n = len(Lv); tot = Lv.pts.sum(); roll = np.convolve(x, np.ones(n), "valid"); print("rolling %d consecutive backtest trades: P(sum <= %.1f) = %.4f (%d of %d); median %.0f, 5th pct %.0f, min %.0f" % (n, tot, (roll <= tot).mean(), (roll <= tot).sum(), len(roll), np.median(roll), np.percentile(roll, 5), roll.min()))
bs = rng.choice(x, (200000, n)).sum(1); print("iid bootstrap P = %.4f" % (bs <= tot).mean())
# calendar version: 5 consecutive trading days
d = A.groupby("day").ig.sum(); dn = A.groupby("day").ig.count(); r5 = d.rolling(5).sum().dropna(); print("5 consecutive trading days: P(sum <= %.1f) = %.4f ; mean trades per 5 days %.1f" % (tot, (r5 <= tot).mean(), dn.rolling(5).sum().mean()))
r6 = d.rolling(6).sum().dropna(); print("6 trading days: P = %.4f" % (r6 <= tot).mean())
print("backtest win%% %.1f, avg win %.1f, avg loss %.1f, share full stop %.1f%% ; live win%% %.1f" % (100 * (x > 0).mean(), x[x > 0].mean(), x[x <= 0].mean(), 100 * (A.how == "stop").mean(), 100 * (Lv.pts > 0).mean()))
from math import comb
p = (x > 0).mean(); print("binomial P(<=10 winners of 23 | p=%.3f) = %.3f" % (p, sum(comb(23, k) * p**k * (1 - p)**(23 - k) for k in range(11))))
print("backtest avg winner %.1f vs live avg winner %.1f ; backtest winners distribution pcts 25/50/75/90: %s" % (x[x > 0].mean(), Lv.pts[Lv.pts > 0].mean(), np.percentile(x[x > 0], [25, 50, 75, 90]).round(0)))
# live Europe 7 trades
e = A[(A.h >= 7) & (A.h < 13)].ig.values; print("7 Europe trades <= -278: iid bootstrap from 24-26 Europe trades P = %.3f ; from all 24-26 trades P = %.3f" % ((rng.choice(e, (200000, 7)).sum(1) <= -278).mean(), (rng.choice(x, (200000, 7)).sum(1) <= -278).mean()))
print("trades per trading day backtest: %.2f ; share of days hitting 5: %.2f" % (dn.mean(), (dn >= 5).mean()))
