import numpy as np, pandas as pd, warnings; warnings.filterwarnings("ignore")
from common import *
EARLY = pd.to_datetime(["2016-11-25","2017-07-03","2017-11-24","2018-07-03","2018-11-23","2018-12-24","2019-07-03","2019-11-29","2019-12-24","2020-11-27","2020-12-24",
 "2021-11-26","2022-11-25","2023-07-03","2023-11-24","2024-07-03","2024-11-29","2024-12-24","2025-07-03","2025-11-28","2025-12-24","2026-11-27"])
def ln(g):
    if len(g) < 20: return f"{len(g):5d} (too few)"
    a = g[g.index < "2023"]; b = g[g.index >= "2023"]
    return f"{len(g):5d} | {g.bp.mean():+6.2f}bp {g.R.mean():+.3f}R won {(g.R > 0).mean():3.0%} | to 2022 {a.bp.mean():+6.2f}bp {a.R.mean():+.3f}R | 2023-26 {b.bp.mean():+6.2f}bp {b.R.mean():+.3f}R (n {len(b)}) | mt {mt(g.bp):+.1f}"
def report(name, T, note=""):
    N = T[T.body >= 0.05]; a = N[N.body >= .3]; b = N[N.body < .3]; dR, tR = welch(a.R, b.R); db, tb = welch(a.bp, b.bp)
    print(f"\n{name}  {N.index[0].date()} to {N.index[-1].date()}  {note}  avg stop distance {N.riskbp.mean():.1f}bp" + (f" = {N.risk.mean():.1f} pts" if "pts" in N else ""))
    print("  every non-doji day ", ln(N)); print("  skipped (5-30%)    ", ln(b)); print("  TAKE30             ", ln(a)); print("  body > 85%         ", ln(N[N.body > .85]))
    print(f"  taken minus skipped: {db:+.2f}bp (t {tb:+.2f}), {dR:+.3f}R (t {tR:+.2f});  no-stop gross move in candle direction: taken {(a.hold / a.e * 1e4).mean():+.2f}bp, skipped {(b.hold / b.e * 1e4).mean():+.2f}bp")
    N = N.copy(); N["mkt"] = name; return N
res = {}
print("=== CHECK 5: markets it was not found on ===")
for sym, c in (("SPY", 0.5), ("IWM", 1.5), ("TQQQ", 2.6)):
    M = matrices(load_alpaca(sym), "America/New_York", (9, 30), early=EARLY); res[sym] = report(sym + " (Alpaca)", cost_bp(trade(M), c), f"cost {c}bp a side")
Q = pd.read_pickle("/tmp/ck518_qqq.pkl"); Q = Q[Q.body >= .05]
print("\n--- Dukascopy index CFDs (bid prices; cost in points round trip) ---")
SPEC = [("USATECHIDXUSD", "America/New_York", (9, 30), 390, 2.5, EARLY), ("USA500IDXUSD", "America/New_York", (9, 30), 390, 0.7, EARLY), ("USA30IDXUSD", "America/New_York", (9, 30), 390, 4.0, EARLY),
        ("USSC2000IDXUSD", "America/New_York", (9, 30), 390, 1.5, EARLY), ("DEUIDXEUR", "Europe/Berlin", (9, 0), 510, 3.0, None), ("GBRIDXGBP", "Europe/London", (8, 0), 510, 1.5, None)]
for sym, tz, op, n, sp, early in SPEC:
    d = load_dukas(sym); M = matrices(d, tz, op, pre=30, n=n, early=early)
    sess = M["C"][:, 30:]; cnt = (~np.isnan(sess)).sum(1); ok5 = ~np.isnan(M["C"][:, 30:36]).any(1)
    # timezone sanity: the open minute should be the day's most active 1-minute range before/after
    rg = np.nanmedian((M["H"] - M["L"]) / M["C"], axis=0) * 1e4
    T = cost_pts(trade(M), sp)
    print(f"\n[{sym}] weekdays with any bar {len(cnt)}, usable sessions {len(T)} ; median 1-min range bp: minute before open {rg[29]:.1f}, open minute {rg[30]:.1f}, +1 {rg[31]:.1f}; spread {sp} pts = {(sp / T.e).mean() * 1e4:.2f}bp round trip on average")
    res[sym] = report(sym, T, f"cost {sp} pts round trip")
    if sym == "USATECHIDXUSD":
        j = res[sym].join(Q[["sd", "body", "bp", "R"]], rsuffix="_q", how="inner")
        print(f"  v QQQ same days (n {len(j)}): direction agrees {(j.sd == j.sd_q).mean():.1%}; body corr {j.body.corr(j.body_q):.2f}; TAKE30 flag agrees {((j.body >= .3) == (j.body_q >= .3)).mean():.1%}; result corr bp {j.bp.corr(j.bp_q):.2f}")
        for lab, m in (("CFD trade, filtered by QQQ's body: taken", j.body_q >= .3), ("CFD trade, filtered by QQQ's body: skipped", j.body_q < .3), ("both say take", (j.body >= .3) & (j.body_q >= .3)), ("both say skip", (j.body < .3) & (j.body_q < .3)), ("they disagree", (j.body >= .3) != (j.body_q >= .3))):
            print(f"    {lab:44s} {ln(j[m])}")
        qq = Q[Q.index >= j.index[0]]; print(f"    QQQ itself over the same span (2020-26): all {qq.bp.mean():+.2f}bp, TAKE30 {qq[qq.body >= .3].bp.mean():+.2f}bp, skipped {qq[qq.body < .3].bp.mean():+.2f}bp (n {len(qq)})")
        j.to_pickle("/tmp/ck518_tech.pkl")
print("\n--- summary: taken minus skipped, by market ---")
rows = []
for k, N in res.items():
    a = N[N.body >= .3]; b = N[N.body < .3]; db, tb = welch(a.bp, b.bp); dR, tR = welch(a.R, b.R)
    a2 = a[a.index >= "2023"]; b2 = b[b.index >= "2023"]; a1 = a[a.index < "2023"]; b1 = b[b.index < "2023"]
    print(f"  {k:16s} all {N.bp.mean():+6.2f}bp | TAKE30 {a.bp.mean():+6.2f} | skipped {b.bp.mean():+6.2f} | diff {db:+6.2f}bp (t {tb:+.2f}) {dR:+.3f}R (t {tR:+.2f}) | diff to 2022 {a1.bp.mean() - b1.bp.mean():+6.2f}bp, 2023-26 {a2.bp.mean() - b2.bp.mean():+6.2f}bp | >85%: {N[N.body > .85].bp.mean():+6.2f}bp")
# pooled independent-ish sets
def pooled(keys, lab):
    P = pd.concat([res[k] for k in keys]); a = P[P.body >= .3]; b = P[P.body < .3]
    # cluster by day: average the markets per day first
    da = a.groupby(level=0).bp.mean(); dbb = b.groupby(level=0).bp.mean(); d, t = welch(da, dbb); dr, tr = welch(a.groupby(level=0).R.mean(), b.groupby(level=0).R.mean())
    print(f"  pooled {lab}: taken {a.bp.mean():+.2f}bp, skipped {b.bp.mean():+.2f}bp, diff {a.bp.mean() - b.bp.mean():+.2f}bp (day-clustered t {t:+.2f}); R diff {a.R.mean() - b.R.mean():+.3f} (t {tr:+.2f}); body deciles pooled bp: " + " ".join(f"{x:+.1f}" for x in P.groupby(pd.qcut(P.body, 5, labels=False)).bp.mean()))
pooled(["SPY", "IWM"], "SPY+IWM (US, same days as QQQ)"); pooled(["USA500IDXUSD", "USA30IDXUSD", "USSC2000IDXUSD"], "Dukascopy US 500/Wall St/Russell"); pooled(["DEUIDXEUR", "GBRIDXGBP"], "DAX+FTSE (the only non-US, most independent)")
# dependence of the unseen US markets on QQQ
for k in ("SPY", "IWM"):
    j = res[k].join(Q[["bp", "body", "sd"]], rsuffix="_q", how="inner"); print(f"  {k} v QQQ same day: result corr {j.bp.corr(j.bp_q):.2f}, same direction {(j.sd == j.sd_q).mean():.0%}, body corr {j.body.corr(j.body_q):.2f}, skip flag agrees {((j.body < .3) == (j.body_q < .3)).mean():.0%}")
