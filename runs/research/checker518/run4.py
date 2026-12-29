import numpy as np, pandas as pd, warnings; warnings.filterwarnings("ignore")
from common import *
T = pd.read_pickle("/tmp/ck518_qqq.pkl"); N = T[(T.body >= 0.05) & T.rr.notna() & T.vix.notna() & T.gap.notna()].copy()
N["ag"] = N.gap.abs(); N["cposs"] = (N.cpos > 0).astype(float); N["lrr"] = np.log(N.rr); N["lvr"] = np.log(N.vr); N["holdbp"] = N.hold / N.e * 1e4 - 1.74
def z(s): return (s - s.mean()) / s.std()
print("=== CHECK 4: is it the body, or something simpler? (QQQ non-doji days, n %d) ===" % len(N))
print("correlations of body share with: " + ", ".join(f"{c} {N.body.corr(N[c]):+.2f}" for c in ("bodyz", "bodybp", "rr", "riskbp", "gapwith", "cposs", "vr", "vix", "ag")))
feats = ["body", "bodyz", "lrr", "gapwith", "cposs", "ag", "lvr", "vix"]
for y in ("bp", "R", "holdbp"):
    for lab, g in (("all", N), ("2016-22", N[N.index < "2023"]), ("2023-26", N[N.index >= "2023"])):
        r1, _ = ols(g[y], [z(g.body)], ["body"]); r, r2 = ols(g[y], [z(g[f]) for f in feats], feats)
        print(f"  {y:6s} {lab:8s} body alone: {r1.coef['body']:+.3f} (t {r1.t['body']:+.2f}) | with the rest: " + ", ".join(f"{f} {r.coef[f]:+.3f} (t {r.t[f]:+.2f})" for f in feats) + f" | R2 {r2:.4f}")
print("  (coefficients are the change in the result for a one-standard-deviation change of the feature)")
print("\n  two-way: body rule inside thirds of other things (bp after cost: taken / skipped, n skipped)")
for col, lab in (("rr", "candle size v 14-day avg"), ("bodyz", "body SIZE v usual range"), ("vr", "volume v usual"), ("vix", "VIX"), ("ag", "gap size")):
    q = pd.qcut(N[col], 3, labels=["low", "mid", "high"]); out = []
    for l in ("low", "mid", "high"):
        g = N[q == l]; a = g[g.body >= .3]; b = g[g.body < .3]; out.append(f"{l}: {a.bp.mean():+.2f} / {b.bp.mean():+.2f} (n {len(b)})")
    print(f"    {lab:26s} " + " | ".join(out))
for col, lab in (("gapwith", "candle with the gap"), ("cposs", "candle closed beyond yesterday's close, trade side")):
    out = []
    for vv in (1, 0):
        g = N[N[col] == vv]; a = g[g.body >= .3]; b = g[g.body < .3]; out.append(f"{'yes' if vv else 'no'}: {a.bp.mean():+.2f} / {b.bp.mean():+.2f} (n {len(b)})")
    print(f"    {lab:26s} " + " | ".join(out))
print("\n  simpler rules skipping the same share of days (25%): result of taken / skipped in bp, [2023-26 taken / skipped]")
k = (N.body < .3).mean()
for col, lab in (("body", "body share (the rule)"), ("bodyz", "body size v usual first-candle range"), ("bodybp", "body size in bp"), ("rr", "candle range v usual (skip smallest)"), ("vr", "volume v usual (skip lowest)")):
    thr = N[col].quantile(k); a = N[N[col] >= thr]; b = N[N[col] < thr]; d, t = welch(a.bp, b.bp)
    print(f"    {lab:38s} {a.bp.mean():+.2f} / {b.bp.mean():+.2f} (t {t:+.2f}) [{a[a.index >= '2023'].bp.mean():+.2f} / {b[b.index >= '2023'].bp.mean():+.2f}]  R: {a.R.mean():+.3f} / {b.R.mean():+.3f}")
for lab, m in (("candle agrees with gap", N.gapwith == 1), ("candle closed beyond yesterday's close", N.cposs == 1)):
    a = N[m]; b = N[~m]; d, t = welch(a.bp, b.bp); print(f"    {lab:38s} {a.bp.mean():+.2f} / {b.bp.mean():+.2f} (t {t:+.2f}) [{a[a.index >= '2023'].bp.mean():+.2f} / {b[b.index >= '2023'].bp.mean():+.2f}]  n taken {len(a)}")
# mechanical part: where the entry sits. For a long, risk = e - low. Low-body candle => entry mid-range.
N["riskshare"] = N.risk / N.rng
print("\n  entry position: stop distance as share of candle range by body bucket: " + ", ".join(f"{l} {N[m].riskshare.mean():.2f} (risk {N[m].riskbp.mean():.0f}bp, stopped {(N[m].how == 'stop').mean():.0%})" for l, m in (("<30%", N.body < .3), ("30-60", (N.body >= .3) & (N.body < .6)), ("60-85", (N.body >= .6) & (N.body <= .85)), (">85", N.body > .85))))
r, _ = ols(N.bp, [z(N.body), z(N.riskbp)], ["body", "riskbp"]); print(f"  bp on body + stop distance: body {r.coef['body']:+.3f} (t {r.t['body']:+.2f}), stop distance {r.coef['riskbp']:+.3f} (t {r.t['riskbp']:+.2f})")
# direction information: does the candle's direction predict the rest of day (no stop), by body
print("  no stop, gross: rest-of-day move in candle direction, bp (t): " + ", ".join(f"{l} {(N[m].holdbp + 1.74).mean():+.1f} ({(N[m].holdbp + 1.74).mean() / (N[m].holdbp.std() / len(N[m]) ** .5):+.1f})" for l, m in (("<30%", N.body < .3), ("30-60", (N.body >= .3) & (N.body < .6)), ("60-85", (N.body >= .6) & (N.body <= .85)), (">85", N.body > .85))))
N["yr"] = N.index.year; print("  skipped days, no stop gross bp by year: " + ", ".join(f"{y}:{v:+.0f}" for y, v in (N[N.body < .3].holdbp + 1.74).groupby(N[N.body < .3].yr).mean().items()))
