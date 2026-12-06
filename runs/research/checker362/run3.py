import pickle, numpy as np, pandas as pd, math
from sim import *
from run2 import row, E, M
pd.set_option("display.width", 250)
rB = pickle.load(open(OUT + "own_r_B0.pkl", "rb")); TB = pickle.load(open(OUT + "own_T_B0.pkl", "rb"))
A = {"eng5": (pickle.load(open(OUT + "own_T_A1_5m.pkl", "rb")), pickle.load(open(OUT + "own_r_A1_5m.pkl", "rb")))}
for od in ("olhc", "fav"): A["1m-" + od] = (pickle.load(open(OUT + f"own_T_A1_{od}.pkl", "rb")), pickle.load(open(OUT + f"own_r_A1_{od}.pkl", "rb")))
def mdd(r): e = (1 + r).cumprod(); return (e / np.maximum.accumulate(np.r_[1.0, e.values])[1:] - 1).min()
print("=== ITEM 6: year by year (compounded calendar-year return %, max drawdown within the year %)")
def yr(r): return pd.DataFrame({"ret": r.groupby(r.index.year).apply(lambda z: (1 + z).prod() - 1) * 100, "dd": r.groupby(r.index.year).apply(mdd) * 100})
Y = yr(rB).add_prefix("B0_")
for k, (T, r) in A.items(): Y = Y.join(yr(r).add_prefix(f"A1{k}_"))
print(Y.round(2).to_string())
for k in A: print(k, "years A1 beats B0 on return:", int((Y[f"A1{k}_ret"] > Y.B0_ret).sum()), "/", len(Y), "| on drawdown (shallower):", int((Y[f"A1{k}_dd"] > Y.B0_dd).sum()), "/", len(Y))
print("=== ITEM 7")
def scale_to_dd(r, target):
    lo, hi = 0.1, 5.0
    for _ in range(60):
        mid = (lo + hi) / 2
        if mdd(r * mid) < target: hi = mid
        else: lo = mid
    return lo
print("B0: ann", round(rB.mean() * 25200, 2), "maxdd", round(mdd(rB) * 100, 2), "ret/dd", round(rB.mean() * 252 / -mdd(rB), 2), "daily vol ann", round(rB.std() * math.sqrt(252) * 100, 2))
for k, (T, r) in A.items():
    s = scale_to_dd(r, mdd(rB)); print(f"A1 {k}: ann", round(r.mean() * 25200, 2), "maxdd", round(mdd(r) * 100, 2), "ret/dd", round(r.mean() * 252 / -mdd(r), 2), "vol", round(r.std() * math.sqrt(252) * 100, 2),
        "| scale to B0 maxdd: x", round(s, 3), "-> ann", round(r.mean() * 25200 * s, 2), "| scale to B0 vol: x", round(rB.std() / r.std(), 3), "-> ann", round(r.mean() * 25200 * rB.std() / r.std(), 2), "| corr with B0", round(np.corrcoef(r, rB)[0, 1], 3))
# top drawdowns
def dds(r, n=3):
    e = (1 + r).cumprod(); d = e / e.cummax() - 1; out = []
    d2 = d.copy()
    for _ in range(n):
        t = d2.idxmin(); pk = e[:t].idxmax(); rec = e[t:][e[t:] >= e[pk]]; end = rec.index[0] if len(rec) else e.index[-1]
        out.append((str(pk.date()), str(t.date()), round(d2.min() * 100, 2))); d2[pk:end] = 0
    return out
print("B0 top drawdowns", dds(rB));
for k, (T, r) in A.items(): print("A1", k, "top drawdowns", dds(r))
# what A1 did during B0's worst drawdown and vice versa
pk, tr, _ = dds(rB, 1)[0]
for k, (T, r) in A.items(): print(f"B0 worst DD window {pk}..{tr}: B0 {((1+rB[pk:tr]).prod()-1)*100:.2f}%  A1 {k} {((1+r[pk:tr]).prod()-1)*100:.2f}%")
# block bootstrap, calendar-month blocks, 2000 resamples
rng = np.random.default_rng(362)
for k, (T, r) in A.items():
    j = pd.concat([rB.rename("b"), r.rename("a")], axis=1).dropna(); per = j.index.to_period("M"); blocks = [g.values for _, g in j.groupby(per)]; nb = len(blocks)
    dm, ddd, dsh, ddb, dda = [], [], [], [], []
    for _ in range(2000):
        z = np.vstack([blocks[i] for i in rng.integers(0, nb, nb)]); b, a = z[:, 0], z[:, 1]
        eb = np.cumprod(1 + b); ea = np.cumprod(1 + a); db = (eb / np.maximum.accumulate(np.r_[1, eb])[1:] - 1).min(); da = (ea / np.maximum.accumulate(np.r_[1, ea])[1:] - 1).min()
        dm.append((a.mean() - b.mean()) * 25200); ddd.append((da - db) * 100); dsh.append((a.mean() / a.std() - b.mean() / b.std()) * math.sqrt(252)); ddb.append(db * 100); dda.append(da * 100)
    dm, ddd, dsh = map(np.array, (dm, ddd, dsh))
    q = lambda v: np.round(np.percentile(v, [2.5, 50, 97.5]), 2).tolist()
    print(f"bootstrap A1 {k} minus B0: annual-return diff pts 2.5/50/97.5% {q(dm)} P(A1>B0) {np.mean(dm > 0):.3f} | maxDD diff pts (positive = A1 shallower) {q(ddd)} P(A1 shallower) {np.mean(ddd > 0):.3f} | Sharpe diff {q(dsh)} P(A1 higher) {np.mean(dsh > 0):.3f} | B0 maxDD dist {q(ddb)} A1 maxDD dist {q(dda)}")
    # stationary-ish alternative: 21-day moving blocks
    v = j.values; n = len(v); L = 21; dm2, dd2 = [], []
    for _ in range(2000):
        st_ = rng.integers(0, n - L, n // L + 1); z = np.vstack([v[s:s + L] for s in st_])[:n]; b, a = z[:, 0], z[:, 1]
        eb = np.cumprod(1 + b); ea = np.cumprod(1 + a); dm2.append((a.mean() - b.mean()) * 25200); dd2.append(((ea / np.maximum.accumulate(np.r_[1, ea])[1:] - 1).min() - (eb / np.maximum.accumulate(np.r_[1, eb])[1:] - 1).min()) * 100)
    print(f"   21-day moving blocks: return diff {q(dm2)}; maxDD diff {q(dd2)} P(A1 shallower) {np.mean(np.array(dd2) > 0):.3f}")
print("=== ITEM 8")
# exit-type breakdown and holding time
for k in ("eng5", "1m-olhc"):
    T = A[k][0]; print(k, T.groupby("why").ret.agg(["count", "mean", "sum"]).assign(mean=lambda z: (z["mean"] * 1e4).round(2), sum=lambda z: (z["sum"] * 100).round(1)).to_dict("index"))
T1 = A["1m-olhc"][0]; TB1 = TB
print("holding minutes (1m path): B0 mean", round((TB1.xi - TB1.ei).mean(), 1), "median", (TB1.xi - TB1.ei).median(), "| A1 mean", round((T1.xi - T1.ei).mean(), 1), "median", (T1.xi - T1.ei).median(),
      "| total minutes in market B0", int((TB1.xi - TB1.ei).sum()), "A1", int((T1.xi - T1.ei).sum()))
print("long/short: B0", TB1.groupby("side").ret.agg(["count", "mean"]).assign(mean=lambda z: (z["mean"] * 1e4).round(2)).to_dict("index"), "A1", T1.groupby("side").ret.agg(["count", "mean"]).assign(mean=lambda z: (z["mean"] * 1e4).round(2)).to_dict("index"))
print("trades per day with trades: B0", round(len(TB1) / TB1.day.nunique(), 2), "days", TB1.day.nunique(), "| A1", round(len(T1) / T1.day.nunique(), 2), "days", T1.day.nunique(), "| max trades in a day A1", T1.groupby("day").size().max(), "B0", TB1.groupby("day").size().max())
# re-entries: A1 trades whose entry follows a stop-out earlier the same day
T1s = T1.sort_values(["day", "ei"]); T1s["prev_why"] = T1s.groupby("day").why.shift(1); T1s["prev_side"] = T1s.groupby("day").side.shift(1)
re = T1s[T1s.prev_why.isin(["hard", "trail", "stop_gap"])]; print("A1 re-entries after a resting-stop exit:", len(re), "same side", int((re.side == re.prev_side).sum()), "mean bp", round(re.ret.mean() * 1e4, 2), "| first trades of the day:", int(T1s.prev_why.isna().sum()), "mean bp", round(T1s[T1s.prev_why.isna()].ret.mean() * 1e4, 2))
TBs = TB1.sort_values(["day", "ei"]); print("B0 first trades of the day", int((~TBs.duplicated('day')).sum()), "later trades", int(TBs.duplicated('day').sum()))
# stop distance
recs = []
for D in DAYS:
    for (m0, m, cl, ub, lb, tw, a_all, a_rth) in D["dec"]: recs.append((D["day"], m, cl, a_all, a_rth, (ub - lb) / 2 / cl if ub == ub else np.nan))
Z = pd.DataFrame(recs, columns=["day", "m", "cl", "a_all", "a_rth", "band"]); Z["S_bp"] = R_EXACT * Z.a_all / Z.cl * 1e4
print("stop distance S at decision times, bp of price: median all", round(Z.S_bp.median(), 1), "| by year", Z.groupby(Z.day.dt.year).S_bp.median().round(1).to_dict())
print("  by time of day (median bp):", Z.groupby("m").S_bp.median().round(1).to_dict())
print("  ATR all-hours vs RTH-only ratio at decisions: median", round((Z.a_all / Z.a_rth).median(), 3), "at 10:00", round((Z[Z.m == 29].a_all / Z[Z.m == 29].a_rth).median(), 3), "| share of decisions with S > 1.5% (live disaster stop):", round((Z.S_bp > 150).mean(), 4))
print("  2024-26 median S bp:", round(Z[Z.day >= "2024-01-01"].S_bp.median(), 1), " (the source: 50 pts on US Tech 100)")
rows = [row("B0", TB, rB)]
T, r = sim("ad", atr_col=7, **M); rows.append(row("A1 1m-olhc, ATR from cash-session bars only", T, r))
T, r = sim("ad", atr_col=7, **E); rows.append(row("A1 eng5, ATR from cash-session bars only", T, r))
T, r = sim("live", brake=False); rows.append(row("B0 no brake", T, r))
T, r = sim("ad", brake=False, **M); rows.append(row("A1 1m-olhc no brake", T, r))
T, r = sim("ad", brake=False, **E); rows.append(row("A1 eng5 no brake", T, r))
T, r = sim("ad", keep_live=True, **E); rows.append(row("A2 eng5 (claimed 3427 / 11.39 / 1.61)", T, r))
T, r = sim("ad", keep_live=True, **M); rows.append(row("A2 1m-olhc", T, r))
print(pd.DataFrame(rows).to_string(index=False))
# half days
hd = set(D["day"] for D in DAYS if D["half"]); print("half-day sessions:", len(hd), "| B0 trades on them", int(TB.day.isin(hd).sum()), "sum ret %", round(TB[TB.day.isin(hd)].ret.sum() * 100, 2), "| A1 trades", int(T1.day.isin(hd).sum()), "sum ret %", round(T1[T1.day.isin(hd)].ret.sum() * 100, 2))
# gap stop fills
g = T1[T1.why == "stop_gap"]; print("A1 1m stop fills at a gapped open:", len(g), "mean bp", round(g.ret.mean() * 1e4, 1), "worst bp", round(g.ret.min() * 1e4, 1))
# excluding best days
for k, r in (("B0", rB), ("A1 1m-olhc", A["1m-olhc"][1]), ("A1 eng5", A["eng5"][1])):
    s = r.sort_values(); print(k, "annual % without the 10 best days:", round(s.iloc[:-10].sum() / len(r) * 25200, 2), "| best day", round(s.iloc[-1] * 100, 2), "worst day", round(s.iloc[0] * 100, 2), "| share of total from top 20 days", round(s.iloc[-20:].sum() / s.sum(), 3))
