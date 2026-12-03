"""Doc 311 - TAILORING THE SCORES TO NQ (IG US Tech 100 5-min, the market his system was built on) with a fixed procedure (DK 3 Dec 17:02 "Yes try it out").
Same 8 score components as ad_scores.py. Candidates = bars where delta sign, candle and EMA20/50 agree, US cash hours only, entry no later than 14:50 NY.
Target = directional return from the next bar's open to the close of bar i+12 (1h hold), in points, minus cost (each bar's recorded spread + 1.3 pts live slippage; stress = +2.3 more).
  TRAIN 2020-2022: fit three models: (L) ridge on the 8 components; (I) ridge on the 8 + all 28 pairwise products + 8 squares; (T) HistGradientBoosting depth 3, 100 iters, lr 0.05, leaf >= 200.
  VALIDATION 2023-2024: for each model, entry cutoff = the top {50,30,20,10,5}% of that model's VALIDATION predictions; choose the (model, q) with the best mean net points (n >= 300).
  TEST 2025-Nov 2026: that one (model, cutoff from validation) run once, one trade at a time. All combinations are printed; the verdict is only the validation choice.
UNTAILORED BASELINE on TEST: mean of the 4 trigger percentiles >= 60, same hold and cost.
PASS (fixed now): TEST mean net pts > 0 with t >= 2.0 AND positive in 2025 and in 2026 AND better than the untailored baseline AND positive at stress cost.
Anything less is a fail."""
import warnings; warnings.filterwarnings("ignore")
import os, sys, itertools, numpy as np, pandas as pd
sys.path.insert(0, "src"); os.environ.setdefault("QLAB_ROOT", os.getcwd())
src = open("src/ad_stack_gate.py").read(); exec(src[:src.index("R = []")])
W = 2000; H = 12
F = P7.features(d); a = F.atr; v = F.vol.astype(float); dl = F.delta.astype(float); c = F.close; h = F.high; l = F.low; o = F.open
rk = lambda x: x.rolling(W, min_periods=500).rank(pct=True) * 100; p = lambda x: x.shift(1)
rng_ = h - l; loc = ((c - l) / rng_.replace(0, np.nan)).fillna(0.5); side = np.sign(c - o)
parts = [100 - rk(p((h.rolling(20).max() - l.rolling(20).min()) / a)), 100 - rk(p(c.rolling(20).std() / a)),
         100 - rk(p(v.rolling(5).mean() / v.rolling(20).mean())), 100 - rk(p(dl.rolling(10).sum().abs() / v.rolling(10).sum().replace(0, np.nan))),
         rk(v / p(v.rolling(20).mean())), rk((dl / v.replace(0, np.nan)).abs()), rk(rng_ / p(rng_.rolling(20).mean())), rk(np.where(side > 0, loc, 1 - loc) * 1.0 + 0 * c)]
X = pd.concat(parts, axis=1).values; TRIG4 = X[:, 4:].mean(axis=1)
IDX = F.index; nyi = IDX.tz_convert("America/New_York"); MM = (nyi.hour * 60 + nyi.minute).values; DAY = np.array(nyi.date)
cashb = ((MM >= 570) & (MM < 960)); SPRD = d.spread.reindex(IDX).fillna(d.spread.median()).values
agree = (np.sign(dl.values) == side.values) & (F.htf.values == side.values) & (side.values != 0)
O_, C_, N = o.values, c.values, len(F); S = side.values
ok = agree & np.isfinite(X).all(axis=1) & cashb & (MM <= 890) & np.isfinite(a.values)
ix = np.where(ok)[0]; ix = ix[ix + 1 + H < N]
ix = ix[(DAY[ix + 1 + H] == DAY[ix]) & ((IDX[ix + H] - IDX[ix]) <= pd.Timedelta(minutes=5 * H + 10))]        # contiguous, same session
gross = S[ix] * (C_[ix + H] - O_[ix + 1]); cost0 = SPRD[ix + 1] + 1.3; yr = IDX[ix].year.values
tr_m = yr <= 2022; va_m = (yr >= 2023) & (yr <= 2024); te_m = yr >= 2025
Xi = X[ix]; mu, sd = Xi[tr_m].mean(0), Xi[tr_m].std(0); Z = (Xi - mu) / sd
iu = [(i, j) for i in range(8) for j in range(i, 8)]; ZI = np.c_[Z, np.column_stack([Z[:, i] * Z[:, j] for i, j in iu])]
y = gross - cost0                                                                     # net points at base cost, the fit target
def ridge(A, alpha):
    At = np.c_[np.ones(tr_m.sum()), A[tr_m]]; b = np.linalg.solve(At.T @ At + alpha * np.eye(At.shape[1]), At.T @ y[tr_m]); return np.c_[np.ones(len(A)), A] @ b
pred = {"L": ridge(Z, 10.0), "I": ridge(ZI, 100.0)}
try:
    from sklearn.ensemble import HistGradientBoostingRegressor as HGB
    g = HGB(max_depth=3, max_iter=100, learning_rate=0.05, min_samples_leaf=200, random_state=0).fit(Xi[tr_m], y[tr_m]); pred["T"] = g.predict(Xi)
except Exception as e: print("no sklearn trees:", e)
print("candidates", len(ix), "train/val/test", tr_m.sum(), va_m.sum(), te_m.sum(), "models", list(pred), flush=True)


def trades(sel, extra=0.0):
    out = []; busy = -1
    for k in np.where(sel)[0]:
        i = ix[k]
        if i <= busy: continue
        busy = i + H; out.append((IDX[i], gross[k] - cost0[k] - extra))
    return pd.DataFrame(out, columns=["t", "pts"])


tt = lambda x: round(x.pts.mean() / x.pts.std() * np.sqrt(len(x)), 2) if len(x) > 2 else np.nan
qs = (50, 30, 20, 10, 5); cut = {(m, q): np.percentile(pred[m][va_m], 100 - q) for m in pred for q in qs}; vres = {}
for m in pred:
    for q in qs:
        t = trades(va_m & (pred[m] >= cut[(m, q)])); vres[(m, q)] = t.pts.mean() if len(t) >= 300 else -9e9
        print(f"VALIDATION {m} top {q}%: n {len(t)}  pts {t.pts.mean():.2f}  t {tt(t)}")
best = max(vres, key=vres.get); print("\nchosen on validation:", best, "\n")
for m in pred:
    for q in qs:
        t = trades(te_m & (pred[m] >= cut[(m, q)])); print(f"TEST (all shown) {m} top {q}%: n {len(t)}  pts {t.pts.mean():.2f}  t {tt(t)}" + ("   <== chosen" if (m, q) == best else ""))
sel = te_m & (pred[best[0]] >= cut[best]); tb = trades(sel); ts = trades(sel, 2.3); bb = trades(te_m & (TRIG4[ix] >= 60))
print(f"\nCHOSEN base cost: n {len(tb)} pts {tb.pts.mean():.2f} t {tt(tb)} win {(tb.pts > 0).mean() * 100:.1f}% trades/day {len(tb) / len(set(DAY[ix][te_m])):.2f} | stress: pts {ts.pts.mean():.2f} t {tt(ts)}")
print("  by year", tb.groupby(tb.t.dt.year).pts.mean().round(2).to_dict())
print(f"UNTAILORED baseline (trigger mean >= 60): n {len(bb)} pts {bb.pts.mean():.2f} t {tt(bb)}")
y25 = tb[tb.t < "2026-01-01"].pts.mean(); y26 = tb[tb.t >= "2026-01-01"].pts.mean()
okk = (tb.pts.mean() > 0) and (tt(tb) >= 2.0) and (y25 > 0) and (y26 > 0) and (tb.pts.mean() > bb.pts.mean()) and (ts.pts.mean() > 0)
print("\nPRE-REGISTERED VERDICT:", "PASS" if okk else "FAIL", f"(2025 {y25:.2f}, 2026 {y26:.2f})")
