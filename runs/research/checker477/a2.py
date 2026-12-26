import numpy as np, pandas as pd, sys
O = "/home/claude/qlab/runs/research/checker477/"; X = pd.read_pickle(O + "X.pkl"); B = pd.read_csv(O + "bigmoves.csv", parse_dates=["t"])
out = []
def P(*a):
    s = " ".join(str(x) for x in a); print(s); out.append(s)
# ---- suspicious prints
BADSYM = {"BGEO.L": "x54 jump 2012-02-28", "PCT.L": "x10 / div10 flips 2009-2013 (pence/pounds)", "PSH.L": "+55% then -35% Dec 2026", "DHR": "+61% 2016-07-05 (Fortive spin-off day, mis-adjusted)", "JCI": "-53% 2007-07-02 (looks like unadjusted split/merger history)"}
P("one-day moves over 35%:", len(B), " over 50%:", (B.r.abs() > .5).sum(), "; by year:", B.t.dt.year.value_counts().sort_index().to_dict())
P("judged bad prints / mis-adjustments:", BADSYM)
# ---- event selection: one per symbol per 21 own-trading-days
X["h252"] = X.i >= 251
def pick(col, gap=21):
    e = X[X[col] & X.h252 & X.f63.notna()]; keep = []
    for s, g in e.groupby("sym", sort=False):
        last = -10**9
        for idx, i in zip(g.index, g.i.values):
            if i - last >= gap: keep.append(idx); last = i
    return X.loc[keep]
# D4/U4: monthly, rank across all shares trading that day; first day of month on which >=300 shares trade
Xm = X[X.mom.notna()].copy(); cnt = Xm.groupby("t").size(); good = cnt[cnt >= 0.5 * cnt.rolling(20, min_periods=1).max()].index
fd = pd.Series(good, index=good).groupby(good.to_period("M")).min().values
Xf = Xm[Xm.t.isin(fd)].copy(); Xf["rk"] = Xf.groupby("t").mom.rank(pct=True)
D4 = Xf[(Xf.rk <= 0.1) & ~Xf.ab & Xf.f63.notna()]; U4 = Xf[(Xf.rk >= 0.9) & Xf.ab & Xf.f63.notna()]
EV = {"U1": pick("U1"), "U1 no range rule": pick("U1nr"), "U2": pick("U2"), "U3": pick("U3"), "U4": U4, "D1": pick("D1"), "D2": pick("D2"), "D4": D4}
base = X[X.h252 & X.f63.notna()].copy()
def rate(x, col="f63"): 
    x = x[x[col].notna()]; return len(x), 100 * (x[col] >= .2).mean(), 100 * (x[col] <= -.2).mean(), 100 * x[col].median()
P("\n(1) OWN RECOMPUTE, each share on its own calendar (true 63 trading days), flag-day close to close")
P(f"{'':20s} {'n':>8s}  up20  dn20  median | 2006-15 up/dn | 2016-26 up/dn | from next open up/dn | from next close up/dn | excl. 5 bad-print shares up/dn")
def line(nm, x):
    a = rate(x); p1 = rate(x[(x.t >= "2006") & (x.t < "2016")]); p2 = rate(x[x.t >= "2016"]); no = rate(x, "f_no"); nc = rate(x, "f_nc"); cl = rate(x[~x.sym.isin(BADSYM)])
    P(f"{nm:20s} {a[0]:8d} {a[1]:5.1f} {a[2]:5.1f} {a[3]:+5.1f}   | {p1[1]:5.1f}/{p1[2]:4.1f} | {p2[1]:5.1f}/{p2[2]:4.1f} | {no[1]:5.1f}/{no[2]:4.1f} | {nc[1]:5.1f}/{nc[2]:4.1f} | {cl[1]:5.1f}/{cl[2]:4.1f} (n {cl[0]})")
line("BASE", base[base.t >= "2006"])
for k, x in EV.items(): line(k, x[x.t >= "2006"])
# ---- events resting on a >35% one-day move inside the window
P("\n(3) share of events whose forward window contains a one-day move over 35% (real or not), and rates without them")
for k, x in [("BASE", base)] + list(EV.items()):
    y = x[x.mxin <= .35]; a = rate(y); P(f"{k:20s} with such a day {100 * (x.mxin > .35).mean():4.1f}% ({(x.mxin > .35).sum()})  rates without: up {a[1]:.1f} dn {a[2]:.1f}")
# UK v US
P("\nUS v UK"); 
for k, x in [("BASE", base)] + list(EV.items()):
    u = rate(x[~x.uk]); g = rate(x[x.uk]); P(f"{k:20s} US n {u[0]:7d} up {u[1]:4.1f} dn {u[2]:4.1f} | UK n {g[0]:7d} up {g[1]:4.1f} dn {g[2]:4.1f}")
# ---- (4) volatility matching: decile of 60-day vol among all shares in the same calendar month
base["ym"] = base.t.dt.to_period("M"); base = base[base.vol60.notna()]
base["vd"] = base.groupby("ym").vol60.transform(lambda z: pd.qcut(z.rank(method="first"), 10, labels=False))
cell = base.groupby(["ym", "vd"]).f63.agg(up=lambda z: (z >= .2).mean(), dn=lambda z: (z <= -.2).mean(), n="size")
edges = base.groupby(["ym", "vd"]).vol60.max().unstack()
P("\nbase rate by volatility decile (all months): " + "; ".join(f"d{int(d) + 1} {100 * (g.f63 >= .2).mean():.0f}/{100 * (g.f63 <= -.2).mean():.0f}" for d, g in base.groupby("vd")))
P("\n(4) VOLATILITY-MATCHED: flag rate v the rate of all shares in the same month and same 60-day-volatility decile")
P(f"{'':20s}       n   flag up/dn    matched up/dn    ratio up / dn    median vol decile   | top-decile events only: n, flag up/dn, matched up/dn")
rng = np.random.default_rng(1)
for k, x in EV.items():
    x = x[x.vol60.notna()].copy(); x["ym"] = x.t.dt.to_period("M")
    e = edges.reindex(x.ym.values).values; x["vd"] = np.minimum((x.vol60.values[:, None] > e).sum(1), 9)
    mm = cell.reindex(pd.MultiIndex.from_arrays([x.ym, x.vd])); x["mu"] = mm.up.values; x["md"] = mm.dn.values; x = x[x.mu.notna()]
    fu, fdn, mu, md = (x.f63 >= .2).mean(), (x.f63 <= -.2).mean(), x.mu.mean(), x.md.mean()
    # standard error clustered by month (crude): bootstrap months
    yms = x.ym.unique(); bu = []; bd = []
    g = {m: z for m, z in x.groupby("ym")}
    for _ in range(300):
        z = pd.concat([g[m] for m in rng.choice(yms, len(yms))]); bu.append((z.f63 >= .2).mean() / z.mu.mean()); bd.append((z.f63 <= -.2).mean() / z.md.mean())
    t = x[x.vd == 9]
    P(f"{k:20s} {len(x):7d}   {100 * fu:4.1f}/{100 * fdn:4.1f}     {100 * mu:4.1f}/{100 * md:4.1f}     {fu / mu:.2f} [{np.percentile(bu, 5):.2f}-{np.percentile(bu, 95):.2f}] / {fdn / md:.2f} [{np.percentile(bd, 5):.2f}-{np.percentile(bd, 95):.2f}]   d{int(x.vd.median()) + 1}  | {len(t)}, {100 * (t.f63 >= .2).mean():.1f}/{100 * (t.f63 <= -.2).mean():.1f}, {100 * t.mu.mean():.1f}/{100 * t.md.mean():.1f}")
    for nm, a, z in (("2006-15", "2006", "2016"), ("2016-26", "2016", "2027")):
        y = x[(x.t >= a) & (x.t < z)]
        if len(y): P(f"      {nm}: n {len(y)} flag {100 * (y.f63 >= .2).mean():.1f}/{100 * (y.f63 <= -.2).mean():.1f} matched {100 * y.mu.mean():.1f}/{100 * y.md.mean():.1f}")
# (6) U1: range condition
u = EV["U1"]; P("\n(6) U1 events: median 60-day vol decile shown above; share of U1 events in the bottom 3 vol deciles:", )
open(O + "a2_out.txt", "w").write("\n".join(out) + "\n")
