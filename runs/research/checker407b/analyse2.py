"""Checker 407b supplement: what the doc-407 statistic (within-date spread on dates where both fifths are present) is really measuring."""
import numpy as np, pandas as pd, sys, warnings
warnings.filterwarnings("ignore"); pd.set_option("display.width", 250)
SP = sys.argv[1]; R = pd.read_pickle(SP + "/preds.pkl"); P = pd.read_pickle(SP + "/panel_clean.pkl")
REG = {"SPX": "US", "NDX": "US", "DJI": "US", "RUT": "US", "TSX": "US", "ASX": "Asia", "HSI": "Asia", "KOSPI": "Asia", "N225": "Asia"}
def mt(s): m = s.groupby(pd.Grouper(freq="ME")).mean().dropna(); return m.mean() / m.std() * np.sqrt(len(m))
def clt(y, g): s = pd.Series(np.asarray(y)).groupby(np.asarray(g)).sum(); return np.mean(y) / (np.sqrt((s ** 2).sum()) / len(y))
def q5(Z, key="pred"): return Z.groupby("yr")[key].transform(lambda s: pd.qcut(s.rank(method="first"), 5, labels=False))
def within_date(Z, ret="r5"):
    dm = Z.groupby(["date", "k"])[ret].mean().unstack(); sp = (dm[4] - dm[0]).dropna(); ys = sp.groupby(sp.index.year).mean(); return 100 * sp.mean(), mt(sp), len(sp), f"{int((ys>0).sum())}/{len(ys)}", sp
print("A. THE DOC-407 STATISTIC v THE POOLED ONE (unseen 2003-26)")
rows = []
for key in [("ridge", "own", 5, True), ("ridge", "own", 20, True), ("ridge", "own+ctx_lag1", 5, True), ("ridge", "own+ctx_lag1", 20, True), ("gbt", "own", 5, True), ("gbt", "own", 20, True), ("gbt", "own+ctx_lag1", 5, True), ("gbt", "own+ctx_lag1", 20, True)]:
    Z = R[key].dropna(subset=["r5"]).copy(); Z["k"] = q5(Z); Z["reg"] = Z.mkt.map(REG).fillna("Europe"); a = within_date(Z); nd = Z.date.nunique()
    one = Z.groupby("date").k.agg(lambda s: (s == 4).any() != (s == 0).any()); T = Z[Z.date.isin(one[one].index)]      # dates with only one side present
    row = dict(model=key[0], feats=key[1], memory=key[2], pooled_bull=100 * Z[Z.k == 4].r5.mean(), pooled_bear=100 * Z[Z.k == 0].r5.mean(), within_date_spread=a[0], t_doc_stat=a[1], dates_used=f"{a[2]}/{nd}", yrs=a[3],
               bull_on_one_sided_dates=100 * T[T.k == 4].r5.mean(), bear_on_one_sided_dates=100 * T[T.k == 0].r5.mean())
    # same statistic inside one time zone only (closes simultaneous) and across zones
    parts = []
    for rg in ("US", "Europe", "Asia"):
        b = within_date(Z[Z.reg == rg]); row[f"{rg}_only"] = f"{b[0]:+.2f} t{b[1]:+.1f}"; parts.append(b[4])
    Z["r5x"] = Z.r5 - Z.groupby(["date", "reg"]).r5.transform("mean"); c = within_date(Z, "r5x"); row["zone_avg_removed"] = f"{c[0]:+.2f} t{c[1]:+.1f}"
    rows.append(row)
print(pd.DataFrame(rows).round(2).to_string(index=False))
print("\nB. STALE CLOSES: the same within-date statistic with the entry delayed one day (target = close t+1 to close t+6), so every market has seen every other market's close")
Pn = P.sort_values(["mkt", "date"]).copy(); Pn["r5_d1"] = Pn.groupby("mkt").r5.shift(-1)
for key in [("ridge", "own", 20, True), ("ridge", "own+ctx_lag1", 20, True), ("gbt", "own", 5, True), ("ridge", "own+ctx_lag1", 5, True)]:
    Z = R[key].merge(Pn[["date", "mkt", "r5_d1"]], on=["date", "mkt"]).dropna(subset=["r5", "r5_d1"]); Z["k"] = q5(Z); a = within_date(Z); b = within_date(Z, "r5_d1")
    print(f"   {key[0]} {key[1]} {key[2]}y: same close {a[0]:+.3f}% t {a[1]:+.1f} | one day later {b[0]:+.3f}% t {b[1]:+.1f} | pooled one day later: bull {100*Z[Z.k==4].r5_d1.mean():+.2f}% v bear {100*Z[Z.k==0].r5_d1.mean():+.2f}%")
print("\nC. BASELINES WITH BOUNDARIES FIXED IN ADVANCE (fifths of the rule taken from all earlier years, not from the year being tested)")
FE = ["ret5", "rsi2", "rsi4", "ma200", "vol20_250", "ibs", "ret20"]; Z = R[("ridge", "own", 20, True)].merge(P[["date", "mkt"] + FE], on=["date", "mkt"]).dropna(subset=["r5"]); ym = Z.date.dt.to_period("M").astype(str)
def exante(col, sign):
    lo = {y: (sign * P[P.date < f"{y}-01-01"][col]).quantile(0.2) for y in range(2003, 2027)}; hi = {y: (sign * P[P.date < f"{y}-01-01"][col]).quantile(0.8) for y in range(2003, 2027)}
    v = sign * Z[col]; return np.where(v >= Z.yr.map(hi), 4, np.where(v <= Z.yr.map(lo), 0, 2))
def line(nm, k):
    top, bot = Z[k == 4], Z[k == 0]; T = Z[(k == 4) | (k == 0)]; x = (k[(k == 4) | (k == 0)] == 4).astype(float); y = T.r5.values; X = np.column_stack([np.ones(len(y)), x]); b = np.linalg.lstsq(X, y, rcond=None)[0]; e = y - X @ b
    S = pd.DataFrame(X * e[:, None]).groupby(T.date.dt.to_period("M").astype(str).values).sum().values; br = np.linalg.inv(X.T @ X); V = br @ (S.T @ S) @ br
    yy = pd.DataFrame({"t": top.groupby("yr").r5.mean(), "b": bot.groupby("yr").r5.mean()}).dropna(); ex = top.r5 - Z.r5.mean(); te = clt(ex.values, top.date.dt.to_period("M").astype(str).values)
    return dict(rule=nm, bull=100 * top.r5.mean(), bear=100 * bot.r5.mean(), all=100 * Z.r5.mean(), spread=100 * b[1], t_month_cl=b[1] / np.sqrt(V[1, 1]), yrs_right=f"{int((yy.t>yy.b).sum())}/{len(yy)}", bull_minus_all=100 * ex.mean(), t_bull_v_all=te, n_bull=len(top), n_bear=len(bot))
rows = [line("MODEL ridge 20y own (training-fit boundaries)", np.where(Z.pred >= Z.q_hi, 4, np.where(Z.pred <= Z.q_lo, 0, 2)))]
for key, nm in ((("gbt", "own", 20, True), "MODEL trees 20y own"), (("ridge", "own+ctx_lag1", 20, True), "MODEL ridge 20y +market"), (("ridge", "own+ctx_lag1", 5, True), "MODEL ridge 5y +market"), (("gbt", "own+ctx_lag1", 5, True), "MODEL trees 5y +market"), (("gbt", "own", 5, True), "MODEL trees 5y own")):
    G = R[key].dropna(subset=["r5"]); assert (G.date.values == Z.date.values).all(); rows.append(line(nm, np.where(G.pred.values >= G.q_hi.values, 4, np.where(G.pred.values <= G.q_lo.values, 0, 2))))
for nm, col, s in (("minus 5-day return", "ret5", -1), ("RSI(2) low", "rsi2", -1), ("RSI(4) low", "rsi4", -1), ("IBS low", "ibs", -1), ("minus 20-day return", "ret20", -1), ("far below 200d v far above", "ma200", -1), ("high vol v low vol", "vol20_250", 1)): rows.append(line(nm, exante(col, s)))
print(pd.DataFrame(rows).round(2).to_string(index=False))
print("\nD. DOES ANY MODEL ADD TO RSI(4)-LOW? model's bullish-fifth calls split by whether RSI(4) is also in its lowest fifth (all boundaries fixed in advance); net of nothing, % per 5 days")
kb = exante("rsi4", -1)
for key in [("ridge", "own", 20, True), ("gbt", "own", 20, True), ("ridge", "own+ctx_lag1", 5, True), ("gbt", "own+ctx_lag1", 5, True), ("gbt", "own", 5, True)]:
    G = R[key].dropna(subset=["r5"]); mb = (G.pred.values >= G.q_hi.values); r = Z.r5.values; g = ym.values
    f = lambda m: f"{100*r[m].mean():+.2f}% (n {m.sum()}, t v all {clt(r[m]-r.mean(), g[m]):+.1f})"
    print(f"   {key[0]} {key[1]} {key[2]}y | model bullish & RSI4 low: {f(mb&(kb==4))} | model bullish, RSI4 not low: {f(mb&(kb!=4))} | RSI4 low, model not bullish: {f(~mb&(kb==4))} | neither: {f(~mb&(kb!=4))}")
