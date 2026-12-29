import numpy as np, pandas as pd, warnings; warnings.filterwarnings("ignore")
from common import *
EARLY = pd.to_datetime(["2016-11-25","2017-07-03","2017-11-24","2018-07-03","2018-11-23","2018-12-24","2019-07-03","2019-11-29","2019-12-24","2020-11-27","2020-12-24",
 "2021-11-26","2022-11-25","2023-07-03","2023-11-24","2024-07-03","2024-11-29","2024-12-24","2025-07-03","2025-11-28","2025-12-24","2026-11-27"])
Q = pd.read_pickle("/tmp/ck518_qqq.pkl"); N = Q[Q.body >= .05].copy(); J = pd.read_pickle("/tmp/ck518_tech.pkl")
print("=== CHECK 6: economics on IG US Tech 100 ===")
print("stop distance, Dukascopy US Tech 100 CFD, points (mean / median) by year: " + ", ".join(f"{y}: {g.risk.mean():.0f}/{g.risk.median():.0f}" for y, g in J[J.body >= .3].groupby(J[J.body >= .3].index.year)))
print("  as bp of price (QQQ, TAKE30) by year: " + ", ".join(f"{y}: {g.riskbp.mean():.0f}" for y, g in N[N.body >= .3].groupby(N[N.body >= .3].index.year)))
print("  2.5 pts round trip as a share of the stop: CFD TAKE30 mean %.3fR; share of TAKE30 days with stop under 20 pts: %.0f%%" % ((2.5 / J[J.body >= .3].risk).mean(), (J[J.body >= .3].risk < 20).mean() * 100))
def book(g, cap=5.0, riskpct=0.01, slip_bp=0.0):
    lev = np.minimum(riskpct / (g.riskbp / 1e4), cap); bp = g.bp - np.where(g.how == "stop", slip_bp, 0); return lev * bp / 1e4, lev
def stats(r, lab, alldays):
    r = r.reindex(alldays).fillna(0); eq = (1 + r).cumprod(); yrs = len(r) / 252; cagr = eq.iloc[-1] ** (1 / yrs) - 1; dd = (eq / eq.cummax() - 1).min(); sh = r.mean() / r.std() * 252 ** .5
    m = (1 + r).groupby(r.index.to_period("M")).prod() - 1; y = (1 + r).groupby(r.index.year).prod() - 1
    return f"  {lab:46s} {cagr:+6.1%} a year | worst fall {dd:6.1%} | Sharpe {sh:+.2f} | worst day {r.min():+.1%} | worst month {m.min():+.1%} | losing years {(y < 0).sum()}/{len(y)} | trades/yr {(r != 0).sum() / yrs:.0f}"
alld = Q.index.union(N.index)
for src, G, costlab in (("QQQ prices, 0.87bp a side", N, ""), ("Dukascopy US Tech 100 CFD, 2.5 pts round trip (2020-26 only)", J, "")):
    print(f"\n {src}: risk 1% of pot a trade, exposure capped at 5x, compounding")
    for lab, m in (("TAKE30", G.body >= .3), ("unfiltered (every non-doji day)", G.body >= .05), ("skipped days only", G.body < .3)):
        g = G[m]; r, lev = book(g)
        for pl, pm in (("2016-22", g.index < "2023"), ("2023-26", g.index >= "2023")):
            if pm.sum() < 50: continue
            ad = G.index[(G.index < "2023") if pl == "2016-22" else (G.index >= "2023")]
            print(stats(r[pm], f"{lab} {pl}", ad) + f" | avg exposure {lev[pm].mean():.1f}x, cap binds {(lev[pm] >= 5).mean():.0%}")
    g = G[G.body >= .3]
    for sl in (1.0, 2.0):
        r, lev = book(g, slip_bp=sl); print("  TAKE30 with %.0fbp slippage on each stop:   " % sl + " ; ".join(f"{pl} " + stats(r[pm], "", G.index[(G.index < "2023") if pl == "2016-22" else (G.index >= "2023")]).split("|")[0].strip() + " (fall " + stats(r[pm], "", G.index[(G.index < "2023") if pl == "2016-22" else (G.index >= "2023")]).split("|")[1].split()[-1] + ")" for pl, pm in (("2016-22", g.index < "2023"), ("2023-26", g.index >= "2023")) if pm.sum() > 50))
g = N[N.body >= .3]; r, lev = book(g)
print("\n  by year, TAKE30 on QQQ prices at 1%% risk / 5x cap: " + ", ".join(f"{y}: {v:+.0%}" for y, v in ((1 + r).groupby(r.index.year).prod() - 1).items()))
r2, _ = book(N); print("  by year, unfiltered:                               " + ", ".join(f"{y}: {v:+.0%}" for y, v in ((1 + r2).groupby(r2.index.year).prod() - 1).items()))
# bootstrap the annual return of TAKE30 2023-26 (months)
rng = np.random.default_rng(3)
for pl, pm in (("2016-22", r.index < "2023"), ("2023-26", r.index >= "2023")):
    x = r[pm]; mo = [v.values for _, v in x.groupby(x.index.to_period("M"))]; out = []
    for _ in range(3000):
        s = np.concatenate([mo[i] for i in rng.integers(0, len(mo), len(mo))]); out.append(np.prod(1 + s) ** (190 / len(s)) - 1)
    print(f"  TAKE30 {pl}: month-bootstrap of the annual return: 5th pct {np.percentile(out, 5):+.0%}, median {np.percentile(out, 50):+.0%}, 95th {np.percentile(out, 95):+.0%}; chance below zero {(np.array(out) < 0).mean():.0%}")

print("\n=== overlap with intraday momentum ===")
g = N[N.body >= .3].copy(); g["holdbp"] = g.hold / g.e * 1e4; g["oc"] = (g["last"] / g.o - 1) * 1e4
print("  TAKE30 daily result v the day's own direction: corr with (candle direction x rest-of-day move) %.2f; with |open-to-close move| %.2f; share of TAKE30 profit made on days the candle direction = the day's open-to-close direction: %.0f%% of days are such, they make %+.1fbp v %+.1fbp on the others"
      % (g.bp.corr(g.holdbp), g.bp.corr(g.oc.abs()), (np.sign(g.oc) == g.sd).mean() * 100, g[np.sign(g.oc) == g.sd].bp.mean(), g[np.sign(g.oc) != g.sd].bp.mean()))
# own noise-momentum on QQQ 1-minute (Zarattini-Aziz-Barbon band + VWAP stop, 1x), daily return
d = load_alpaca("QQQ"); M = matrices(d, "America/New_York", (9, 30), pre=0, n=390, early=EARLY); days = M["days"]
C = pd.DataFrame(M["C"], index=days).ffill(axis=1).values; O = M["O"]; H = M["H"]; L = M["L"]; V = np.nan_to_num(M["V"])
o0 = np.array([row[~np.isnan(row)][0] if (~np.isnan(row)).any() else np.nan for row in O]); mov = np.abs(C / o0[:, None] - 1)
sig = pd.DataFrame(mov).rolling(14, min_periods=14).mean().shift(1).values
lastc = np.array([C[i, M["nsess"][i] - 1] for i in range(len(days))]); pc = np.r_[np.nan, lastc[:-1]]
tp = np.nan_to_num((H + L + M["C"]) / 3); vw = np.cumsum(tp * V, 1) / np.maximum(np.cumsum(V, 1), 1e-9)
nm = np.zeros(len(days)); nmdir = np.zeros(len(days)); COST = 0.87e-4
for i in range(len(days)):
    if np.isnan(sig[i, 30]) or np.isnan(pc[i]) or np.isnan(o0[i]): continue
    ns = M["nsess"][i]; pos = 0; ep = 0.0; ret = 0.0; first = 0
    for m in range(29, ns - 30, 30):
        cl = C[i, m]; ub = max(o0[i], pc[i]) * (1 + sig[i, m]); lb = min(o0[i], pc[i]) * (1 - sig[i, m]); s = 1 if cl > ub else -1 if cl < lb else 0
        nxt = O[i, m + 1] if not np.isnan(O[i, m + 1]) else cl; stopped = 0
        if pos > 0 and cl < max(ub, vw[i, m]): ret += (nxt / ep - 1) - 2 * COST; stopped = 1; pos = 0
        elif pos < 0 and cl > min(lb, vw[i, m]): ret += -(nxt / ep - 1) - 2 * COST; stopped = -1; pos = 0
        if s != 0 and s != pos and s != stopped:
            if pos != 0: ret += pos * (nxt / ep - 1) - 2 * COST
            pos = s; ep = nxt
            if first == 0: first = s
    if pos != 0: ret += pos * (lastc[i] / ep - 1) - 2 * COST
    nm[i] = ret * 1e4; nmdir[i] = first
NM = pd.Series(nm, index=days); ND = pd.Series(nmdir, index=days)
act = NM[NM != 0]; print(f"  own rebuild of the noise-momentum book on QQQ (band + VWAP stop, 1x, same cost): active {len(act)} of {len(NM)} days, {act.mean():+.2f}bp a traded day, {NM.sum() / 100 / (len(NM) / 252):+.1f}% a year at 1x, monthly t {mt(NM):+.1f}; 2023-26 {NM[NM.index >= '2023'].sum() / 100 / ((NM.index >= '2023').sum() / 252):+.1f}% a year")
orb = g.bp.reindex(days).fillna(0); allorb = N.bp.reindex(days).fillna(0)
for lab, m in (("all days 2016-26", slice(None)), ("2016-22", days < "2023"), ("2023-26", days >= "2023")):
    a = orb[m]; b = NM[m]; both = (a != 0) & (b != 0)
    print(f"  {lab:16s} daily corr TAKE30 v noise-momentum: {a.corr(b):+.2f} (unfiltered trade {allorb[m].corr(b):+.2f}); both trade on {both.sum()} days = {both.sum() / (a != 0).sum():.0%} of TAKE30 days, corr on those {a[both].corr(b[both]):+.2f}, same first direction {(np.sign(g.sd.reindex(days)[m][both]) == ND[m][both]).mean():.0%}")
both = (orb != 0) & (NM != 0); only = (orb != 0) & (NM == 0)
print(f"  TAKE30 result on days the noise book also trades: {orb[both].mean():+.2f}bp (n {both.sum()}); on days it does not: {orb[only].mean():+.2f}bp (n {only.sum()}).  2023-26: {orb[both & (days >= '2023')].mean():+.2f}bp / {orb[only & (days >= '2023')].mean():+.2f}bp")
r, _ = ols(orb[orb != 0].values, [NM[orb != 0].values], ["nm"]); a_ = r.coef["const"]; print(f"  TAKE30 regressed on the noise book's same-day result: beta {r.coef['nm']:+.2f} (t {r.t['nm']:+.1f}), what is left over {a_:+.2f}bp a trade (t {r.t['const']:+.2f})")
x = orb[(orb != 0) & (days >= '2023')]; r, _ = ols(x.values, [NM.reindex(x.index).values], ["nm"]); print(f"     2023-26 only: beta {r.coef['nm']:+.2f} (t {r.t['nm']:+.1f}), left over {r.coef['const']:+.2f}bp a trade (t {r.t['const']:+.2f})")
mo = pd.concat([orb.resample("ME").sum(), NM.resample("ME").sum()], axis=1); print(f"  monthly corr {mo.iloc[:, 0].corr(mo.iloc[:, 1]):+.2f}; worst 10 TAKE30 months: noise book made {mo.sort_values(0).iloc[:10, 1].mean():+.0f}bp on average in them (its average month {mo.iloc[:, 1].mean():+.0f}bp)")
# the repo's own NOISEBAND US Tech 100 trade list (Oct 2025 - Nov 2026)
try:
    nb = pd.read_csv(ROOT + "runs/gate/NOISEBAND_US_Tech_100_trades.csv", parse_dates=["t"]); nb["day"] = nb.t.dt.tz_convert("America/New_York").dt.normalize().dt.tz_localize(None); nbd = nb.groupby("day").pts.sum()
    a = orb[(days >= nbd.index[0]) & (days <= nbd.index[-1])]; b = nbd.reindex(a.index).fillna(0); print(f"  repo's own noise-band trade list for US Tech 100 ({nbd.index[0].date()} to {nbd.index[-1].date()}, {len(nb)} trades): daily corr with TAKE30 {a.corr(b):+.2f}; with my rebuild {NM.reindex(a.index).corr(b):+.2f}; both trade on {((a != 0) & (b != 0)).sum()} of {(a != 0).sum()} TAKE30 days")
except Exception as ex: print("  repo noise-band list not usable:", ex)
