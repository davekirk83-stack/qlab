import warnings; warnings.filterwarnings("ignore")
import numpy as np, pandas as pd
from chk import *
rng = np.random.default_rng(387)
print("### nearest-extreme-first ordering (open nearer the high -> high first), original conventions")
for per in "AB":
    for lab, kw in (("control", {}), ("L100", dict(L=100)), ("3/day", dict(maxd=3)), ("1/day", dict(maxd=1))):
        print(per, line(lab + " auto", run(per, coolmode="left", flat5=True, fav_first="auto", **kw)))
for cm, f5 in (("left", True), ("contain", False)):
    print(f"\n######## convention: cool-off {cm}, flat5 {f5}")
    for per in "AB":
        C = run(per, coolmode=cm, flat5=f5); L = run(per, coolmode=cm, flat5=f5, L=100); O = run(per, coolmode=cm, flat5=f5, maxd=1)
        C["ord"] = C.groupby("day").cumcount() + 1
        keptL = C.bar.isin(L.bar); print(f"\n== {per}: L100 subset of control: {L.bar.isin(C.bar).all()} ; 1/day subset: {O.bar.isin(C.bar).all()} ; 1/day == first of day: {set(O.bar) == set(C.bar[C.ord == 1])}")
        print("  by ordinal in day (control): " + " | ".join(f"#{k}: n {len(g)} avg {g.ig.mean():+.2f} tot {g.ig.sum():+.0f}" for k, g in C.groupby("ord")))
        print("  L100 removed by ordinal:", C[~keptL].ord.value_counts().sort_index().to_dict())
        def rk(g, m): a, b = g[~m.loc[g.index]], g[m.loc[g.index]]; return f"removed n {len(a):4d} avg {a.ig.mean():+6.2f} tot {a.ig.sum():+6.0f} | kept n {len(b):4d} avg {b.ig.mean():+6.2f}"
        print("  L100 ALL :", rk(C, keptL))
        for y, g in C.groupby("yr"): print(f"  L100 {y}:", rk(g, keptL))
        # same-day comparison: on days where cap hit, what did the removed trades do
        # placebo 1: remove same number per year at random
        act = C.ig[keptL].sum(); tot = []; totO = []
        for _ in range(1000):
            keep = np.ones(len(C), bool); keepO = np.ones(len(C), bool)
            for y, g in C.groupby("yr"):
                nrm = int((~keptL.loc[g.index]).sum()); keep[rng.choice(g.index.values, nrm, replace=False)] = False
                rm = C[~keptL & (C.yr == y)].ord.value_counts()
                for k, nk in rm.items(): keepO[rng.choice(g.index.values[g.ord.values == k], nk, replace=False)] = False
            tot.append(C.ig.values[keep].sum()); totO.append(C.ig.values[keepO].sum())
        tot = np.array(tot); totO = np.array(totO)
        print(f"  PLACEBO random removal same n/yr: control {C.ig.sum():+.0f}, L100 {act:+.0f}; placebo mean {tot.mean():+.0f} sd {tot.std():.0f} 5-95% [{np.percentile(tot,5):+.0f},{np.percentile(tot,95):+.0f}]; L100 percentile {100*(tot < act).mean():.1f}")
        print(f"  PLACEBO matched on trade-ordinal-in-day too: mean {totO.mean():+.0f} sd {totO.std():.0f} 5-95% [{np.percentile(totO,5):+.0f},{np.percentile(totO,95):+.0f}]; L100 percentile {100*(totO < act).mean():.1f}")
        # by-year placebo percentile
        # 1-a-day placebo
        actO = O.ig.sum(); days = C.groupby("day").indices; ig = C.ig.values; yr = C.yr.values; r = []; ry = {y: [] for y in sorted(set(yr))}
        for _ in range(1000):
            pick = np.array([ix[rng.integers(len(ix))] for ix in days.values()]); r.append(ig[pick].sum())
            for y in ry: ry[y].append(ig[pick][yr[pick] == y].sum())
        r = np.array(r)
        print(f"  1/DAY: first trade {actO:+.0f} ({len(O)} days, avg {O.ig.mean():+.2f}); random single trade per day mean {r.mean():+.0f} sd {r.std():.0f} 5-95% [{np.percentile(r,5):+.0f},{np.percentile(r,95):+.0f}]; first-trade percentile {100*(r < actO).mean():.1f}")
        print("     by year first vs placebo mean (pctile): " + " | ".join(f"{y}: {O.ig[O.yr == y].sum():+.0f} vs {np.mean(v):+.0f} ({100*(np.array(v) < O.ig[O.yr == y].sum()).mean():.0f})" for y, v in ry.items()))
        single = C.groupby("day").ord.transform("max") == 1
        print(f"     first trades on days with ONLY one trade: n {single.sum()} avg {C.ig[single].mean():+.2f}; first trades on multi-trade days: n {((C.ord == 1) & ~single).sum()} avg {C.ig[(C.ord == 1) & ~single].mean():+.2f}")
        t1 = O.ig; print(f"     first-trade t-stat {t1.mean()/t1.std()*np.sqrt(len(t1)):.2f}; win rate {100*(O.pts > 0).mean():.0f}%; cash-hours share {100*(O.cost < 2).mean():.0f}% ; top-10 trades sum {t1.nlargest(10).sum():+.0f}")
        nyh = O.t.dt.tz_convert(TZ).dt.hour; print("     first trade entry hour NY (n, total IG):", {int(h): (len(g), int(round(g.sum()))) for h, g in O.ig.groupby(nyh)})
print("\n######## DATA SANITY")
import glob
fs = sorted(set(glob.glob("data_dukas/USATECHIDXUSD_*1m.csv.gz")) | set(glob.glob("data_dukas/USATECHIDXUSD_1m.csv.gz"))); print("files:", fs)
raw = pd.concat([pd.read_csv(f, usecols=["ts", "open", "high", "low", "close"], parse_dates=["ts"]).assign(f=f.split("/")[-1]) for f in fs])
print("raw rows", len(raw), "duplicate ts", int(raw.ts.duplicated().sum()), "| per-file out-of-order:", {f: int((g.ts.diff().dt.total_seconds() <= 0).sum()) for f, g in raw.groupby("f")})
d = raw[raw.ts.duplicated(keep=False)].sort_values("ts"); 
if len(d): 
    g = d.groupby("ts").close.agg(["min", "max"]); print("  duplicated stamps with differing close:", int((g["max"] - g["min"] > 0).sum()), "max diff", float((g["max"] - g["min"]).max()), "by year", d.drop_duplicates("ts").ts.dt.year.value_counts().sort_index().to_dict())
print("loader series: monotonic", M.index.is_monotonic_increasing, "unique", M.index.is_unique, "off-minute stamps", int((M.index.second != 0).sum()))
print("OHLC inconsistent (high<max(o,c) or low>min(o,c)):", int(((M.high < M[["open", "close"]].max(axis=1)) | (M.low > M[["open", "close"]].min(axis=1))).sum()), "| nonpositive:", int((M[["open","high","low","close"]] <= 0).any(axis=1).sum()))
cc = M.close.pct_change().abs(); rg = (M.high - M.low) / M.close; gap = (M.open / M.close.shift(1) - 1).abs(); dt = M.index.to_series().diff().dt.total_seconds()
print("minutes with |close-to-close| > 3%:", int((cc > .03).sum()), "of which consecutive minutes (no time gap):", int(((cc > .03) & (dt == 60)).sum()), "| high-low range > 3%:", int((rg > .03).sum()), "| largest in-sequence 1-min move %:", round(100 * cc[dt == 60].max(), 2), "at", cc[dt == 60].idxmax(), "| largest range %:", round(100 * rg.max(), 2), "at", rg.idxmax())
print(M[(cc > .03) | (rg > .03)].head(10))
ny = M.index.tz_convert(TZ); td = pd.Series((ny + pd.Timedelta(hours=6)).date, index=M.index); n = td.value_counts().sort_index(); n.index = pd.to_datetime(n.index)
wk = n[n.index.dayofweek < 5]
print("trading days (Mon-Fri labels) per year, median bars, days <600, days <1000:")
for y, g in wk.groupby(wk.index.year): print(f"  {y}: days {len(g)}, median {int(g.median())}, <600: {int((g < 600).sum())}, <1000: {int((g < 1000).sum())}, <1200: {int((g < 1200).sum())}")
print("  weekend-labelled days with bars:", n[n.index.dayofweek >= 5].groupby(n[n.index.dayofweek >= 5].index.year).size().to_dict())
print("  the <600 days:", [(str(a.date()), int(b)) for a, b in wk[wk < 600].items()][:60])
