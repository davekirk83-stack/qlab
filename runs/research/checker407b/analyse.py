"""Checker 407b analysis: reproduction, leak tests, decomposition v dip-buying baselines, tradeability, memory robustness."""
import numpy as np, pandas as pd, sys, warnings
warnings.filterwarnings("ignore"); pd.set_option("display.width", 250); pd.set_option("display.max_columns", 40)
SP = sys.argv[1]; R = pd.read_pickle(SP + "/preds.pkl"); P = pd.read_pickle(SP + "/panel_clean.pkl")
FE = ["ret1", "ret5", "ret20", "ret250", "rsi2", "rsi4", "rsi14", "ma200", "ma20", "vol20_250", "ddown", "ibs", "rng10"]
CAL = {d: i for i, d in enumerate(sorted(P.date.unique()))}
def cl_diff(y, x, g):
    """difference of means of y between x==1 and x==0 with cluster-robust t (clusters g)."""
    y = np.asarray(y, float); x = np.asarray(x, float); X = np.column_stack([np.ones(len(y)), x]); b = np.linalg.lstsq(X, y, rcond=None)[0]; e = y - X @ b
    S = pd.DataFrame(X * e[:, None]).groupby(np.asarray(g)).sum().values; bread = np.linalg.inv(X.T @ X); V = bread @ (S.T @ S) @ bread
    return b[1], b[1] / np.sqrt(V[1, 1])
def buckets(Z, key, mode):
    if mode == "exante": return np.where(Z[key] >= Z.q_hi, 4, np.where(Z[key] <= Z.q_lo, 0, 2))
    return Z.groupby("yr")[key].transform(lambda s: pd.qcut(s.rank(method="first"), 5, labels=False)).values
def score(Z, key="pred", mode="yearq", ret="r5"):
    Z = Z.dropna(subset=[ret, key]).copy(); Z["k"] = buckets(Z, key, mode); T = Z[Z.k.isin([0, 4])]; top = (T.k == 4).astype(int)
    ym = T.date.dt.to_period("M").astype(str); d, t_m = cl_diff(T[ret], top, ym); _, t_d = cl_diff(T[ret], top, T.date.astype(str))
    ts = []
    for off in range(5):
        S = T[T.date.map(CAL) % 5 == off]; ts.append(cl_diff(S[ret], (S.k == 4).astype(int), S.date.astype(str))[1])
    dm = Z.groupby(["date", "k"])[ret].mean().unstack(); sp = (dm[4] - dm[0]).dropna(); m = sp.groupby(pd.Grouper(freq="ME")).mean().dropna(); t_orig = m.mean() / m.std() * np.sqrt(len(m))
    yy = T.groupby(["yr", "k"])[ret].mean().unstack(); ys = (yy[4] - yy[0]).dropna()
    return dict(bull=100 * Z[Z.k == 4][ret].mean(), bear=100 * Z[Z.k == 0][ret].mean(), all=100 * Z[ret].mean(), spread=100 * d, t_month_cl=t_m, t_date_cl=t_d, t_nonoverlap=np.mean(ts), t_no_min=np.min(ts), t_orig_stat=t_orig, both_dates=len(sp), yrs_right=f"{int((ys > 0).sum())}/{len(ys)}", n_bull=int((Z.k == 4).sum()), n_bear=int((Z.k == 0).sum()))
def tab(rows): return pd.DataFrame(rows).round(2).to_string(index=False)
def show(title, rows): print("\n" + "=" * 8 + " " + title + "\n" + tab(rows), flush=True)

# ---------- 1. reproduction + memory ----------
rows = []
for model in ("ridge", "gbt"):
    for W in (5, 10, 15, 20, "all"):
        for mode in ("yearq", "exante"): rows.append(dict(model=model, memory=W, fifths=mode, **score(R[(model, "own", W, True)], mode=mode)))
show("1/5. OWN FEATURES ONLY, embargoed, unseen 2003-2026. fifths: yearq = sorted within the test year (as doc 407); exante = boundaries fixed from the training fit", rows)
show("1b. ridge with light penalty (alpha=1), 20y", [dict(model="ridge_light", **score(R[("ridge_light", "own", 20, True)], mode=m), fifths=m) for m in ("yearq", "exante")])
# paired 20y v 5y, and how different the training sets really are
def ls_series(Z, mode="yearq"):
    Z = Z.dropna(subset=["r5"]).copy(); k = buckets(Z, "pred", mode); Z["s"] = np.where(k == 4, 1, np.where(k == 0, -1, 0)); return (Z.s * Z.r5).groupby(Z.date).sum() / 16
print("\n-- paired test: signed (bull minus bear) daily book, memory A minus memory B, monthly-mean t")
for model in ("ridge", "gbt"):
    for a, b in ((20, 5), (20, 10), ("all", 5), (20, "all")):
        dd = (ls_series(R[(model, "own", a, True)]) - ls_series(R[(model, "own", b, True)])); m = dd.groupby(pd.Grouper(freq="ME")).mean(); print(f"   {model} {a} v {b}: diff {1e4*dd.mean():+.2f} bp/day, t {m.mean()/m.std()*np.sqrt(len(m)):+.2f}; corr of predictions {np.corrcoef(R[(model,'own',a,True)].pred, R[(model,'own',b,True)].pred)[0,1]:.2f}")
nt = pd.DataFrame({W: R[("ridge", "own", W, True)].groupby("yr").ntrain.first() for W in (5, 10, 15, 20, "all")}); print("\n-- training rows by test year (data start 2000, usable 2001): 20y is identical to all-history until", int((nt[20] != nt["all"]).idxmax()) if (nt[20] != nt["all"]).any() else "never differs", "\n", nt.T.to_string())
rows = []
for per, (a, b) in {"2003-10": (2003, 2010), "2011-18": (2011, 2018), "2019-26": (2019, 2026), "2022-26": (2022, 2026), "ex 2008-09 & 2020": (0, 0)}.items():
    for model in ("ridge", "gbt"):
        for W in (5, 20):
            Z = R[(model, "own", W, True)]; Z = Z[~Z.yr.isin([2008, 2009, 2020])] if per.startswith("ex") else Z[(Z.yr >= a) & (Z.yr <= b)]
            s = score(Z); rows.append(dict(period=per, model=model, memory=W, **{k: s[k] for k in ("bull", "bear", "all", "spread", "t_month_cl", "t_nonoverlap", "yrs_right")}))
show("1c. by sub-period (yearq fifths)", rows)
Zm = R[("ridge", "own", 20, True)].copy(); Zm["k"] = buckets(Zm, "pred", "yearq"); yy = Zm.groupby(["yr", "k"]).r5.mean().unstack(); print("\n-- ridge 20y: bull minus bear by year (%):", ", ".join(f"{y}:{100*v:+.2f}" for y, v in (yy[4] - yy[0]).items()))

# ---------- 2. look-ahead ----------
rows = []
for model in ("ridge", "gbt"):
    for W in (5, 20):
        for f in ("own", "own+ctx_lag1", "own+ctx_lag0(leak test)"):
            s = score(R[(model, f, W, True)]); rows.append(dict(model=model, memory=W, features=f, **{k: s[k] for k in ("bull", "bear", "spread", "t_month_cl", "t_nonoverlap", "yrs_right")}))
for W in (5, 20):
    s = score(R[("ridge", "own", W, False)]); rows.append(dict(model="ridge", memory=W, features="own, NO embargo", **{k: s[k] for k in ("bull", "bear", "spread", "t_month_cl", "t_nonoverlap", "yrs_right")}))
show("2. LOOK-AHEAD: general-market features lagged one row (safe) v same date label (uses the US close for Asia/Europe); embargo on/off", rows)
rows = []
for grp, names in {"US(4)": ["SPX", "NDX", "DJI", "RUT"], "Europe(8)": ["AEX", "CAC", "DAX", "FTSE", "IBEX", "SMI", "STOXX50"], "Asia-Pac(4)": ["ASX", "HSI", "KOSPI", "N225"], "TSX": ["TSX"]}.items():
    for f in ("own", "own+ctx_lag1", "own+ctx_lag0(leak test)"):
        Z = R[("ridge", f, 20, True)]; s = score(Z[Z.mkt.isin(names)]); rows.append(dict(region=grp, features=f, **{k: s[k] for k in ("bull", "bear", "spread", "t_month_cl", "yrs_right")}))
show("2b. by region, ridge 20y (a same-date leak would show as a jump for Asia/Europe under lag0)", rows)
h = P.groupby("mkt").hour.agg(lambda s: dict(s.value_counts().head(3))); print("\n-- bar timestamp hour (UTC) by market:", dict(h))

# ---------- 3. what is it ----------
Z = R[("ridge", "own", 20, True)].merge(P[["date", "mkt"] + FE], on=["date", "mkt"]); Z["k"] = buckets(Z, "pred", "yearq")
print("\n======== 3. WHAT IS IT (ridge 20y, own features)\n-- average reading in each fifth of the model's calls (0 = most bearish, 4 = most bullish)")
print(Z.groupby("k")[["ret5", "ret20", "rsi2", "rsi4", "rsi14", "ibs", "ma20", "ma200", "vol20_250", "ddown"]].mean().round(2).to_string())
print("-- correlation of the model's call with: " + ", ".join(f"{c} {np.corrcoef(Z.pred, Z[c])[0,1]:+.2f}" for c in FE))
G = R[("gbt", "own", 20, True)].merge(P[["date", "mkt"] + FE], on=["date", "mkt"]); print("-- same for boosted trees: " + ", ".join(f"{c} {np.corrcoef(G.pred, G[c])[0,1]:+.2f}" for c in FE), "| ridge v trees calls corr", round(np.corrcoef(Z.pred, G.pred)[0, 1], 2))
Z["below200"] = (Z.ma200 < 0).astype(int); print(f"-- share of bullish fifth below its 200-day average {100*Z[Z.k==4].below200.mean():.0f}% (all calls {100*Z.below200.mean():.0f}%); bearish fifth {100*Z[Z.k==0].below200.mean():.0f}%")
BL = {"minus 5-day return": -Z.ret5, "RSI(2) low": -Z.rsi2, "RSI(4) low": -Z.rsi4, "IBS low": -Z.ibs, "above 200d (dist)": Z.ma200, "below 200d (dist)": -Z.ma200, "minus 20-day return": -Z.ret20, "high vol (20d/250d)": Z.vol20_250}
rows = [dict(rule="MODEL ridge 20y", **score(Z)), dict(rule="MODEL trees 20y", **score(G))]
for k, v in BL.items(): Z["b"] = v; rows.append(dict(rule=k, **score(Z, key="b")))
Z["b"] = -(Z.rsi2.rank(pct=True) + Z.ret5.rank(pct=True) + Z.ibs.rank(pct=True)); rows.append(dict(rule="simple dip score (RSI2+5d ret+IBS ranks)", **score(Z, key="b")))
for nm, c in (("below 200d (yes v no)", Z.below200 == 1),):
    T = Z.dropna(subset=["r5"]); d, t = cl_diff(T.r5, c[T.index].astype(int), T.date.dt.to_period("M").astype(str)); print(f"-- {nm}: {100*T[c[T.index]].r5.mean():+.2f}% v {100*T[~c[T.index]].r5.mean():+.2f}%, diff {100*d:+.2f}%, t {t:+.2f}")
show("3a. one-line baselines scored the same way (top fifth v bottom fifth of the rule, sorted within year)", rows)
# additivity: model spread inside each fifth of the baseline, and the reverse
def within(Z, outer, inner, ret="r5"):
    Z = Z.dropna(subset=[ret]).copy(); Z["o"] = Z.groupby("yr")[outer].transform(lambda s: pd.qcut(s.rank(method="first"), 5, labels=False)); Z["i"] = Z.groupby(["yr", "o"])[inner].transform(lambda s: pd.qcut(s.rank(method="first"), 5, labels=False))
    out = []
    for o in range(5):
        T = Z[(Z.o == o) & Z.i.isin([0, 4])]; d, t = cl_diff(T[ret], (T.i == 4).astype(int), T.date.dt.to_period("M").astype(str)); out.append(f"{100*d:+.2f}% (t {t:+.1f})")
    T = Z[Z.i.isin([0, 4])]; X = pd.get_dummies(T.o).values.astype(float); y = T[ret].values - X @ np.linalg.lstsq(X, T[ret].values, rcond=None)[0]; d, t = cl_diff(y, (T.i == 4).astype(int), T.date.dt.to_period("M").astype(str))
    return out, 100 * d, t
print("\n-- 3b. ADDITIVE? model's bull-minus-bear INSIDE each fifth of a baseline (fifth 0 .. 4 of the baseline), then pooled")
for nm in ("RSI(2) low", "minus 5-day return", "RSI(4) low"):
    Z["b"] = BL[nm]; o, d, t = within(Z, "b", "pred"); print(f"   model inside {nm:20s}: {' | '.join(o)} || pooled {d:+.2f}% t {t:+.1f}")
    o, d, t = within(Z, "pred", "b"); print(f"   {nm:20s} inside model: {' | '.join(o)} || pooled {d:+.2f}% t {t:+.1f}")
    G["b"] = BL[nm].values; o, d, t = within(G, "b", "pred"); print(f"   trees inside {nm:20s}: {' | '.join(o)} || pooled {d:+.2f}% t {t:+.1f}")
Z["b"] = -(Z.rsi2.rank(pct=True) + Z.ret5.rank(pct=True) + Z.ibs.rank(pct=True)); o, d, t = within(Z, "b", "pred"); print(f"   model inside simple dip score    : {' | '.join(o)} || pooled {d:+.2f}% t {t:+.1f}")
# horse-race regression, month-clustered
def reg(T, cols, ret="r5"):
    T = T.dropna(subset=[ret]); X = np.column_stack([np.ones(len(T))] + [(T[c] - T[c].mean()) / T[c].std() for c in cols]); y = 100 * T[ret].values; b = np.linalg.lstsq(X, y, rcond=None)[0]; e = y - X @ b
    S = pd.DataFrame(X * e[:, None]).groupby(T.date.dt.to_period("M").astype(str).values).sum().values; br = np.linalg.inv(X.T @ X); V = br @ (S.T @ S) @ br; return ", ".join(f"{c} {b[i+1]:+.3f} (t {b[i+1]/np.sqrt(V[i+1,i+1]):+.1f})" for i, c in enumerate(cols))
Z["neg_rsi2"] = -Z.rsi2; Z["neg_ret5"] = -Z.ret5; Z["neg_ibs"] = -Z.ibs; Z["pred_trees"] = G.pred.values
print("-- 3c. horse race, next-5-day % per 1 s.d. of each (month-clustered t):")
for cols in (["pred"], ["neg_rsi2"], ["pred", "neg_rsi2"], ["pred", "neg_rsi2", "neg_ret5", "neg_ibs", "below200", "vol20_250"], ["pred_trees", "neg_rsi2", "neg_ret5", "neg_ibs", "below200", "vol20_250"]): print("   " + reg(Z, cols))
# timing v selection
T = Z.dropna(subset=["r5"]).copy(); T["r5x"] = T.r5 - T.groupby("date").r5.transform("mean"); s1 = score(T, ret="r5x"); dd = T.groupby("date").agg(p=("pred", "mean"), r=("r5", "mean")); dd["yr"] = dd.index.year; dd["k"] = dd.groupby("yr").p.transform(lambda s: pd.qcut(s.rank(method="first"), 5, labels=False))
d, t = cl_diff(dd[dd.k.isin([0, 4])].r, (dd[dd.k.isin([0, 4])].k == 4).astype(int), dd[dd.k.isin([0, 4])].index.to_period("M").astype(str))
print(f"-- 3d. timing v selection: on returns with the same-day all-index average removed, spread {s1['spread']:+.2f}% (t {s1['t_month_cl']:+.1f}); days ranked by the AVERAGE call across indices, equal-weight index basket next 5d: top fifth of days minus bottom {100*d:+.2f}% (t {t:+.1f})")
print(f"   share of bullish-fifth calls falling in 2008-09/2020/2022: {100*Z[Z.k==4].yr.isin([2008,2009,2020,2022]).mean():.0f}% (those years are {100*Z.yr.isin([2008,2009,2020,2022]).mean():.0f}% of all calls)")

# ---------- 4. tradeable ----------
print("\n======== 4. TRADEABLE? long only the bullish fifth (boundary fixed in advance from the training fit), 5-day hold, round trip 0.03% US / 0.06% others")
def trades(Zs, sig, label):
    T = Zs[sig].dropna(subset=["r5", "r5_nextopen"]).copy(); T["cost"] = np.where(T.us, 0.0003, 0.0006); T["net"] = T.r5 - T.cost; T["net_no"] = T.r5_nextopen - T.cost; A = Zs.dropna(subset=["r5"])
    def line(nm, t, a):
        if not len(t): return dict(rule=label, period=nm, trades=0)
        mth = t.groupby(t.date.dt.to_period("M")).net.mean(); ex = t.net - a.r5.mean()
        return dict(rule=label, period=nm, trades=len(t), gross=100 * t.r5.mean(), net_close=100 * t.net.mean(), net_next_open=100 * t.net_no.mean(), hold_5d=100 * a.r5.mean(), edge_v_hold=100 * (t.net.mean() - a.r5.mean()), win=100 * (t.net > 0).mean(), t_edge_cl=(lambda e, g: e.mean() / (np.sqrt((e.groupby(g).sum() ** 2).sum()) / len(e)))(t.net - a.r5.mean(), t.date.dt.to_period("M").astype(str)))
    rows = [line("2003-26", T, A)] + [line(nm, T[(T.yr >= a) & (T.yr <= b)], A[(A.yr >= a) & (A.yr <= b)]) for nm, (a, b) in {"2003-10": (2003, 2010), "2011-18": (2011, 2018), "2019-26": (2019, 2026), "last 5y 2022-26": (2022, 2026)}.items()]
    return rows, T
def book(Zs, sig):
    """each day a fifth of each index's slot follows that day's call for 5 days; equal weight over 16 slots; cost on turnover."""
    W_ = Zs.assign(s=sig.astype(float)).pivot(index="date", columns="mkt", values="s"); r1 = Zs.pivot(index="date", columns="mkt", values="r1"); us = Zs.groupby("mkt").us.first()
    out = {}
    for m in W_:
        s = W_[m].dropna(); pos = s.rolling(5, min_periods=1).sum() / 5; c = (0.0003 if us[m] else 0.0006) / 2; out[m] = pd.DataFrame({"strat": pos * r1[m].reindex(s.index) - c * pos.diff().abs().fillna(pos), "hold": r1[m].reindex(s.index), "pos": pos})
    S = pd.concat(out, axis=1); st = S.xs("strat", axis=1, level=1).fillna(0).sum(axis=1) / 16; ho = S.xs("hold", axis=1, level=1).mean(axis=1); ex = S.xs("pos", axis=1, level=1).fillna(0).sum(axis=1) / 16
    return pd.DataFrame({"strat": st, "hold": ho, "expo": ex}).dropna()
def bookline(B, nm, label):
    f = lambda x: (100 * x.mean() * 252, x.mean() / x.std() * np.sqrt(252), 100 * ((1 + x).cumprod() / (1 + x).cumprod().cummax() - 1).min())
    a, b = f(B.strat), f(B.hold); return dict(rule=label, period=nm, strat_ann=a[0], strat_sharpe=a[1], strat_maxdd=a[2], time_in_mkt=100 * B.expo.mean(), ret_per_unit_expo=a[0] / B.expo.mean() if B.expo.mean() > 0 else np.nan, hold_ann=b[0], hold_sharpe=b[1], hold_maxdd=b[2])
PERS = {"2003-26": (2003, 2026), "2003-10": (2003, 2010), "2011-18": (2011, 2018), "2019-26": (2019, 2026), "last 5y 2022-26": (2022, 2026)}
Zr = R[("ridge", "own", 20, True)].merge(P[["date", "mkt", "rsi2", "ret5"]], on=["date", "mkt"]); Zg = R[("gbt", "own", 20, True)]; Z5 = R[("ridge", "own", 5, True)]
# ex-ante RSI(2) boundary: lowest fifth of RSI(2) over all earlier years
thr = {y: P[(P.date < f"{y}-01-01")].rsi2.quantile(0.2) for y in range(2003, 2027)}; Zr["rsi_thr"] = Zr.yr.map(thr)
sigs = {"model ridge 20y bullish fifth": (Zr, Zr.pred >= Zr.q_hi), "model trees 20y bullish fifth": (Zg, Zg.pred >= Zg.q_hi), "model ridge 5y bullish fifth": (Z5, Z5.pred >= Z5.q_hi), "RSI(2) lowest fifth (one line)": (Zr, Zr.rsi2 <= Zr.rsi_thr), "model bullish AND NOT RSI(2) low": (Zr, (Zr.pred >= Zr.q_hi) & ~(Zr.rsi2 <= Zr.rsi_thr)), "RSI(2) low AND NOT model bullish": (Zr, (Zr.rsi2 <= Zr.rsi_thr) & ~(Zr.pred >= Zr.q_hi)), "both": (Zr, (Zr.rsi2 <= Zr.rsi_thr) & (Zr.pred >= Zr.q_hi))}
rows, brow = [], []
for label, (Zs, sig) in sigs.items():
    r_, T = trades(Zs, sig, label); rows += r_; B = book(Zs, sig)
    for nm, (a, b) in PERS.items(): brow.append(bookline(B[(B.index.year >= a) & (B.index.year <= b)], nm, label))
    if label.startswith("model ridge 20y"):
        py = T.groupby("yr").agg(trades=("net", "size"), net_pct=("net", lambda x: 100 * x.mean())); hy = Zs.dropna(subset=["r5"]).groupby("yr").r5.mean() * 100; by = B.groupby(B.index.year).apply(lambda x: pd.Series({"book%": 100 * ((1 + x.strat).prod() - 1), "hold%": 100 * ((1 + x.hold).prod() - 1), "inmkt%": 100 * x.expo.mean()}))
        print("-- ridge 20y, per year: trades, net % per trade, plain 5-day hold %, then the book's year v holding all 16\n" + pd.concat([py, hy.rename("hold5d_pct"), by], axis=1).round(2).T.to_string())
show("4a. per 5-day trade, % (net_close = in at that close; net_next_open = in at next open; edge_v_hold = net minus the average 5 days of just holding)", rows)
show("4b. as a book: 16 equal slots, each split into five daily tranches, cash earns nothing; annual % after costs v holding all 16", brow)
ov = (Zr.pred >= Zr.q_hi) & (Zr.rsi2 <= Zr.rsi_thr); print(f"-- overlap: {100*ov.sum()/(Zr.pred >= Zr.q_hi).sum():.0f}% of the model's bullish calls are also RSI(2)-lowest-fifth days; model bullish calls are {100*(Zr.pred >= Zr.q_hi).mean():.0f}% of days, RSI(2) low {100*(Zr.rsi2 <= Zr.rsi_thr).mean():.0f}%")
