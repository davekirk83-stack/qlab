# Extra to checks 3 and 6: (1) the within-week result probed, (2) BTC's own range state as the tag for the alts, with placebo, (3) 'any range live' through the same battery.
import sys; sys.path.insert(0, "runs/research/checker520")
src = open("runs/research/checker520/c3_real.py").read(); exec(src[:src.index('run("range: upper half"')])
UH = "range: upper half"; f = (N.zone_place == UH).values
print("(1) WITHIN-WEEK comparison, upper half (placement tag): flagged v other campaigns in the same calendar week")
b, t = fe_week(f); print(f"    all nine: diff {b:+.3f} t {t:+.2f}")
for c in ALTS: m = (N.coin != c).values; b, t = fe_week(f[m], N[m]); print(f"    without {c:5s} diff {b:+.3f} t {t:+.2f}")
for lab, m in (("first half", (N.t < h).values), ("second half", (N.t >= h).values)): b, t = fe_week(f[m], N[m]); print(f"    {lab}: diff {b:+.3f} t {t:+.2f}")
for col in ("zp1", "zp2", "zp3", "zp_v1"): b, t = fe_week((N[col] == UH).values); print(f"    grid/setting {col}: diff {b:+.3f} t {t:+.2f}")
N["_d"] = N.t.dt.floor("1D").astype(str); g = N._d.values; r = N.r.values; rm = r - pd.Series(r).groupby(g).transform("mean").values; fm = f - pd.Series(f.astype(float)).groupby(g).transform("mean").values
bb, se, tt = ols_cluster(rm, fm[:, None], N.week.values); print(f"    same DAY instead of same week: diff {bb[0]:+.3f} t {tt[0]:+.2f}")
wk = N.assign(f=f).groupby("week").apply(lambda g: pd.Series(dict(n=len(g), nf=g.f.sum(), contrib=((g.r - g.r.mean()) * (g.f - g.f.mean())).sum()))); wk = wk.sort_values("contrib")
print(f"    weeks with both kinds: {((wk.nf > 0) & (wk.nf < wk.n)).sum()}; the 5 weeks that carry most: " + " | ".join(f"{k} {v.contrib:+.1f} (n {int(v.n)}, flagged {int(v.nf)})" for k, v in wk.head(5).iterrows()) + f"; sum of all {wk.contrib.sum():+.1f}; without those 5 {wk.contrib.iloc[5:].sum():+.1f}")
for z, lab in ((UH, "upper half"), ("no range: broke UP <10d ago", "up-break <10d")):
    print(f"\n(2) ALTS TAGGED BY BTC'S OWN STATE at the slot: BTC {lab}")
    Bz = (G["BTC"].zone == z).values; pos = G["BTC"].index.get_indexer(N.t); FB = Bz[pos]; print("    " + line(FB)); ci, p0 = weekboot(FB); print(f"    week bootstrap 95% {ci[0]:+.3f} to {ci[1]:+.3f}; halves: first {N.r[FB & (N.t < h).values].mean():+.3f} v {N.r[~FB & (N.t < h).values].mean():+.3f}; second {N.r[FB & (N.t >= h).values].mean():+.3f} v {N.r[~FB & (N.t >= h).values].mean():+.3f}")
    print("    per coin flagged v rest: " + " | ".join(f"{c} {N.r[FB & (N.coin == c).values].mean():+.2f} v {N.r[~FB & (N.coin == c).values].mean():+.2f}" for c in ALTS))
    print("    by year: " + " | ".join(f"{y} n{FB[g_.index].sum()} {g_.r[FB[g_.index]].mean():+.2f} v {g_.r[~FB[g_.index]].mean():+.2f}" for y, g_ in N.groupby("year")))
    act = N.r[FB].mean() - N.r[~FB].mean(); rng = np.random.default_rng(3); pl = []
    for it in range(1000): off = int(rng.integers(30, 301)) * int(rng.choice([-1, 1])); ff = Bz[(pos + 2 * off) % len(Bz)]; pl.append(N.r[ff].mean() - N.r[~ff].mean())
    pl = np.array(pl); print(f"    placebo, BTC state slid 30-300 days, 1,000 draws: mean {pl.mean():+.3f} sd {pl.std():.3f}; as low as actual {(pl <= act).mean():.1%}; as high {(pl >= act).mean():.1%}")
    for off in (1, 2, 3):
        st = state(bars("BTC"), off); gb = G["BTC"]; zz = np.array([tag(st, t_, p_)[0] for t_, p_ in zip(gb.index, gb.lvl)]) == z; ff = zz[pos]; print(f"    BTC grid +{off}h: {line(ff)}")
# (3) any range live
for c in ("zone_fill", "zone_place", "zf1", "zp1", "zf2", "zp2", "zf3", "zp3", "zf_v1", "zp_v1"): N[c] = np.where(N[c].str.startswith("range"), "LIVE", "none"); T[c] = np.where(T[c].str.startswith("range"), "LIVE", "none")
for c in COINS: G[c]["zone"] = np.where(G[c].zone.str.startswith("range"), "LIVE", "none")
run("LIVE", "(3) ANY RANGE LIVE v NO RANGE (nine unseen coins)")
