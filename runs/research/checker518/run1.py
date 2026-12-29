import sys, numpy as np, pandas as pd, warnings; warnings.filterwarnings("ignore")
from common import *
EARLY = pd.to_datetime(["2016-11-25","2017-07-03","2017-11-24","2018-07-03","2018-11-23","2018-12-24","2019-07-03","2019-11-29","2019-12-24","2020-11-27","2020-12-24",
 "2021-11-26","2022-11-25","2023-07-03","2023-11-24","2024-07-03","2024-11-29","2024-12-24","2025-07-03","2025-11-28","2025-12-24","2026-11-27"])
d = load_alpaca("QQQ")
M = matrices(d, "America/New_York", (9, 30), pre=30, n=390, early=EARLY)
print("days in matrix", len(M["days"]), M["days"][0].date(), M["days"][-1].date())
# data checks
sess = M["C"][:, 30:]; cnt = (~np.isnan(sess)).sum(1)
print("session bars per day: min %d, days<380: %d, days with a missing 09:30-09:35 bar: %d" % (cnt.min(), (cnt < 380).sum(), np.isnan(M["C"][:, 30:36]).any(1).sum()))
hv = np.nansum(M["V"][:, 30 + 205:30 + 210], 1) / np.nansum(M["V"][:, 30 + 215:30 + 240], 1)
chk = pd.Series(hv, index=M["days"]); print("half-day check (vol 12:55-13:00 / 13:05-13:30) on listed days median %.1f v other days %.2f; unlisted days with ratio>5: %s" % (chk[chk.index.isin(EARLY)].median(), chk[~chk.index.isin(EARLY)].median(), [str(x.date()) for x in chk[(chk > 5) & ~chk.index.isin(EARLY)].index]))
# DST check: volume in the 09:30 NY minute v 09:29 across the year
v930 = pd.Series(M["V"][:, 30], index=M["days"]); v929 = pd.Series(M["V"][:, 29], index=M["days"]); r = (v930 / v929)
print("DST check: median vol(09:30)/vol(09:29) by month:", {m: round(float(x), 0) for m, x in r.groupby(r.index.month).median().items()})
G = trade(M)
T = cost_bp(G, 0.87)
# features
pc_last = pd.Series(np.where(True, np.nan, 0.0), index=M["days"])
lastc = []
for i in range(len(M["days"])):
    row = M["C"][i, 30:30 + M["nsess"][i]]; ok = ~np.isnan(row); lastc.append(row[ok][-1] if ok.any() else np.nan)
lastc = pd.Series(lastc, index=M["days"]); pc = lastc.shift(1)
T["pc"] = pc.reindex(T.index); T["gap"] = (T.o / T.pc - 1) * 1e4; T["gapwith"] = (np.sign(T.gap) == T.sd).astype(float)
T["rr"] = T.rng / T.rng.shift(1).rolling(14).mean(); T["vr"] = T.vol / T.vol.shift(1).rolling(14).mean()
T["cpos"] = T.sd * (T.c / T.pc - 1) * 1e4            # candle close v yesterday's close, in the trade's direction
T["bodybp"] = (T.c - T.o).abs() / T.o * 1e4; T["bodyz"] = (T.c - T.o).abs() / T.rng.shift(1).rolling(14).mean()
v = pd.read_csv(ROOT + "data_macro/VIXCLS.csv", index_col=0, parse_dates=True).iloc[:, 0]; v = pd.to_numeric(v, errors="coerce").dropna(); T["vix"] = v.shift(1).reindex(T.index, method="ffill")
T["dayret"] = (lastc.reindex(T.index) / T.pc - 1) * 1e4
# placebo candles
for nm, k in (("b_pre", -5), ("b_0935", 5), ("b_1000", 30), ("b_1100", 90)):
    cd = candle(M, k); T[nm] = ((cd.c - cd.o).abs() / (cd.h - cd.l)).reindex(T.index)
T["b_yday"] = T.body.shift(1); T["b_tom"] = T.body.shift(-1)
T.to_pickle("/tmp/ck518_qqq.pkl")
P1 = T.index < "2023"
def ln(g):
    a = g[g.index < "2023"]; b = g[g.index >= "2023"]
    return f"{len(g):5d} | {g.R.mean():+.3f}R {g.bp.mean():+6.2f}bp won {(g.R > 0).mean():3.0%} | 2016-22 {a.R.mean():+.3f}R {a.bp.mean():+6.2f}bp (n {len(a)}) | 2023-26 {b.R.mean():+.3f}R {b.bp.mean():+6.2f}bp (n {len(b)}) | monthly t {mt(g.bp):+.1f}"
print("\n=== CHECK 1: QQQ reproduction (own code, half days exit 12:59, cost 0.87bp a side) ===")
N = T[T.body >= 0.05]
print("all trades (c != o)             ", ln(T)); print("non-doji (body >= 5%)           ", ln(N))
print("  as owner's map (drop first 14) ", ln(N[N.rr.notna()]))
print("  avg risk %.1fbp, cost %.3fR; stopped %.0f%%; half days in sample %d" % (N.riskbp.mean(), (2 * 0.87 / N.riskbp).mean(), (N.how == "stop").mean() * 100, N.half.sum()))
print("  by year sum R:", ", ".join(f"{y}:{x:+.0f}" for y, x in N.R.groupby(N.index.year).sum().items()))
for lab, m in (("body 5-30% (skipped)", (N.body < 0.3)), ("30-60%", (N.body >= 0.3) & (N.body < 0.6)), ("60-85%", (N.body >= 0.6) & (N.body <= 0.85)), (">85%", N.body > 0.85), ("TAKE30", N.body >= 0.3), ("TAKE60", N.body >= 0.6)):
    print(f"  {lab:28s}", ln(N[m]))
tk = N[N.body >= 0.3]; print("  TAKE30 sum %.1f%%, years up %d/%d" % (tk.bp.sum() / 100, (tk.bp.groupby(tk.index.year).sum() > 0).sum(), tk.index.year.nunique()))
# compare with owner's csv day by day
ow = pd.read_csv(ROOT + "runs/research/maps/orb_days.csv", index_col=0, parse_dates=True)
j = N.join(ow[["R", "bp", "body", "sd"]], rsuffix="_o", how="inner")
print("  v owner's csv: common days %d (mine %d, owner %d); corr R %.4f; |R diff|>0.01 on %d days (of which half days %d); body max diff %.4f; sd mismatches %d" % (len(j), len(N), len(ow), j.R.corr(j.R_o), ((j.R - j.R_o).abs() > 0.01).sum(), (((j.R - j.R_o).abs() > 0.01) & j.half).sum(), (j.body - j.body_o).abs().max(), (j.sd != j.sd_o).sum()))
# variants of fill logic
for lab, kw in (("strict stop (trade through, not touch)", dict(strict=True)),):
    V = cost_bp(trade(M, **kw), 0.87); V = V[V.body >= 0.05]
    print(f"  variant {lab}: all {V.R.mean():+.3f}R {V.bp.mean():+.2f}bp | <30% {V[V.body < .3].R.mean():+.3f}R {V[V.body < .3].bp.mean():+.2f}bp | TAKE30 {V[V.body >= .3].R.mean():+.3f}R {V[V.body >= .3].bp.mean():+.2f}bp")
# extra stop slippage 1bp on stopped trades
S = N.copy(); S["bp2"] = S.bp - np.where(S.how == "stop", 1.0, 0); print("  with 1bp extra slippage on every stop: all %+.2fbp, TAKE30 %+.2fbp, skipped %+.2fbp" % (S.bp2.mean(), S[S.body >= .3].bp2.mean(), S[S.body < .3].bp2.mean()))
print("  no-stop version (hold candle direction 09:35 to close, after cost): all %+.2fbp | <30%% %+.2fbp | 30-60 %+.2fbp | 60-85 %+.2fbp | >85 %+.2fbp" % tuple((g.hold / g.e * 1e4 - 1.74).mean() for g in (N, N[N.body < .3], N[(N.body >= .3) & (N.body < .6)], N[(N.body >= .6) & (N.body <= .85)], N[N.body > .85])))

print("\n=== CHECK 3a: deciles of body (non-doji days), by period ===")
N["dec"] = pd.qcut(N.body, 10, labels=False)
edges = N.groupby("dec").body.agg(["min", "max"])
from itertools import product
print(" dec  body range     n  | all R     bp   | 2016-22 R   bp   | 2023-26 R   bp   | hold-no-stop bp")
for q in range(10):
    g = N[N.dec == q]; a = g[g.index < "2023"]; b = g[g.index >= "2023"]
    print(f"  {q}  {edges.loc[q,'min']:.2f}-{edges.loc[q,'max']:.2f} {len(g):5d} | {g.R.mean():+.3f} {g.bp.mean():+6.2f} | {a.R.mean():+.3f} {a.bp.mean():+6.2f} | {b.R.mean():+.3f} {b.bp.mean():+6.2f} | {(g.hold / g.e * 1e4).mean():+6.2f}")
def spear(x, y): return pd.Series(x).rank().corr(pd.Series(y).rank())
for lab, g in (("all", N), ("2016-22", N[N.index < "2023"]), ("2023-26", N[N.index >= "2023"])):
    dm = g.groupby("dec")[["R", "bp"]].mean()
    r1 = spear(g.body.values, g.R.values); r2 = spear(g.body.values, g.bp.values); n = len(g)
    print(f"  {lab}: decile-mean rank corr with decile R {spear(dm.index, dm.R):+.2f}, bp {spear(dm.index, dm.bp):+.2f}; day-level Spearman body v R {r1:+.3f} (t {r1 * (n - 2) ** .5 / (1 - r1 * r1) ** .5:+.1f}), body v bp {r2:+.3f} (t {r2 * (n - 2) ** .5 / (1 - r2 * r2) ** .5:+.1f})")

print("\n=== CHECK 3b: TAKE30 minus skipped ===")
rng = np.random.default_rng(1)
def boot(g, col, thr=0.3, B=4000):
    mo = g.index.to_period("M"); grp = [x for _, x in g.groupby(mo)]; out = []
    for _ in range(B):
        s = pd.concat([grp[i] for i in rng.integers(0, len(grp), len(grp))]); a = s[s.body >= thr][col]; b = s[s.body < thr][col]
        out.append(a.mean() - b.mean())
    out = np.array(out); return np.percentile(out, [2.5, 97.5]), (out <= 0).mean()
for lab, g in (("all", N), ("2016-22", N[N.index < "2023"]), ("2023-26", N[N.index >= "2023"])):
    for col in ("R", "bp"):
        dif, t = welch(g[g.body >= .3][col], g[g.body < .3][col]); ci, p = boot(g, col, B=1500)
        print(f"  {lab:8s} {col:2s}: taken-skipped {dif:+.3f}, Welch t {t:+.2f}; month-bootstrap 95% CI [{ci[0]:+.3f}, {ci[1]:+.3f}], one-sided p {p:.3f}")
# TAKE30 itself v zero
for lab, g in (("TAKE30 all", tk), ("TAKE30 2016-22", tk[tk.index < "2023"]), ("TAKE30 2023-26", tk[tk.index >= "2023"]), ("unfiltered all", N), ("unfiltered 2023-26", N[N.index >= "2023"])):
    print(f"  {lab:20s} mean {g.bp.mean():+.2f}bp, daily t {g.bp.mean() / g.bp.std() * len(g) ** .5:+.2f}, R mean {g.R.mean():+.3f} t {g.R.mean() / g.R.std() * len(g) ** .5:+.2f}, monthly t {mt(g.bp):+.2f}")

print("\n=== CHECK 3c: multiple comparisons (permutation of results against the nine features' buckets) ===")
F = N[N.rr.notna() & N.vix.notna()].copy(); F["ag"] = F.gap.abs(); pcl = lastc.shift(1); F["up50"] = (pcl > lastc.shift(1).rolling(50).mean()).reindex(F.index).astype(float)
inf = np.inf; masks = {}
def addcut(col, edges):
    b = pd.cut(F[col], edges, labels=False)
    for q in sorted(b.dropna().unique()): masks[f"{col}#{int(q)}"] = (b == q).values
addcut("rr", [-inf, .6, .9, 1.3, 2, inf]); addcut("body", [-inf, .3, .6, .85, inf]); addcut("ag", [-inf, 15, 40, 80, inf]); addcut("vr", [-inf, .7, 1, 1.5, inf]); addcut("vix", [-inf, 14, 18, 24, inf])
masks["gapwith"] = (F.gapwith == 1).values; masks["up_long"] = ((F.up50 == 1) & (F.sd > 0)).values; masks["up_short"] = ((F.up50 == 1) & (F.sd < 0)).values; masks["dn_long"] = ((F.up50 == 0) & (F.sd > 0)).values; masks["dn_short"] = ((F.up50 == 0) & (F.sd < 0)).values
for dw in range(5): masks[f"dow{dw}"] = np.asarray(F.index.dayofweek == dw)
Mk = np.array(list(masks.values())).astype(float); names = list(masks); p1 = (F.index < "2023").astype(float)
def stats(y):
    n1 = Mk.sum(1); n0 = len(y) - n1; s1 = Mk @ y; m1 = s1 / n1; m0 = (y.sum() - s1) / n0
    q1 = Mk @ (y * y); v1 = q1 / n1 - m1 ** 2; v0 = ((y * y).sum() - q1) / n0 - m0 ** 2
    t = (m1 - m0) / np.sqrt(v1 / n1 + v0 / n0)
    # both-period consistency: sign of bucket-minus-rest equal in both periods
    out = []
    for pm in (p1, 1 - p1):
        a = Mk * pm; na = a.sum(1); nb = pm.sum() - na; sa = a @ y; out.append(sa / na - ((y * pm).sum() - sa) / nb)
    return t, np.sign(out[0]) == np.sign(out[1])
for col in ("R", "bp"):
    y = F[col].values; t, cons = stats(y); order = np.argsort(-np.abs(t))
    print(f"  {col}: {len(names)} buckets. largest |t| bucket-v-rest: " + ", ".join(f"{names[i]} {t[i]:+.2f}{'*' if cons[i] else ''}" for i in order[:6]) + "   (* = same sign both periods)")
    mx = []; mxc = []
    for _ in range(3000):
        yp = rng.permutation(y); tp, cp = stats(yp); mx.append(np.abs(tp).max()); mxc.append(np.abs(tp[cp]).max() if cp.any() else 0)
    mx = np.array(mx); mxc = np.array(mxc)
    for nm in ("body#0", "body#3"):
        i = names.index(nm); print(f"     {nm}: t {t[i]:+.2f}; family-wise p (max |t| over all buckets under shuffling) {(mx >= abs(t[i])).mean():.3f}; requiring same sign in both periods {(mxc >= abs(t[i])).mean():.3f}; Bonferroni x{len(names)} of normal p: {min(1, len(names) * 2 * (1 - 0.5 * (1 + __import__('math').erf(abs(t[i]) / 2 ** .5)))):.3f}")
# trend test on the continuous feature (one test per feature: Spearman), max over continuous features
for col in ("R", "bp"):
    y = F[col].values; feats = ["rr", "body", "ag", "vr", "vix", "gapwith", "up50"]
    X = np.column_stack([F[f].rank().values for f in feats]); X = (X - X.mean(0)) / X.std(0)
    def rs(y): yr = (y - y.mean()) / y.std(); return X.T @ yr / len(yr)
    r0 = rs(y); mxs = np.array([np.abs(rs(rng.permutation(y))).max() for _ in range(3000)])
    print(f"  {col}: correlation of result (raw) with each feature (ranked): " + ", ".join(f"{f} {r:+.3f}" for f, r in zip(feats, r0)) + f" | family-wise p for body {(mxs >= abs(r0[1])).mean():.4f}")

print("\n=== CHECK 3d: placebo - body of a different candle used to filter the SAME 09:35 trade (>=30% taken v <30% skipped) ===")
for nm, lab in (("body", "the real one: 09:30-09:35 today"), ("b_pre", "09:25-09:30 pre-market candle"), ("b_yday", "yesterday's first candle"), ("b_tom", "tomorrow's first candle"), ("b_0935", "09:35-09:40 (inside the trade)"), ("b_1000", "10:00-10:05 (inside the trade)"), ("b_1100", "11:00-11:05 (inside the trade)")):
    g = N[N[nm].notna()]; a = g[g[nm] >= .3]; b = g[g[nm] < .3]; dR, tR = welch(a.R, b.R); db, tb = welch(a.bp, b.bp)
    r1 = spear(g[nm].values, g.R.values)
    print(f"  {lab:34s} taken {len(a):5d} {a.R.mean():+.3f}R {a.bp.mean():+6.2f}bp | skipped {len(b):4d} {b.R.mean():+.3f}R {b.bp.mean():+6.2f}bp | diff R {dR:+.3f} (t {tR:+.2f}) bp {db:+.2f} (t {tb:+.2f}) | Spearman v R {r1:+.3f}")
print("  The same trade launched from other candles, own body split (after cost; exit at close):")
for k, lab in ((5, "09:35-09:40"), (15, "09:45-09:50"), (30, "10:00-10:05"), (60, "10:30-10:35"), (120, "11:30-11:35"), (240, "13:30-13:35")):
    V = cost_bp(trade(M, k=k), 0.87); V = V[V.body >= 0.05]; a = V[V.body >= .3]; b = V[V.body < .3]; dR, tR = welch(a.R, b.R); db, tb = welch(a.bp, b.bp)
    print(f"    candle {lab}: all {V.R.mean():+.3f}R {V.bp.mean():+.2f}bp | taken {a.R.mean():+.3f}R {a.bp.mean():+.2f}bp | skipped {b.R.mean():+.3f}R {b.bp.mean():+.2f}bp | diff R {dR:+.3f} (t {tR:+.2f}), bp {db:+.2f} (t {tb:+.2f}) | >85%: {V[V.body > .85].bp.mean():+.2f}bp")

print("\n=== CHECK 3e: threshold sensitivity (take body >= x; non-doji days) ===")
for x in (0.10, 0.20, 0.25, 0.30, 0.35, 0.40, 0.50, 0.60, 0.70):
    a = N[N.body >= x]; b = N[N.body < x]; a2 = a[a.index >= "2023"]; b2 = b[b.index >= "2023"]; a1 = a[a.index < "2023"]; b1 = b[b.index < "2023"]
    print(f"  >= {x:.2f}: taken {len(a):4d} {a.R.mean():+.3f}R {a.bp.mean():+5.2f}bp sum {a.bp.sum() / 100:+5.1f}% mt {mt(a.bp):+.1f} | skipped {len(b):4d} {b.R.mean():+.3f}R {b.bp.mean():+5.2f}bp | 2016-22 taken {a1.bp.mean():+5.2f} skip {b1.bp.mean():+5.2f} | 2023-26 taken {a2.bp.mean():+5.2f} skip {b2.bp.mean():+5.2f}")

print("\n=== CHECK 3f: doji threshold and the published 10R target ===")
for dz in (0.0, 0.05, 0.10, 0.15):
    g = T[T.body >= dz]; a = g[g.body >= .3]; b = g[g.body < .3]; print(f"  doji < {dz:.2f}: all {len(g)} {g.R.mean():+.3f}R {g.bp.mean():+.2f}bp | skipped (doji..30%) {len(b)} {b.R.mean():+.3f}R {b.bp.mean():+.2f}bp | 2023-26 skipped {b[b.index >= '2023'].bp.mean():+.2f}bp")
G10 = cost_bp(trade(M, target_R=10), 0.87); V = G10[G10.body >= 0.05]; a = V[V.body >= .3]; b = V[V.body < .3]; dR, tR = welch(a.R, b.R); db, tb = welch(a.bp, b.bp)
print(f"  with 10R target: targets hit {(V.how == 'target').sum()} of {len(V)}; all {V.R.mean():+.3f}R {V.bp.mean():+.2f}bp | TAKE30 {a.R.mean():+.3f}R {a.bp.mean():+.2f}bp (2023-26 {a[a.index >= '2023'].bp.mean():+.2f}) | skipped {b.R.mean():+.3f}R {b.bp.mean():+.2f}bp (2023-26 {b[b.index >= '2023'].bp.mean():+.2f}) | diff R {dR:+.3f} t {tR:+.2f}; bp {db:+.2f} t {tb:+.2f}")
print("  costs: gross (no cost) all %+.2fbp, TAKE30 %+.2fbp, skipped %+.2fbp; at 2x cost TAKE30 %+.2fbp (2023-26 %+.2fbp)" % ((N.bp + 1.74).mean(), (tk.bp + 1.74).mean(), (N[N.body < .3].bp + 1.74).mean(), (tk.bp - 1.74).mean(), (tk[tk.index >= "2023"].bp - 1.74).mean()))
print("  by year TAKE30 bp sum / skipped bp sum: " + ", ".join(f"{y}: {tk[tk.index.year == y].bp.sum():+.0f}/{N[(N.body < .3) & (N.index.year == y)].bp.sum():+.0f}" for y in sorted(set(N.index.year))))
print("  long v short: TAKE30 long %+.2fbp (n %d), short %+.2fbp (n %d); skipped long %+.2fbp, short %+.2fbp" % (tk[tk.sd > 0].bp.mean(), (tk.sd > 0).sum(), tk[tk.sd < 0].bp.mean(), (tk.sd < 0).sum(), N[(N.body < .3) & (N.sd > 0)].bp.mean(), N[(N.body < .3) & (N.sd < 0)].bp.mean()))
