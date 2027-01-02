import sys, glob, os
sys.path.insert(0, "/home/claude/qlab/src"); sys.path.insert(0, "/home/claude/qlab/src/research")
import numpy as np, pandas as pd
import paperbook4 as P
import pb4_position_cap as R
DATA = R.DATA
# ---- data sanity
print("DATA SANITY")
for f in sorted(glob.glob(f"{DATA}/*.csv.gz")):
    d = pd.read_csv(f, index_col=0); d.index = pd.to_datetime(d.index, utc=True)
    dup = d.index.duplicated().sum(); mono = d.index.is_monotonic_increasing
    full = pd.date_range(d.index[0], d.index[-1], freq="1h"); miss = len(full) - len(d.index.unique())
    z = (d.volume == 0).sum(); bad = ((d.high < d.low) | (d.close > d.high) | (d.close < d.low) | (d.open > d.high) | (d.open < d.low)).sum()
    r = np.log(d.close).diff().abs(); big = (r > 0.3).sum()
    gaps = d.index.to_series().diff().dt.total_seconds().div(3600); maxgap = gaps.max()
    print(f"{os.path.basename(f)[:-7]:9s} n {len(d):6d} {d.index[0].date()}..{d.index[-1]} dup {dup} mono {mono} missing1h {miss} ({miss/len(full):.1%}) maxgap {maxgap:.0f}h zeroVol {z} badOHLC {bad} |1h ret|>30% {big}")
data = R.load()
# ---- signal time membership / loop check
allt = set(t for s in data for t in data[s][5]); nsig = sum(int(v[4].sum()) for v in data.values())
print("signals", nsig, "all in allt:", all(v[5][i] in allt for v in data.values() for i in np.flatnonzero(v[4])))
print("any signal in first 60 bars:", any(v[4][:60].any() for v in data.values()))
# look-ahead: recompute indicators on truncated data and compare signal at last bar
mism = 0; tested = 0
rng = np.random.default_rng(0)
for s in list(data)[:8]:
    f = f"{DATA}/{s}.csv.gz"; d = pd.read_csv(f, index_col=0); d.index = pd.to_datetime(d.index, utc=True)
    d4 = d.resample("4h", label="left", closed="left").agg({"open": "first", "high": "max", "low": "min", "close": "last", "volume": "sum"}).dropna()
    full = P.indicators(d4)[4]
    for k in rng.choice(np.arange(100, len(d4)), 60, replace=False):
        tr = P.indicators(d4.iloc[:k+1])[4]; tested += 1
        if tr[-1] != full[k] or (tr[:-1] != full[:k]).any(): mism += 1
print(f"truncation look-ahead test: {mism} mismatches of {tested}")

# ---- instrumented run: MTM curve, same-bar entries, window variants
def run(data, cap=20, cluster=None, win=24, incl_same=False):
    ev = sorted((idx[i], s, i) for s, (C, H, L, a, sig, idx) in data.items() for i in np.flatnonzero(sig))
    allt = sorted(set(t for s in data for t in data[s][5]))
    tix = {s: {t: k for k, t in enumerate(data[s][5])} for s in data}
    pos = {}; eq = 1.0; curve = []; mtm = []; trades = []; opened_at = []; ei = 0; last = {}
    for t in allt:
        for s in list(pos):
            k = tix[s].get(t)
            if k is None or k <= pos[s]["i0"]: continue
            C, H, L, a, sig, idx = data[s]; last[s] = C[k]
            row = P.manage(pos[s], H, L, C, k, idx)
            if row:
                pnl = pos[s]["notional"] * row[3]; eq += pnl; trades.append((t, s, row[3], pnl, pos[s]["opened"])); del pos[s]
        while ei < len(ev) and ev[ei][0] <= t:
            tt, s, i = ev[ei]; ei += 1
            assert tt == t
            if s in pos or len(pos) >= cap: continue
            if cluster is not None:
                lo = t - pd.Timedelta(hours=win)
                n = sum(1 for x in opened_at if (lo <= x <= t if incl_same else lo < x < t))
                if n >= cluster: continue
            C = data[s][0]
            pos[s] = {"sym": s, "entry": float(C[i]), "best": float(C[i]), "atr": float(data[s][3][i]), "bars": 0, "opened": t, "shadow": 0, "i0": i, "notional": eq / 20 * 3}
            last[s] = C[i]; opened_at.append(t)
        curve.append((t, eq))
        u = sum(p["notional"] * (p["entry"] / last[s] - 1) for s, p in pos.items())
        mtm.append((t, eq + u))
    return pd.Series(dict(curve)), pd.Series(dict(mtm)), pd.DataFrame(trades, columns=["t", "sym", "ret", "pnl", "opened"])
def st(cv, a, b):
    c = cv[(cv.index >= a) & (cv.index < b)]; c = c / c.iloc[0]
    dd = (c / c.cummax() - 1).min(); m = c.resample("ME").last(); mon = m.pct_change(); mon.iloc[0] = m.iloc[0] - 1
    return c.iloc[-1] - 1, mon.min(), dd, (c.iloc[-1] - 1) / -dd, mon
PER = {"21-23": ("2021", "2024"), "24-26": ("2024", "2027"), "all": ("2021", "2027")}
def line(lab, cv):
    out = []
    for p, ab in PER.items():
        tot, w, dd, rdd, _ = st(cv, *ab); out.append(f"{p}: tot {tot:+.0%} worst {w:+.1%} DD {dd:+.1%} r/DD {rdd:.2f}")
    print(f"{lab:28s}", " | ".join(out))
res = {}
base = run(data, cap=20); res["base"] = base
print("\nREALISED-equity curve (as in script) vs MARK-TO-MARKET")
for lab, kw in [("CAP20", {}), ("CLUSTER3/24h", dict(cluster=3)), ("CAP10", dict(cap=10))]:
    r = run(data, **({"cap": 20} | kw)); res[lab] = r
    line(lab + " realised", r[0]); line(lab + " MTM", r[1])
print("\nCLUSTER SENSITIVITY (MTM and realised), sensitivity only")
for thr in (2, 3, 4):
    for win in (12, 24, 48):
        r = run(data, cap=20, cluster=thr, win=win); line(f"thr{thr} win{win}h realised", r[0]); line(f"thr{thr} win{win}h MTM", r[1])
r = run(data, cap=20, cluster=3, win=24, incl_same=True); line("thr3 24h incl same-bar REAL", r[0]); line("thr3 24h incl same-bar MTM", r[1])
# same-bar bursts in cluster run
tr = res["CLUSTER3/24h"][2]; g = tr.groupby("opened").size(); print("\ncluster run: entry bars with >=3 same-bar opens:", (g >= 3).sum(), "max same-bar", g.max())
# best-3-month removal
print("\nREMOVE BEST 3 MONTHS (realised curve, whole period, compounding product of remaining months)")
for lab in ("base", "CLUSTER3/24h"):
    for kind, cv in (("real", res[lab][0]), ("mtm", res[lab][1])):
        _, _, _, _, mon = st(cv, "2021", "2027"); best = mon.nlargest(3)
        rest = (1 + mon.drop(best.index)).prod() - 1
        print(f"{lab} {kind}: best3 {[(str(i.date())[:7], f'{v:+.0%}') for i, v in best.items()]} total-ex-best3 {rest:+.0%}")
# month-by-month difference concentration
m0 = st(res["base"][1], "2021", "2027")[4]; m1 = st(res["CLUSTER3/24h"][1], "2021", "2027")[4]
dl = (np.log1p(m1) - np.log1p(m0)); print("\nMTM log-return advantage cluster-base: total", round(dl.sum(), 3), "top3 months", dl.nlargest(3).round(3).to_dict(), "ex-top3", round(dl.drop(dl.nlargest(3).index).sum(), 3), "months cluster better", (dl > 0).sum(), "of", len(dl))
for p, (a, b) in (("21-23", ("2021", "2024")), ("24-26", ("2024", "2027"))):
    x = dl[(dl.index >= a) & (dl.index < b)]; print(p, "adv", round(x.sum(), 3), "ex-top3", round(x.drop(x.nlargest(3).index).sum(), 3))
# coin concentration 2021-23
print("\nCOIN P&L 2021-23 (pnl in units of starting equity)")
for lab in ("base", "CLUSTER3/24h"):
    t = res[lab][2]; t = t[(t.t >= "2021") & (t.t < "2024")]
    g = t.groupby("sym").pnl.sum().sort_values(); print(lab, "total", round(g.sum(), 3), "top3", g.tail(3).round(3).to_dict(), "bottom3", g.head(3).round(3).to_dict())
    t2 = res[lab][2]; t2 = t2[t2.t >= "2024"]; g2 = t2.groupby("sym").pnl.sum().sort_values(); print("   24-26 total", round(g2.sum(), 2), "top3", g2.tail(3).round(2).to_dict())
# Dec 2026 episodes
for lab in ("base", "CLUSTER3/24h"):
    t = res[lab][2]; t = t[t.t >= "2026-12-15"]; print(lab, "trades closed from 15 Dec 2026:", len(t), "pnl", round(t.pnl.sum(), 3), "by day", t.groupby(t.t.dt.date).size().to_dict())
