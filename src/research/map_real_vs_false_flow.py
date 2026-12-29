"""Doc 515 part 2 - the same hourly up-breaks (runs/research/maps/real_vs_false_breaks.csv), two further questions.
A. ORDER FLOW on the eight coins (Binance hourly taker-buy volume, public): share of the break hour's volume that was aggressive buying; the same over the
   4 and 24 hours before; trade count against usual. Does aggressive buying on the break mark the real ones?
B. ALL FEATURES TOGETHER: a plain logistic model on every at-the-time feature, fitted on one period and scored on the other (both ways), for WIN
   (0.3 of the range further before 0.3 back). AUC 0.50 = no information; 0.55 = slight; 0.60 = useful. Top and bottom third by the model's score reported.
C. The retest facts."""
import numpy as np, pandas as pd, warnings; warnings.filterwarnings("ignore")
from sklearn.linear_model import LogisticRegression; from sklearn.metrics import roc_auc_score; from sklearn.preprocessing import StandardScaler
T = pd.read_csv("runs/research/maps/real_vs_false_breaks.csv"); T["t"] = pd.to_datetime(T.t, utc=True); T["win"] = T.win.astype(float); P1 = T.t < "2024"
for c in ("tbs", "tbs4", "tbs24", "ntr"): T[c] = np.nan
for s in T[T.grp == "crypto"].mkt.unique():
    k = pd.read_csv(f"data_binance/{s}_1h_taker.csv.gz"); k.index = pd.to_datetime(k.t, unit="ms", utc=True); k = k[~k.index.duplicated()].sort_index()
    sh = k.tb / k.v; s4 = k.tb.rolling(4).sum().shift(1) / k.v.rolling(4).sum().shift(1); s24 = k.tb.rolling(24).sum().shift(1) / k.v.rolling(24).sum().shift(1); nt = k.n / k.n.groupby(k.index.hour).transform(lambda x: x.shift(1).rolling(20, min_periods=8).mean())
    m = T.mkt == s; h = T.t[m] - pd.Timedelta(minutes=45)
    for c, x in (("tbs", sh), ("tbs4", s4), ("tbs24", s24), ("ntr", nt)): T.loc[m, c] = x.reindex(h).values
def ln(g): return f"{len(g):4d} | WIN {g.win.mean():4.0%} | REAL {g.real.mean():4.0%} FALSE {g.false.mean():4.0%} | 4d {g.f4.mean():+.2f} | 2020-23 WIN {g[P1[g.index]].win.mean():4.0%} 2024-26 {g[~P1[g.index]].win.mean():4.0%}" if len(g) >= 25 else f"{len(g):4d} (too few)"
G = T[T.grp == "crypto"]; print(f"A. ORDER FLOW, eight coins, {G.tbs.notna().sum()} of {len(G)} hourly up-breaks matched\n  ALL                          {ln(G)}")
def cut(col, edges, labs, title):
    print(f"\n{title}"); b = pd.cut(G[col], edges, labels=labs); [print(f"  {l:28s} {ln(G[b == l])}") for l in labs]
inf = np.inf
cut("tbs", [-inf, 0.5, 0.54, 0.58, 0.62, inf], ["under 50% buying", "50-54%", "54-58%", "58-62%", "over 62%"], "AGGRESSIVE BUYING share of the break hour's volume")
cut("tbs4", [-inf, 0.48, 0.5, 0.52, inf], ["under 48%", "48-50%", "50-52%", "over 52%"], "AGGRESSIVE BUYING share over the 4 hours before the break hour")
cut("tbs24", [-inf, 0.48, 0.495, 0.51, inf], ["under 48%", "48-49.5%", "49.5-51%", "over 51%"], "AGGRESSIVE BUYING share over the 24 hours before")
cut("ntr", [-inf, 1, 1.5, 2.5, 4, inf], ["under usual", "1-1.5x", "1.5-2.5x", "2.5-4x", "over 4x"], "NUMBER OF TRADES in the break hour against the usual for that hour")
F = ["vol", "bar", "clo", "ext", "frm", "base", "tries", "tops", "wid", "age", "d20", "trend", "hold1"]
def model(D, feats, lab):
    D = D.dropna(subset=feats + ["win"]).copy(); D[feats] = D[feats].astype(float).clip(D[feats].astype(float).quantile(0.01), D[feats].astype(float).quantile(0.99), axis=1); p1 = (D.t < "2024").values; out = np.full(len(D), np.nan)
    for tr, te in ((p1, ~p1), (~p1, p1)):
        sc = StandardScaler().fit(D[feats][tr]); m = LogisticRegression(C=0.3, max_iter=500).fit(sc.transform(D[feats][tr]), D.win[tr]); out[te] = m.predict_proba(sc.transform(D[feats][te]))[:, 1]
    a1, a2 = roc_auc_score(D.win[~p1], out[~p1]), roc_auc_score(D.win[p1], out[p1]); D["s"] = out; D["q"] = D.groupby(p1).s.transform(lambda x: pd.qcut(x, 3, labels=False))
    print(f"  {lab:44s} {len(D):4d} events | AUC fit 2020-23, scored 2024-26: {a1:.2f}; fit 2024-26, scored 2020-23: {a2:.2f} | model's top third WIN {D[D.q == 2].win.mean():.0%} (4d {D[D.q == 2].f4.mean():+.2f}), middle {D[D.q == 1].win.mean():.0%}, bottom third {D[D.q == 0].win.mean():.0%} (4d {D[D.q == 0].f4.mean():+.2f})")
print("\nB. ALL FEATURES TOGETHER (scored only on the period the model did not see)")
model(T, [f for f in F if f != "hold1"], "all markets, at the break hour"); model(T, F, "all markets, plus 'next hour held'"); model(G, [f for f in F if f != "hold1"] + ["tbs", "tbs4", "tbs24", "ntr"], "coins, at the break hour, with order flow")
for g in ("index", "metals/oil"): model(T[T.grp == g], [f for f in F if f != "hold1"], f"{g}, at the break hour")
R = T[T.retest != "none in 24h"]; print(f"\nC. RETEST. Of {len(T)} hourly up-breaks, {len(R)} ({len(R) / len(T):.0%}) came back to within 0.05 of the top inside 24 hours: {(R.r_hours <= 1).mean():.0%} of those within the hour, {(R.r_hours <= 4).mean():.0%} within 4 hours.")
N = T[T.retest == "none in 24h"]; print(f"   The {len(N)} that never came back ({len(N) / len(T):.0%}): WIN {N.win.mean():.0%}, 4-day move {N.f4.mean():+.2f} range-heights each = {N.f4.sum() / T.f4.sum():.0%} of the whole 4-day gain of all {len(T)} breaks.")
print(f"   Buying the close of the retest hour instead of the break: WIN {R.r_win.astype(float).mean():.0%}, 4-day {R.r_f4.mean():+.2f}, entry {R.r_ext.mean():+.2f} beyond the top; the break close itself on the same {len(R)}: WIN {R.win.mean():.0%}, 4-day {R.f4.mean():+.2f}, entry {R.ext.mean():+.2f}.")
