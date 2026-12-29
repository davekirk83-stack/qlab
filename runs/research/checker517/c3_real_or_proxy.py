# Check 3 (significance, splits, simpler proxies, placebo) and check 4 (dose-response).
import sys; sys.path.insert(0, "runs/research/checker517"); from lib import *
E = pd.read_pickle(f"{OUT}/base_trades.pkl"); rng = np.random.default_rng(5173)
E["ym"] = E.t.dt.strftime("%Y-%m"); E["yr"] = E.t.dt.year
print("=== 3a significance ===")
a, b = E[E.live].R.values, E[~E.live].R.values
se = np.sqrt(a.var(ddof=1) / len(a) + b.var(ddof=1) / len(b)); print("diff of means live - none %+.3f, Welch t %.2f (trades treated as independent)" % (a.mean() - b.mean(), (a.mean() - b.mean()) / se))
print("live mean vs zero: t %.2f ; none mean vs zero: t %.2f" % (a.mean() / (a.std(ddof=1) / np.sqrt(len(a))), b.mean() / (b.std(ddof=1) / np.sqrt(len(b)))))
def cboot(E, key, n=5000):
    g = {k: (x.R[x.live].sum(), x.live.sum(), x.R[~x.live].sum(), (~x.live).sum()) for k, x in E.groupby(key)}; M = np.array(list(g.values()), float); out = []
    for _ in range(n):
        s = M[rng.integers(0, len(M), len(M))].sum(0)
        if s[1] > 0 and s[3] > 0: out.append((s[0] / s[1] - s[2] / s[3], s[0] / s[1], s[2] / s[3]))
    return np.array(out), len(M)
for key in ("ym", ):
    o, nc = cboot(E, key); d = o[:, 0]
    print(f"cluster bootstrap by calendar month ({nc} months, all four markets together): diff 95% interval {np.percentile(d, 2.5):+.3f} to {np.percentile(d, 97.5):+.3f}; share of draws with diff >= 0: {(d >= 0).mean():.4f}; live mean 95% {np.percentile(o[:, 1], 2.5):+.3f} to {np.percentile(o[:, 1], 97.5):+.3f}; none mean 95% {np.percentile(o[:, 2], 2.5):+.3f} to {np.percentile(o[:, 2], 97.5):+.3f}")
E["q"] = E.t.dt.to_period("Q").astype(str); o, nc = cboot(E, "q"); d = o[:, 0]; print(f"cluster bootstrap by quarter ({nc}): diff 95% {np.percentile(d, 2.5):+.3f} to {np.percentile(d, 97.5):+.3f}; share >= 0: {(d >= 0).mean():.4f}")
# one-market-at-a-time view (3 US indices are near copies): collapse to month means
mm = E.groupby(["ym", "live"]).R.mean().unstack(); dm = (mm[True] - mm[False]).dropna(); print("months with both kinds of trade: %d; live worse in %d (%.0f%%); mean monthly diff %+.3f, t %.2f" % (len(dm), (dm < 0).sum(), 100 * (dm < 0).mean(), dm.mean(), dm.mean() / (dm.std(ddof=1) / np.sqrt(len(dm)))))
print("\n=== 3b splits (n, mean R): live | none ===")
def sp(lab, g): print(f"  {lab:14s} live n {g.live.sum():3d} {g[g.live].R.mean():+.3f} (sum {g[g.live].R.sum():+6.1f}) | none n {(~g.live).sum():3d} {g[~g.live].R.mean():+.3f} (sum {g[~g.live].R.sum():+6.1f}) | diff {g[g.live].R.mean() - g[~g.live].R.mean():+.3f}")
for m in MK: sp(m, E[E.mkt == m])
for y in sorted(E.yr.unique()): sp(str(y), E[E.yr == y])
sp("long", E[E.side > 0]); sp("short", E[E.side < 0])
sp("US indices", E[E.mkt != "DAX"]); 
for m in MK:
    for lab, c in (("20-22", E.t < "2023"), ("23-Oct25", (E.t >= "2023") & (E.t < "2025-11-01")), ("Nov25+", E.t >= "2025-11-01")): sp(m + " " + lab, E[(E.mkt == m) & c])
print("years in which live is worse than none: %d of %d" % (sum(E[(E.yr == y) & E.live].R.mean() < E[(E.yr == y) & ~E.live].R.mean() for y in E.yr.unique()), E.yr.nunique()))
ny = E.groupby("yr").apply(lambda g: g[~g.live].R.sum()); print("no-range total by year:", ny.round(1).to_dict()); print("live total by year:", E.groupby("yr").apply(lambda g: g[g.live].R.sum()).round(1).to_dict())

print("\n=== 3c simpler filters, each removing the same share of trades (39.2%) ===")
def wilder_adx(H, L, C, n=14):
    up = np.r_[0, H[1:] - H[:-1]]; dn = np.r_[0, L[:-1] - L[1:]]; pdm = np.where((up > dn) & (up > 0), up, 0.0); mdm = np.where((dn > up) & (dn > 0), dn, 0.0)
    pc = np.r_[C[0], C[:-1]]; tr = np.maximum(H - L, np.maximum(abs(H - pc), abs(L - pc)))
    w = lambda x: pd.Series(x).ewm(alpha=1 / n, adjust=False).mean().values
    atr = w(tr); pdi = 100 * w(pdm) / atr; mdi = 100 * w(mdm) / atr; dx = 100 * abs(pdi - mdi) / (pdi + mdi + 1e-12); return w(dx)
F = []
for k in MK:
    h = bars(k); I = indicators(h); T = E[E.mkt == k].copy(); i = T.i.values; H, L, C = h.high.values, h.low.values, h.close.values
    T["adx1h"] = wilder_adx(H, L, C)[i]
    T["atrpct"] = pd.Series(I["atr"]).rolling(500, min_periods=200).rank(pct=True).values[i]
    T["atrpct_long"] = pd.Series(I["atr"] / C).rolling(3000, min_periods=500).rank(pct=True).values[i]
    T["dist200"] = (abs(C - I["E"][3]) / I["atr"])[i]; T["slope200"] = (abs(I["slope"]) / I["atr"])[i]; T["sq"] = I["sq"][i]
    T["ext"] = np.where(T.side.values > 0, ((C - I["top"]) / I["atr"])[i], ((I["bot"] - C) / I["atr"])[i])
    d4 = four_hour(h); comp = d4.index + pd.Timedelta(hours=4); k4 = comp.searchsorted(pd.DatetimeIndex(T.t), side="right") - 1
    H4, L4, C4 = d4.high.values, d4.low.values, d4.close.values; A4 = S.atr(H4, L4, C4); T["adx4h"] = wilder_adx(H4, L4, C4)[k4]
    for nb, nm in ((60, "10d"), (120, "20d"), (240, "40d")):
        don = (pd.Series(H4).rolling(nb).max() - pd.Series(L4).rolling(nb).min()).values / A4; T["don" + nm] = don[k4]
        net = abs(pd.Series(C4).diff(nb)).values; path = pd.Series(abs(np.r_[np.nan, np.diff(C4)])).rolling(nb).sum().values; T["er" + nm] = (net / path)[k4]
        T["net" + nm] = (net / A4)[k4]
    dd = h.close.resample("1D").last().dropna(); dh = h.high.resample("1D").max().dropna(); dl = h.low.resample("1D").min().dropna(); datr = (dh - dl).rolling(14).mean()
    flat = (abs(dd.ewm(span=50, adjust=False).mean() - dd.ewm(span=200, adjust=False).mean()) / datr).shift(1); dx = flat.index.searchsorted(pd.DatetimeIndex(T.t).normalize(), side="right") - 1; T["dayflat"] = flat.values[np.clip(dx, 0, None)]
    T["d20"] = (abs(dd - dd.ewm(span=20, adjust=False).mean()) / datr).shift(1).values[np.clip(dx, 0, None)]
    F.append(T)
F = pd.concat(F, ignore_index=True); share = F.live.mean(); P1 = F.t < "2023-01-01"; res = []
feats = ["adx1h", "adx4h", "atrpct", "atrpct_long", "dayflat", "d20", "dist200", "slope200", "sq", "ext", "don10d", "don20d", "don40d", "er10d", "er20d", "er40d", "net10d", "net20d", "net40d"]
print(f"  target share removed {share:.3f}. For each measure the cut is made within each market (whole-sample quantile, which flatters the measure) on whichever side loses more.")
print(f"  {'measure':12s} side  removed n  mean R   sum R | kept mean | removed 20-22 / 23-26 | kept 20-22 / 23-26 | overlap with live | corr with live")
print(f"  {'RANGE LIVE':12s}  -    {F.live.sum():5d}   {F[F.live].R.mean():+.3f} {F[F.live].R.sum():+7.1f} | {F[~F.live].R.mean():+.3f}    | {F[F.live & P1].R.mean():+.3f} / {F[F.live & ~P1].R.mean():+.3f}       | {F[~F.live & P1].R.mean():+.3f} / {F[~F.live & ~P1].R.mean():+.3f}")
for f in feats:
    best = None
    for side in ("low", "high"):
        rk = F.groupby("mkt")[f].rank(pct=True); rem = (rk <= share) if side == "low" else (rk > 1 - share); rem &= F[f].notna()
        if best is None or F[rem].R.sum() < best[1]: best = (side, F[rem].R.sum(), rem)
    side, _, rem = best; F["rem_" + f] = rem
    print(f"  {f:12s} {side:4s} {rem.sum():5d}   {F[rem].R.mean():+.3f} {F[rem].R.sum():+7.1f} | {F[~rem].R.mean():+.3f}    | {F[rem & P1].R.mean():+.3f} / {F[rem & ~P1].R.mean():+.3f}       | {F[~rem & P1].R.mean():+.3f} / {F[~rem & ~P1].R.mean():+.3f}     | {(rem & F.live).sum() / rem.sum():.0%}               | {np.corrcoef(F[f].fillna(F[f].median()), F.live)[0, 1]:+.2f}")
print("  Does the range tag still split trades INSIDE each simple filter's two halves? (live mean | none mean)")
for f in ("er20d", "net20d", "don20d", "adx4h", "dayflat", "atrpct", "ext"):
    r = F["rem_" + f]; print(f"    {f:8s} removed-by-proxy: live {F[r & F.live].R.mean():+.3f} (n{(r & F.live).sum()}) none {F[r & ~F.live].R.mean():+.3f} (n{(r & ~F.live).sum()}) | kept-by-proxy: live {F[~r & F.live].R.mean():+.3f} (n{(~r & F.live).sum()}) none {F[~r & ~F.live].R.mean():+.3f} (n{(~r & ~F.live).sum()})")
# regression with all measures
X = F[feats].copy(); X = (X - X.mean()) / X.std(); X = X.fillna(0).clip(-4, 4); X["live"] = F.live.astype(float); X["const"] = 1.0
beta = np.linalg.lstsq(X.values, F.R.values, rcond=None)[0]; resid = F.R.values - X.values @ beta
XtXi = np.linalg.inv(X.values.T @ X.values); meat = np.zeros((X.shape[1],) * 2)
for _, ix in F.groupby(F.t.dt.strftime("%Y-%m")).indices.items(): s = X.values[ix].T @ resid[ix]; meat += np.outer(s, s)
V = XtXi @ meat @ XtXi; j = list(X.columns).index("live"); print(f"  OLS of R on all {len(feats)} measures plus the range tag (month-clustered errors): range-live coefficient {beta[j]:+.3f}, t {beta[j] / np.sqrt(V[j, j]):.2f} (alone it is {F[F.live].R.mean() - F[~F.live].R.mean():+.3f})")
F.to_pickle(f"{OUT}/feat_trades.pkl")

print("\n=== 3d placebo: the range-state series slid in time within each market ===")
STs = {}; KK = {}
for k in MK:
    h = bars(k); st, _, _ = range_state(four_hour(h)); STs[k] = st.live.values; KK[k] = E[E.mkt == k].k4.values
real_sum = E[E.live].R.sum(); real_diff = E[E.live].R.mean() - E[~E.live].R.mean(); RR = {k: E[E.mkt == k].R.values for k in MK}
for mode in ("independent offset per market", "same offset in all four markets"):
    sums, diffs = [], []
    for _ in range(2000):
        off0 = int(rng.integers(180, 1801)) * rng.choice([-1, 1]); lv, r = [], []
        for k in MK:
            off = off0 if mode.startswith("same") else int(rng.integers(180, 1801)) * rng.choice([-1, 1]); s = np.roll(STs[k], off); lv.append(s[KK[k]]); r.append(RR[k])
        lv = np.concatenate(lv); r = np.concatenate(r); sums.append(r[lv].sum()); diffs.append(r[lv].mean() - r[~lv].mean())
    sums, diffs = np.array(sums), np.array(diffs)
    print(f"  {mode}: 2000 placebos (30-300 trading days either way). Placebo 'live' trades: total R mean {sums.mean():+.1f}, 5th pct {np.percentile(sums, 5):+.1f}, worst {sums.min():+.1f}. Real {real_sum:+.1f}. Placebos removing as much loss: {(sums <= real_sum).sum()} of 2000. Diff of means: real {real_diff:+.3f}, placebo 2.5-97.5% {np.percentile(diffs, 2.5):+.3f} to {np.percentile(diffs, 97.5):+.3f}, as extreme: {(diffs <= real_diff).sum()}")

print("\n=== 4 dose-response ===")
def ln(lab, g): print(f"  {lab:44s} n {len(g):4d} | {g.R.mean():+.3f} (se {g.R.std(ddof=1) / np.sqrt(max(len(g), 2)):.3f}) | 20-22 {g[g.t < '2023'].R.mean():+.3f} | 23-26 {g[g.t >= '2023'].R.mean():+.3f} | mkts neg {sum(g[g.mkt == m].R.sum() < 0 for m in MK)}/4" if len(g) >= 15 else f"  {lab:44s} n {len(g):4d} (too few)")
I_ = E[E.live]; O_ = E[~E.live]
print(" position in the range (0 = the trade's own edge, 1 = far edge), all live trades:")
for a, b in ((-9, 0.2), (0.2, 0.35), (0.35, 0.5), (0.5, 0.65), (0.65, 0.8), (0.8, 1.0), (1.0, 9)): ln(f"pos {a} to {b}", I_[(I_.pos >= a) & (I_.pos < b)])
print(" longs and shorts apart at the far edge (>0.8):"); ln("long, far edge (buying the top)", I_[(I_.pos >= 0.8) & (I_.side > 0)]); ln("short, far edge (selling the bottom)", I_[(I_.pos >= 0.8) & (I_.side < 0)])
print(" width in ATR:")
for a, b in ((0, 4.5), (4.5, 6), (6, 8), (8, 10), (10, 99)): ln(f"width {a}-{b} ATR", I_[(I_.wid >= a) & (I_.wid < b)])
print(" days since the range was detected:")
for a, b in ((0, 1), (1, 3), (3, 7), (7, 15), (15, 999)): ln(f"detected {a}-{b} days ago", I_[(I_.age_d >= a) & (I_.age_d < b)])
print(" no range: days since the last range broke:")
ln("never had a range yet", O_[O_.since_d.isna()])
for a, b in ((0, 2), (2, 5), (5, 10), (10, 20), (20, 40), (40, 999)): ln(f"broke {a}-{b} days ago", O_[(O_.since_d >= a) & (O_.since_d < b)])
ln("broke the trade's way", O_[O_.brk > 0]); ln("broke against the trade", O_[O_.brk < 0])
print(" rank correlations (Spearman) with R among live trades: pos %+.3f, width %+.3f, age %+.3f ; among no-range: days since break %+.3f" % (I_[["pos", "R"]].corr(method="spearman").iloc[0, 1], I_[["wid", "R"]].corr(method="spearman").iloc[0, 1], I_[["age_d", "R"]].corr(method="spearman").iloc[0, 1], O_[["since_d", "R"]].corr(method="spearman").iloc[0, 1]))
nar = I_[I_.wid < 6]; print(" narrow (<6 ATR) by market: " + ", ".join(f"{m} n{(nar.mkt == m).sum()} {nar[nar.mkt == m].R.mean():+.2f}" for m in MK) + " | by year: " + str(nar.groupby(nar.t.dt.year).R.agg(['size', 'mean']).round(2).to_dict('index')))
