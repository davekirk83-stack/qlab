"""Doc 502 - the weekly-level fade on four pairs never looked at for it. RULE FIXED BEFORE THE RUN, no choosing: version E1 T2 ALL of
src/research/fx_week_fade.py exactly as written there (sell the first hourly close of the week above last week's high / buy below last week's low, Mon-Thu;
stop half the 4-week average weekly range beyond entry; target half that range back from the level; out by Friday 20:30 UTC; buys pay the spread; 0.005% a
night financing; stops and targets blind 21:00-23:00 UTC). Pairs USDCAD (1.3 pips), NZDUSD (1.8), EURJPY (1.5), GBPJPY (2.5), Dukascopy 2012 - Nov 2026.
PASS = positive after costs in 2012-19 AND in 2020-26, and month-clustered t >= 2 on the whole record. One look, so no luck allowance is needed."""
import warnings; warnings.filterwarnings("ignore")
import numpy as np, pandas as pd, itertools
exec(open("src/research/fx_week_fade.py").read().split('print("loading ten pairs')[0].split('"""', 2)[2])
PIPS = dict(USDCAD=1.3, NZDUSD=1.8, EURJPY=1.5, GBPJPY=2.5)
for p in PIPS:
    d, sc = load(p); sp = PIPS[p] * (0.01 if "JPY" in p else 0.0001); print(f"  {p}: scale {sc:.0f}, last price {d.close.iloc[-1]:.4f}, spread {sp / d.close.iloc[-1] * 1e4:.2f}bp, {d.index[0].date()} to {d.index[-1].date()}", flush=True)
T = pd.DataFrame([r for p in PIPS for r in run(p)], columns=["pair", "t", "E", "T", "S", "net", "bp", "R"]); T["ym"] = T.t.dt.to_period("M"); T = T[(T.E == "E1") & (T["T"] == "T2") & (T.S == "ALL")]
def st(x):
    m = x.groupby("ym").bp.sum(); return f"{len(x):5d} {x.bp.mean():+6.1f}bp {x.R.mean():+.3f}R win {(x.bp > 0).mean():.0%} t {m.mean() / m.std() * len(m) ** .5:+.1f} total {x.bp.sum():+.0f}bp"
for lab, v in (("after costs ", T[T.net]), ("before costs", T[~T.net])):
    print(f"{lab}  2012-19: {st(v[v.t < '2020'])}\n{'':12s}  2020-26: {st(v[v.t >= '2020'])}\n{'':12s}  all    : {st(v)}")
n = T[T.net]; a, b = n[n.t < "2020"], n[n.t >= "2020"]; m = n.groupby("ym").bp.sum(); tt = m.mean() / m.std() * len(m) ** .5
print("VERDICT:", "PASS" if a.bp.mean() > 0 and b.bp.mean() > 0 and tt >= 2 else "NOT A PASS", f"(month-t {tt:+.1f})")
print("by pair: " + ", ".join(f"{p} {g.bp.mean():+.1f}bp ({len(g)}; 2012-19 {g[g.t < '2020'].bp.mean():+.1f}, 2020-26 {g[g.t >= '2020'].bp.mean():+.1f})" for p, g in n.groupby("pair")))
print("by year: " + ", ".join(f"{y} {g.bp.mean():+.1f}" for y, g in n.groupby(n.t.dt.year)))
