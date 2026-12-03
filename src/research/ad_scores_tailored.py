"""Doc 310 - TAILORING THE SCORES TO ONE MARKET (QQQ, true buy/sell flow), with a fixed procedure (DK 3 Dec 16:59: "scores probably need to be tailored to each market").
Same 8 score components as ad_scores.py / ad_scores_qqq.py (4 setup + 4 trigger percentiles of the past 2,000 bars). Candidates = bars where delta sign, candle and
EMA20/50 agree. Target = net directional return over the next 12 bars (1h) from the next bar's open to the close of bar 12, minus cost. No exit tuning.
  TRAIN 2016-2021: ridge regression (standardised inputs, alpha 10) of the target on the 8 components.  -> predicted edge for every candidate bar.
  VALIDATION 2022-2023: choose the entry threshold = the top {50,30,20,10,5}% of TRAIN predictions that gives the best mean net bp (n >= 300).
  TEST 2024-Nov 2026: run ONCE at that threshold, one trade at a time, no entry after 14:55, flat after 12 bars (always inside the same session).
Costs: base 1.3bp, stress 2.5bp round trip. BASELINE on the same test period = the untailored rule (mean of the 4 trigger percentiles >= 60), same hold.
PASS (fixed now): on TEST at base cost mean net bp > 0 with t >= 2.0, AND positive in 2024-25 and in 2026, AND better than the untailored baseline,
AND stress cost still positive. Anything less is a fail. All thresholds are reported; the verdict is only the validation-chosen one."""
import warnings; warnings.filterwarnings("ignore")
import glob, numpy as np, pandas as pd
W = 2000; H = 12
fs = sorted(glob.glob("data_alpaca/flow/QQQ_20*.csv.gz"))
m = pd.concat([pd.read_csv(f, parse_dates=["ts"]) for f in fs]).drop_duplicates("ts").set_index("ts").sort_index(); m.index = pd.to_datetime(m.index, utc=True)
b = m.resample("5min", label="left", closed="left").agg({"open": "first", "high": "max", "low": "min", "close": "last", "vol": "sum", "buy": "sum", "sell": "sum"}).dropna(subset=["open"])
ny = b.index.tz_convert("America/New_York"); mm = ny.hour * 60 + ny.minute; b = b[(mm >= 570) & (mm < 960)]
ny = b.index.tz_convert("America/New_York"); MM = (ny.hour * 60 + ny.minute).values; DAY = np.array(ny.date)
c, h, l, o, v = b.close, b.high, b.low, b.open, b.vol.astype(float); dl = (b.buy - b.sell).astype(float)
tr = np.maximum(h - l, np.maximum((h - c.shift()).abs(), (l - c.shift()).abs())); a = tr.rolling(20).mean().shift(1)
htf = np.sign(c.ewm(span=20, adjust=False).mean() - c.ewm(span=50, adjust=False).mean()).shift(1)
rk = lambda x: x.rolling(W, min_periods=500).rank(pct=True) * 100; p = lambda x: x.shift(1)
rng_ = h - l; loc = ((c - l) / rng_.replace(0, np.nan)).fillna(0.5); side = np.sign(c - o)
parts = [100 - rk(p((h.rolling(20).max() - l.rolling(20).min()) / a)), 100 - rk(p(c.rolling(20).std() / a)),
         100 - rk(p(v.rolling(5).mean() / v.rolling(20).mean())), 100 - rk(p(dl.rolling(10).sum().abs() / v.rolling(10).sum().replace(0, np.nan))),
         rk(v / p(v.rolling(20).mean())), rk((dl / v.replace(0, np.nan)).abs()), rk(rng_ / p(rng_.rolling(20).mean())), rk(np.where(side > 0, loc, 1 - loc) * 1.0 + 0 * c)]
X = pd.concat(parts, axis=1).values; TRIG4 = X[:, 4:].mean(axis=1)
agree = (np.sign(dl.values) == side.values) & (htf.values == side.values) & (side.values != 0)
O_, C_, N = o.values, c.values, len(b); IDX = b.index; S = side.values
ok = agree & np.isfinite(X).all(axis=1) & (MM < 890)                               # no entry after 14:50 so 12 bars stay in-session
ix = np.where(ok)[0]; ix = ix[ix + 1 + H < N]; ix = ix[DAY[ix + 1 + H] == DAY[ix]]
gross = S[ix] * (C_[ix + H] - O_[ix + 1]) / O_[ix + 1] * 1e4                      # bp, before cost; entry next open, exit close of bar i+H
yr = IDX[ix].year.values
tr_m = (yr <= 2021); va_m = (yr >= 2022) & (yr <= 2023); te_m = (yr >= 2024)
mu, sd = X[ix][tr_m].mean(0), X[ix][tr_m].std(0); Z = (X[ix] - mu) / sd
Zt = np.c_[np.ones(tr_m.sum()), Z[tr_m]]; beta = np.linalg.solve(Zt.T @ Zt + 10 * np.eye(Zt.shape[1]), Zt.T @ (gross[tr_m] - 0.0))
pred = np.c_[np.ones(len(ix)), Z] @ beta
print("candidates", len(ix), "train/val/test", tr_m.sum(), va_m.sum(), te_m.sum(), "\nridge weights (std inputs) setup[range,chan,activity,flat] trigger[vol,flow,range,close]:", np.round(beta[1:], 2), "intercept", round(beta[0], 2), flush=True)


def trades(sel, cost):
    out = []; busy = -1
    for k in np.where(sel)[0]:
        i = ix[k]
        if i <= busy: continue
        busy = i + H; out.append((IDX[i], gross[k] - cost))
    return pd.DataFrame(out, columns=["t", "bp"])


tt = lambda x: round(x.bp.mean() / x.bp.std() * np.sqrt(len(x)), 2) if len(x) > 2 else np.nan
qs = (50, 30, 20, 10, 5); thr = {q: np.percentile(pred[tr_m], 100 - q) for q in qs}; vres = {}
for q in qs:
    t = trades(va_m & (pred >= thr[q]), 1.3); vres[q] = (t.bp.mean() if len(t) >= 300 else -9e9, len(t)); print(f"VALIDATION top {q}%: n {len(t)}  bp {t.bp.mean():.2f}  t {tt(t)}")
best = max(vres, key=lambda q: vres[q][0]); print("chosen on validation: top", best, "%\n")
for q in qs:
    t = trades(te_m & (pred >= thr[q]), 1.3); print(f"TEST (all thresholds shown) top {q}%: n {len(t)}  bp {t.bp.mean():.2f}  t {tt(t)}" + ("   <== chosen" if q == best else ""))
tb = trades(te_m & (pred >= thr[best]), 1.3); ts = trades(te_m & (pred >= thr[best]), 2.5)
base_sel = te_m & (TRIG4[ix] >= 60); bb = trades(base_sel, 1.3)
print(f"\nCHOSEN base cost: n {len(tb)} bp {tb.bp.mean():.2f} t {tt(tb)} win {(tb.bp > 0).mean() * 100:.1f}%  | stress: bp {ts.bp.mean():.2f} t {tt(ts)}")
print(f"  by year {tb.groupby(tb.t.dt.year).bp.mean().round(2).to_dict()}")
print(f"UNTAILORED baseline (trigger mean >= 60, same hold, test period): n {len(bb)} bp {bb.bp.mean():.2f} t {tt(bb)}")
y1 = tb[tb.t < "2026-01-01"].bp.mean(); y2 = tb[tb.t >= "2026-01-01"].bp.mean()
ok_ = (tb.bp.mean() > 0) and (tt(tb) >= 2.0) and (y1 > 0) and (y2 > 0) and (tb.bp.mean() > bb.bp.mean()) and (ts.bp.mean() > 0)
print("\nPRE-REGISTERED VERDICT:", "PASS" if ok_ else "FAIL", f"(2024-25 {y1:.2f}, 2026 {y2:.2f})")
