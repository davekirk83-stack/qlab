import sys; sys.path.insert(0, "runs/research/checker475"); from common import *
rng = np.random.default_rng(475); out = []
def P(*a):
    s = " ".join(str(x) for x in a); print(s); out.append(s)
m1 = load_m1(); t = load_true("data_nq_cache/nq_true_delta_5m.csv.gz"); tm = load_true("data_nq_cache/nq_true_delta_5m_2026q1.csv.gz")
# --- bar-label convention check: true 5m bar labelled X vs Dukascopy 1m aggregated X..X+4 (left) or X-5..X-1 (right)
d5l = m1.high.resample("5min", label="left", closed="left").max(); d5r = d5l.shift(1)
dh = t.high.diff(); P("bar label check, corr of 5m high changes true-CME vs Dukascopy: label=bar start %.3f | label=bar end %.3f" % (dh.corr(d5l.reindex(t.index).diff()), dh.corr(d5r.reindex(t.index).diff())))
gaps = pd.Series(t.index).diff().dt.total_seconds().div(60); P("true bars: n", len(t), "gaps>5min:", int((gaps > 5).sum()), "of which <=60min:", int(((gaps > 5) & (gaps <= 60)).sum()), "| zero-vol bars", int((t.vol == 0).sum()), "| delta col raw max", t.delta.max())
res = {}
for nm, d in (("main", t), ("march", tm)):
    F, s = signals(d); S = Sim(F, m1); T = S.run(s); Tce = CE.simulate(F, s, m1)
    P(f"\n[{nm}] my simulator: n {len(T)}, IG {T.ig.mean():+.2f}/trade total {T.ig.sum():+.0f} | CE.simulate: n {len(Tce)}, IG {(Tce.pts - np.where(Tce.cash, 1.2, 2.2)).mean():+.2f} | same entry times: {len(set(T.t) & set(Tce.t))}")
    fl = (T.t - pd.Timedelta(minutes=5)).dt.floor("5min"); P(f"   signal-bar alignment: floor(T.t-5min)==true signal bar for {(fl == T.sb).sum()}/{len(T)}; entry lag after bar close (min) value counts {T.lag.value_counts().to_dict()}")
    vol = d.vol.astype(float)
    for n in (10, 20, 40): T[f"vs{n}"] = surge(vol, n).values[T.i.values]
    # hand check that surge uses only bars <= signal bar
    i0 = int(T.i.iloc[len(T) // 2]); assert abs(T.vs20.iloc[len(T) // 2] - vol.iloc[i0] / vol.iloc[i0 - 20:i0].mean()) < 1e-9
    # other 6 readings (own code)
    buy, sell, dl = d.buy.astype(float), d.sell.astype(float), (d.buy.astype(float) - d.sell.astype(float))
    X = pd.DataFrame(index=d.index); X["dsr"] = (dl / vol.where(vol > 0)).fillna(0); X["lr"] = np.log((buy + 1) / (sell + 1))
    X["cd5"] = (dl.rolling(5).sum() / vol.rolling(5).sum()).shift(1); X["cd20"] = (dl.rolling(20).sum() / vol.rolling(20).sum()).shift(1); X["eff"] = F.eff
    X["rng5"] = ((d.high.rolling(5).max() - d.low.rolling(5).min()) / F.atr).shift(1); x = X.iloc[T.i.values].reset_index(drop=True)
    T["ds"] = x.dsr * T.side; T["ratio"] = np.exp(x.lr * T.side); T["cd5"] = x.cd5 * T.side; T["cd20"] = x.cd20 * T.side; T["eff"] = x.eff; T["absorb"] = T.cd5 / x.rng5; T["vsurge"] = T.vs20
    T["h1"] = T.t < "2026-08-01"; res[nm] = T
T, M = res["main"], res["march"]; T.to_csv("runs/research/checker475/c1_trades.csv", index=False)
st = lambda g: f"{g.ig.mean():+5.1f} ({100 * (g.pts > 0).mean():.0f}%, n {len(g)})" if len(g) else "n 0"
q1, q2 = T.vs20.quantile([1 / 3, 2 / 3]); P(f"\nC1 thirds of vsurge(20): cuts {q1:.3f} / {q2:.3f}")
for nm, m_ in (("low", lambda D: D.vs20 <= q1), ("mid", lambda D: (D.vs20 > q1) & (D.vs20 <= q2)), ("high", lambda D: D.vs20 > q2)):
    P(f"  {nm:4s} all {st(T[m_(T)])} | H1 {st(T[T.h1 & m_(T)])} | H2 {st(T[~T.h1 & m_(T)])} | March {st(M[m_(M)])}")
CUT = 1.386; lo = T.vs20 < CUT
P(f"below {CUT}: all {st(T[lo])} H1 {st(T[lo & T.h1])} H2 {st(T[lo & ~T.h1])} | at/above: all {st(T[~lo])} H1 {st(T[~lo & T.h1])} H2 {st(T[~lo & ~T.h1])} | March below {st(M[M.vs20 < CUT])} above {st(M[M.vs20 >= CUT])}")
P("by month (below | above):"); 
for k, g in T.groupby(T.t.dt.strftime("%Y-%m")): P(f"  {k}: below {st(g[g.vs20 < CUT])} | above {st(g[g.vs20 >= CUT])} | gap {g[g.vs20 >= CUT].ig.mean() - g[g.vs20 < CUT].ig.mean():+.1f}")
for nm, m_ in (("cash hours", T.cash), ("not cash", ~T.cash), ("long", T.side == 1), ("short", T.side == -1)):
    g = T[m_]; P(f"  {nm:10s}: below {st(g[g.vs20 < CUT])} | above {st(g[g.vs20 >= CUT])} | gap {g[g.vs20 >= CUT].ig.mean() - g[g.vs20 < CUT].ig.mean():+.1f}")
P("  share of trades in cash hours: below %.0f%%, above %.0f%%" % (100 * T.cash[lo].mean(), 100 * T.cash[~lo].mean()))
P("  exits below:", T.how[lo].value_counts().to_dict(), "above:", T.how[~lo].value_counts().to_dict(), "| mean hold min below %.0f above %.0f" % (T.mins[lo].mean(), T.mins[~lo].mean()))
def gapstats(y, m, nperm=20000):
    a, b = y[~m], y[m]; gap = a.mean() - b.mean(); tt = gap / np.sqrt(a.var(ddof=1) / len(a) + b.var(ddof=1) / len(b))
    yy = y.copy(); c = 0
    for _ in range(nperm):
        rng.shuffle(yy); c += abs(yy[~m].mean() - yy[m].mean()) >= abs(gap)
    return gap, tt, (c + 1) / (nperm + 1)
y = T.ig.values.copy(); g_, t_, p_ = gapstats(y, lo.values); P(f"\nbelow-v-above gap {g_:+.2f} pts, Welch t {t_:.2f}, permutation p (two-sided) {p_:.4f}")
for nm, hm in (("H1", T.h1.values), ("H2", ~T.h1.values)):
    g2, t2, p2 = gapstats(T.ig.values[hm].copy(), lo.values[hm], 5000); P(f"   {nm}: gap {g2:+.2f}, t {t2:.2f}, p {p2:.3f}")
# day-cluster permutation: shuffle by whole trading day blocks is awkward; instead bootstrap by day
T["day"] = (T.t.dt.tz_convert(TZ) + pd.Timedelta(hours=6)).dt.date; days = T.day.unique(); grp = {d: g for d, g in T.groupby("day")}; bs = []
for _ in range(2000):
    S_ = pd.concat([grp[d] for d in rng.choice(days, len(days))]); l_ = S_.vs20 < CUT; bs.append(S_.ig[~l_].mean() - S_.ig[l_].mean())
bs = np.array(bs); P(f"   day-block bootstrap of the gap: 95% interval {np.percentile(bs, 2.5):+.1f} to {np.percentile(bs, 97.5):+.1f}; share <= 0: {100 * (bs <= 0).mean():.1f}%")
# multiple testing: 7 readings x thirds. Statistic A: max over readings of best |outer third - rest| gap. Statistic B: prob at least one reading meets LEAD.
FE = ["ds", "ratio", "cd5", "cd20", "vsurge", "eff", "absorb"]
def thirds(D, f, q): return np.where(D[f] <= q[0], 0, np.where(D[f] <= q[1], 1, 2))
B = {f: thirds(T, f, T[f].quantile([1 / 3, 2 / 3]).values) for f in FE}; BM = {f: thirds(M, f, T[f].quantile([1 / 3, 2 / 3]).values) for f in FE}
h1 = T.h1.values
def scan(y, ym):
    best = 0; nlead = 0; bestlead = 0
    for f in FE:
        b = B[f]; bm = BM[f]
        for o in (0, 2): best = max(best, abs(y[b != o].mean() - y[b == o].mean()))
        gap = [y[h1 & (b == 2)].mean() - y[h1 & (b == 0)].mean(), y[~h1 & (b == 2)].mean() - y[~h1 & (b == 0)].mean(), ym[bm == 2].mean() - ym[bm == 0].mean()]
        same = all(g > 0 for g in gap) or all(g < 0 for g in gap); drop = 0 if gap[0] > 0 else 2
        ok = same and y[h1 & (b != drop)].mean() > y[h1].mean() and y[~h1 & (b != drop)].mean() > y[~h1].mean()
        if ok: nlead += 1; bestlead = max(bestlead, abs(y[b != drop].mean() - y[b == drop].mean()))
    return best, nlead, bestlead
ob, onl, obl = scan(T.ig.values, M.ig.values); P(f"\nmultiple testing. Observed: largest |outer third - rest| gap over 7 readings x 2 outer thirds = {ob:.2f}; readings meeting LEAD = {onl}; rank corr ds~ratio {T.ds.corr(T.ratio, method='spearman'):.3f}, cd5~absorb {T.cd5.corr(T.absorb, method='spearman'):.3f}")
y = T.ig.values.copy(); ym = M.ig.values.copy(); cb = cl = cbl = 0; N = 5000
for _ in range(N):
    # shuffle within halves so each half keeps its own mean; March shuffled separately
    yy = y.copy(); a = yy[h1]; rng.shuffle(a); yy[h1] = a; a = yy[~h1]; rng.shuffle(a); yy[~h1] = a; rng.shuffle(ym)
    b_, nl_, bl_ = scan(yy, ym); cb += b_ >= ob; cl += nl_ >= 1; cbl += (nl_ >= 1 and bl_ >= obl)
P(f"   under random labels ({N} shuffles): P(some reading shows an outer-third gap >= {ob:.2f}) = {cb / N:.3f}; P(at least one reading meets the LEAD mark) = {cl / N:.3f}; P(a LEAD with gap >= observed {obl:.2f}) = {cbl / N:.3f}")
P("\nsensitivity (below | above, gap; H1 gap, H2 gap; March gap):")
for n in (10, 20, 40):
    for c in (1.2, 1.3, 1.386, 1.5, 1.75):
        v = T[f"vs{n}"]; l_ = v < c; vm = M[f"vs{n}"] < c; g = lambda D, m: D.ig[~m].mean() - D.ig[m].mean()
        P(f"  look-back {n:2d} cut {c:5.3f}: below {st(T[l_])} | above {st(T[~l_])} | gap {g(T, l_):+5.1f} | H1 {g(T[T.h1], l_[T.h1]):+5.1f} H2 {g(T[~T.h1], l_[~T.h1]):+5.1f} | March {g(M, vm):+5.1f} (n below {int(vm.sum())})")
P("\nfine grid, look-back 20: gap by cut: " + ", ".join(f"{c:.2f}:{T.ig[T.vs20 >= c].mean() - T.ig[T.vs20 < c].mean():+.1f}" for c in np.arange(1.0, 2.55, 0.1)))
P("deciles of vsurge(20), IG pts/trade: " + ", ".join(f"{g.ig.mean():+.1f}" for _, g in T.groupby(pd.qcut(T.vs20, 10))))
P("\nMarch: n %d, vsurge median %.2f (main %.2f), share below cut %.0f%% (main %.0f%%); mean bar volume March %.0f v main %.0f; March below-cut se of mean %.1f pts; March trades by week: %s" % (len(M), M.vs20.median(), T.vs20.median(), 100 * (M.vs20 < CUT).mean(), 100 * lo.mean(), tm.vol.mean(), t.vol.mean(), M.ig[M.vs20 < CUT].std() / np.sqrt((M.vs20 < CUT).sum()), M.groupby(M.t.dt.isocalendar().week).ig.agg(["size", "mean"]).round(1).to_dict("index")))
gM, tM, pM = gapstats(M.ig.values.copy(), (M.vs20 < CUT).values, 5000); P(f"   March gap {gM:+.1f}, t {tM:.2f}, p {pM:.2f}; main-window monthly gaps above for comparison")
open("runs/research/checker475/p1.txt", "w").write("\n".join(out) + "\n")
