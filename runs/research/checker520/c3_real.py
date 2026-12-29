# Checks 3 and 6: is the zone effect real? Run for 'range: upper half' and for 'no range: broke UP <10d ago'.
import sys; sys.path.insert(0, "runs/research/checker520")
from lib import *
T = pd.read_pickle(f"{CACHE}/camp.pkl"); N = T[T.coin != "BTC"].reset_index(drop=True); h = N.t.median()
G = {c: pd.read_pickle(f"{CACHE}/grid_{c}.pkl").set_index("t") for c in COINS}
def line(f, D=N, lab=""):
    f = np.asarray(f, bool); b, se, t = cluster_diff(D.r.values, f, D.week.values); a, b_ = D[f], D[~f]
    return f"{lab}n {f.sum():4d} | flagged {a.r.mean():+.3f} (total {a.r.sum():+6.1f}) rest {b_.r.mean():+.3f} | diff {b:+.3f} t(week clusters) {t:+.2f}"
def weekboot(f, D=N, B=2000, seed=1):
    rng = np.random.default_rng(seed); wk, wi = np.unique(D.week.values, return_inverse=True); W = len(wk); f = np.asarray(f, float); r = D.r.values
    s1 = np.bincount(wi, f * r, W); n1 = np.bincount(wi, f, W); s0 = np.bincount(wi, (1 - f) * r, W); n0 = np.bincount(wi, 1 - f, W); out = []
    for _ in range(B):
        k = rng.integers(0, W, W); out.append(s1[k].sum() / n1[k].sum() - s0[k].sum() / n0[k].sum())
    out = np.array(out); return np.percentile(out, [2.5, 97.5]), (out >= 0).mean()
def fe_week(f, D=N):
    f = np.asarray(f, float); r = D.r.values; g = D.week.values; rm = r - pd.Series(r).groupby(g).transform("mean").values; fm = f - pd.Series(f).groupby(g).transform("mean").values
    X = fm[:, None]; b, se, t = ols_cluster(rm, X, g); return b[0], t[0]
def run(zone, title):
    print(f"\n{'=' * 110}\n{title}\n{'=' * 110}")
    for nm, col in (("FILL tag", "zone_fill"), ("PLACEMENT tag", "zone_place")):
        f = (N[col] == zone).values; print(f"\n(a) {nm}: {line(f)}")
        ci, p0 = weekboot(f); b, t = fe_week(f); print(f"    week block bootstrap ({N.week.nunique()} weeks): 95% interval of diff {ci[0]:+.3f} to {ci[1]:+.3f}; share of draws with diff >= 0: {p0:.1%}")
        print(f"    plain Welch t (campaigns treated as independent): {(N.r[f].mean() - N.r[~f].mean()) / np.sqrt(N.r[f].var() / f.sum() + N.r[~f].var() / (~f).sum()):+.2f}")
        print(f"    INSIDE the same week (week fixed effects: flagged v other coins' campaigns that week): diff {b:+.3f} t {t:+.2f}")
        print(f"    halves: first  {line(f[N.t < h], N[N.t < h])}\n            second {line(f[N.t >= h], N[N.t >= h])}")
        # medians / win rate / tail
        a, r_ = N[f], N[~f]; print(f"    won {(a.r > 0).mean():.0%} v {(r_.r > 0).mean():.0%}; median {a.r.median():+.3f} v {r_.r.median():+.3f}; stopped-out share (r < -3) {(a.r < -3).mean():.1%} v {(r_.r < -3).mean():.1%}; without the 5 worst and 5 best flagged: {a.r.sort_values().iloc[5:-5].mean():+.3f}")
        print("(b) leave one coin out:")
        for c in ALTS: m = (N.coin != c).values; print(f"    without {c:5s} {line(f[m], N[m])}")
        m = ~N.coin.isin(["AVAX", "LTC"]).values; print(f"    without AVAX+LTC {line(f[m], N[m])}")
        print("    per coin: " + " | ".join(f"{c} {N.r[f & (N.coin == c).values].mean():+.2f} v {N.r[~f & (N.coin == c).values].mean():+.2f}" for c in ALTS))
        print("(c) by year (flagged n, mean | rest mean | total flagged):")
        for y, g in N.groupby("year"): fy = f[g.index]; print(f"    {y}  n {fy.sum():3d} {g.r[fy].mean():+.3f} | rest {g.r[~fy].mean():+.3f} | total {g.r[fy].sum():+6.1f} | coins worse {sum(1 for c in ALTS if g.r[fy & (g.coin == c).values].mean() < g.r[~fy & (g.coin == c).values].mean())}")
    # (d) placebo on the placement tag (the slot grid: every 07:00/13:00 slot tagged at placement, campaign or not)
    f = (N.zone_place == zone).values; act = N.r[f].mean() - N.r[~f].mean(); acttot = N.r[f].sum()
    chk = np.concatenate([(G[c].zone.reindex(N.t[N.coin == c]) == zone).values for c in ALTS]); assert (chk == np.concatenate([f[(N.coin == c).values] for c in ALTS])).all()
    rng = np.random.default_rng(7); res = {"own": [], "common": []}
    def shifted(c, off):
        g = G[c]; z = (g.zone == zone).values; n = len(z); pos = g.index.get_indexer(N.t[N.coin == c]); return z[(pos + 2 * off) % n]          # 2 slots a day, circular
    for it in range(500):
        for mode in ("own", "common"):
            o0 = int(rng.integers(30, 301)) * int(rng.choice([-1, 1])); ff = np.zeros(len(N), bool)
            for c in ALTS: off = o0 if mode == "common" else int(rng.integers(30, 301)) * int(rng.choice([-1, 1])); ff[(N.coin == c).values] = shifted(c, off)
            res[mode].append((N.r[ff].mean() - N.r[~ff].mean(), N.r[ff].sum(), ff.sum()))
    print(f"\n(d) PLACEBO, placement tag. Actual diff {act:+.3f}, flagged total {acttot:+.1f} ({f.sum()} campaigns)")
    for mode in ("own", "common"):
        a = np.array(res[mode]); lo = (a[:, 0] <= act).mean(); hi = (a[:, 0] >= act).mean()
        print(f"    slid 30-300 days ({'each coin its own offset' if mode == 'own' else 'same offset for all coins'}), 500 draws: placebo diff mean {a[:, 0].mean():+.3f} sd {a[:, 0].std():.3f}, flagged n mean {a[:, 2].mean():.0f}; placebo as low as actual {lo:.1%}, as high {hi:.1%}")
    print("    tagged by ANOTHER market's state at the same slot (own first-rung position is replaced by that market's):")
    fb = np.concatenate([(G["BTC"].zone.reindex(N.t[N.coin == c]) == zone).values for c in ALTS]); ordr = np.concatenate([N.index[(N.coin == c).values] for c in ALTS]); FB = np.zeros(len(N), bool); FB[ordr] = fb
    print(f"      by BTC's state:   {line(FB)}")
    cnt = np.zeros(len(N)); oth = []
    for c in ALTS:
        m = (N.coin == c).values
        for c2 in ALTS:
            if c2 == c: continue
            z = (G[c2].zone.reindex(N.t[m]) == zone).values; cnt[m] += z; oth.append((N.r[m][z].sum(), z.sum(), N.r[m][~z].sum(), (~z).sum()))
    o = np.array(oth).sum(0); print(f"      by each of the 8 other alts (72 pairs pooled): flagged {o[0] / o[1]:+.3f} rest {o[2] / o[3]:+.3f} diff {o[0] / o[1] - o[2] / o[3]:+.3f}")
    N["_cnt"] = cnt; print("      by HOW MANY of the other 8 alts are in the zone at that slot: " + " | ".join(f"{lab} n{len(g)} {g.r.mean():+.3f}" for lab, g in N.groupby(pd.cut(N._cnt, [-1, 0, 1, 3, 8], labels=["0", "1", "2-3", "4+"]))))
    print("      2x2 own tag v BTC tag: " + " | ".join(f"own {'Y' if a else 'N'} BTC {'Y' if b else 'N'}: n{(f == a)[FB == b].sum()} {N.r[(f == a) & (FB == b)].mean():+.3f}" for a in (True, False) for b in (True, False)))
    X = np.column_stack([np.ones(len(N)), f, FB, cnt / 8]); b, se, t = ols_cluster(N.r.values, X, N.week.values); print(f"      regression r ~ own + BTC's + share of other alts in zone: own {b[1]:+.3f} (t {t[1]:+.2f}), BTC {b[2]:+.3f} (t {t[2]:+.2f}), others {b[3]:+.3f} (t {t[3]:+.2f})")
    print("\n(e) 4-hour grid offset and (f) scanner v1")
    for lab, cf, cp in (("+0h", "zone_fill", "zone_place"), ("+1h", "zf1", "zp1"), ("+2h", "zf2", "zp2"), ("+3h", "zf3", "zp3"), ("v1 +0h", "zf_v1", "zp_v1")):
        for nm, col in (("fill ", cf), ("place", cp)):
            ff = (N[col] == zone).values; k = sum(1 for c in ALTS if N.r[ff & (N.coin == c).values].mean() < N.r[~ff & (N.coin == c).values].mean()); hh = [N.r[ff & m].mean() - N.r[~ff & m].mean() for m in ((N.t < h).values, (N.t >= h).values)]
            print(f"    {lab:7s} {nm} {line(ff)} | halves diff {hh[0]:+.3f}/{hh[1]:+.3f} | coins lower {k}/9 | BTC: {T.r[(T.coin == 'BTC') & (T[col] == zone)].mean():+.3f} (n {((T.coin == 'BTC') & (T[col] == zone)).sum()}) v {T.r[(T.coin == 'BTC') & (T[col] != zone)].mean():+.3f}")
    al = np.all([(N[c] == zone).values for c in ("zone_place", "zp1", "zp2", "zp3")], 0); an = np.any([(N[c] == zone).values for c in ("zone_place", "zp1", "zp2", "zp3")], 0)
    print(f"    all four grids agree (placement): {line(al)}\n    any of the four grids:            {line(an)}\n    none of the four: n {(~an).sum()} mean {N.r[~an].mean():+.3f}")
run("range: upper half", "UPPER HALF OF A LIVE RANGE (nine unseen coins)")
print("\n(e2) sensitivity to the cut (range live and position >= cut; rest = everything else)")
for cut in (0.3, 0.4, 0.5, 0.6, 0.7, 0.8):
    for nm, zc, pc in (("fill ", "zone_fill", "pos_fill"), ("place", "zone_place", "pos_place")):
        f = (N[zc].str.startswith("range") & (N[pc] >= cut)).values; k = sum(1 for c in ALTS if N.r[f & (N.coin == c).values].mean() < N.r[~f & (N.coin == c).values].mean()); hh = [N.r[f & m].mean() - N.r[~f & m].mean() for m in ((N.t < h).values, (N.t >= h).values)]
        print(f"    cut {cut:.1f} {nm} {line(f)} | halves diff {hh[0]:+.3f}/{hh[1]:+.3f} | coins lower {k}/9")
print("    by position band, placement tag (range live): " + " | ".join(f"{lab} n{len(g)} {g.r.mean():+.3f}" for lab, g in N[N.zone_place.str.startswith("range")].groupby(pd.cut(N.pos_place, [-9, 0, .2, .35, .5, .65, .8, 9]))))
rl = N.zone_place.str.startswith("range").values; print(f"    ANY range live v none (placement): {line(rl)}")
run("no range: broke UP <10d ago", "CHECK 6: NO RANGE LIVE, LAST RANGE BROKE UP UNDER 10 DAYS AGO (nine unseen coins)")
print("\n(6e) window since the up-break (placement tag), days:")
si = np.full(len(N), np.nan); ld = np.zeros(len(N)); live = np.zeros(len(N), bool)
for c in ALTS:
    st = pd.read_pickle(f"{CACHE}/state_{c}.pkl"); m = (N.coin == c).values; i = st["ct"].searchsorted(N.t[m], side="right") - 1; si[m] = st["si"][i]; ld[m] = st["ld"][i]; live[m] = np.isfinite(st["RH"][i])
for lo, hi in ((0, 3), (3, 6), (6, 10), (10, 15), (15, 25), (25, 60), (60, 9999)):
    f = ~live & (ld > 0) & (si >= lo) & (si < hi); f2 = ~live & (ld < 0) & (si >= lo) & (si < hi); print(f"    {lo:3d}-{hi:<4d} after UP-break n {f.sum():4d} {N.r[f].mean():+.3f} (halves {N.r[f & (N.t < h).values].mean():+.3f}/{N.r[f & (N.t >= h).values].mean():+.3f}) || after DOWN-break n {f2.sum():4d} {N.r[f2].mean():+.3f}")
for w in (5, 10, 15, 20):
    f = ~live & (ld > 0) & (si < w); print(f"    up-break under {w:2d} days: {line(f)}")
f = ~live & (si < 10); print(f"    ANY break under 10 days (up or down): {line(f)}")
B = T[T.coin == "BTC"]; print("    BTC (found-on coin), placement: " + " | ".join(f"{z.split(': ')[1]} n{(B.zone_place == z).sum()} {B.r[B.zone_place == z].mean():+.3f}" for z in ZN[:8]))
