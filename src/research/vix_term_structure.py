"""Doc 342 - ORIGINAL IDEA 3 (different field: the options market): the VIX term structure as a panic gauge for the index books.
Where it comes from: normally 3-month implied volatility (VIX3M) is above 1-month (VIX). When investors scramble for near-term protection the curve
inverts (VIX / VIX3M >= 1). Plain reason it could pay: protection buyers are forced, price-insensitive buyers; when the curve un-inverts the forced
buying is over and those who sold them protection unwind hedges, which supports shares. Free daily data from FRED (VIXCLS, VXVCLS; from Dec 2007).
RULES (fixed before the run). ratio = VIX close / VIX3M close on day t; anything decided from it is traded at the close of day t+1 (no look-ahead).
  A. PANIC OVER: first day the ratio is below 1.0 after at least 3 consecutive days at or above 1.0 -> buy the index at the next close, hold 20 trading days.
  B. PANIC STARTS (comparison): first day the ratio is at or above 1.0 after at least 20 days below -> buy at the next close, hold 20 trading days.
  C. CONDITIONER: IBS < 0.2 dip trades (doc 306) split by the ratio on the day BEFORE the entry day: inverted (>= 1.0) against normal.
  Baseline for A and B: every 20-trading-day holding return over the same period.
Markets Nasdaq 100 and S&P 500; periods 2008-15 and 2016-Nov 2026; costs 1 bp + 1.9 bp per night.
REPORT money first: trades, win rate, mean and total per trade, worst trade, per period; then t against the baseline mean."""
import sys, numpy as np, pandas as pd
def fred(n): s = pd.read_csv(f"data_macro/{n}.csv", index_col=0, parse_dates=True).iloc[:, 0]; return pd.to_numeric(s, errors="coerce").dropna()
ratio = (fred("VIXCLS") / fred("VXVCLS")).dropna()
sys.argv = ["x"]; src = open("src/research/published_daily_index.py").read(); exec(src[:src.index("mk = {")])
def load(f):
    d = pd.read_csv(f"data_daily/{f}.csv", index_col=0); d.index = pd.to_datetime(d.index, utc=True).tz_convert(None).normalize(); d = d.astype(float).dropna(); return d[d.high > d.low]
H = 20; rows = []
for nm in ("NDX", "SPX"):
    d = load(nm); c = d.close; rt = ratio.reindex(d.index).ffill(); inv = (rt >= 1.0)
    run_inv = inv.groupby((~inv).cumsum()).cumsum(); run_norm = (~inv).groupby(inv.cumsum()).cumsum()
    A = (~inv) & (run_inv.shift(1) >= 3); B = inv & (run_norm.shift(1) >= 20)
    fwd = c.shift(-1 - H) / c.shift(-1) - 1 - SPREAD - FUND * H
    for lab, sig in (("A panic over", A), ("B panic starts", B)):
        for p0, p1 in (("2008", "2015"), ("2016", "2026")):
            x = fwd[sig][p0:p1].dropna(); base = fwd[p0:p1].dropna()
            # no overlapping positions: skip signals inside a holding period
            keep = []; last = None
            for t in x.index:
                if last is None or d.index.get_loc(t) - d.index.get_loc(last) > H: keep.append(t); last = t
            x = x.loc[keep]
            rows.append(dict(market=nm, rule=lab, period=f"{p0}-{p1}", n=len(x), win=round((x > 0).mean() * 100), mean=round(x.mean() * 100, 2), total=round(x.sum() * 100, 1), worst=round(x.min() * 100, 1) if len(x) else np.nan,
                             baseline_mean=round(base.mean() * 100, 2), t_vs_base=round((x.mean() - base.mean()) / (x.std() / np.sqrt(len(x))), 2) if len(x) > 2 else np.nan))
    e, xf = strategies(d)["IBS < 0.2"]; t = trades(c, e.fillna(False), xf); t["inv"] = inv.shift(1).reindex(t.t0).values
    for p0, p1 in (("2008", "2015"), ("2016", "2026")):
        tt = t[(t.t0 >= p0) & (t.t0 <= p1 + "-12-31")]; a, b = tt.r[tt.inv == True], tt.r[tt.inv == False]
        rows.append(dict(market=nm, rule="C dip trades: inverted / normal", period=f"{p0}-{p1}", n=f"{len(a)} / {len(b)}", win=f"{(a > 0).mean()*100:.0f} / {(b > 0).mean()*100:.0f}", mean=f"{a.mean()*100:+.2f} / {b.mean()*100:+.2f}", total=f"{a.sum()*100:+.0f} / {b.sum()*100:+.0f}", worst=f"{a.min()*100:.1f} / {b.min()*100:.1f}"))
O = pd.DataFrame(rows); pd.set_option("display.width", 250); print(O.to_string(index=False)); O.to_csv("runs/research/vix_term_structure.csv", index=False)
print("\nnow: ratio", round(ratio.iloc[-1], 3), "on", ratio.index[-1].date(), "| days inverted in the last 60:", int((ratio.tail(60) >= 1).sum()))
