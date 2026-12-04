"""Doc 335 - copying Nancy Pelosi's disclosed purchases (DK 4 Dec 12:20-12:21: "stock cloning of nancy pelosi / US government figures ... We could do the same, and then
sell once a basic profit has been made"). Data: data_congress/pelosi_P000197_2026-12-04.json (Alpha Vantage congressional-trades feed: trade date, filing date, size).
RULES (fixed before running):
  Signal  : every disclosed BUY with a ticker, shares or options (an option buy is copied as the underlying share). Lines for one ticker filed the same day = one signal.
  Entry   : the close of the first trading day AFTER the filing date (the filing is public by then).
  Exits   : (a) DK's rule: sell at +15% (filled when a day's high reaches it), otherwise after 12 months; also +10% and +25%;  (b) plain holds of 3, 6 and 12 months.
  Compare : the Nasdaq-100 tracker (QQQ) and S&P 500 tracker (SPY) bought and sold on the same dates. Cost 0.2% per round trip on the copied share.
  Also    : the same purchases entered on HER trade date, to see what the filing delay costs.
Prices: local daily files (see yahoo()); shares adjusted for splits and dividends. Signals whose exit date is after the data end are marked to the last close and flagged."""
import json, time, urllib.request, urllib.parse, os, numpy as np, pandas as pd
def yahoo(t):
    """Local daily prices first (Yahoo rate-limited this machine on 4 Dec): data_stocks/<T>.csv.gz (split- and dividend-adjusted closes, to 9 Nov 2026) for shares,
    data_alpaca/<T>_1day.csv.gz for QQQ and SPY (to 27 Nov 2026; not dividend-adjusted, which understates the benchmark by about 0.6% / 1.3% a year)."""
    f1, f2 = f"data_stocks/{t}.csv.gz", f"data_alpaca/{t}_1day.csv.gz"
    if os.path.exists(f1):
        d = pd.read_csv(f1, index_col=0, parse_dates=True); d = pd.DataFrame({"close": d.Close, "high": d.High, "adj": d.Close}).dropna(); d.index = pd.to_datetime(d.index).normalize(); d["hadj"] = d.high; return d
    if os.path.exists(f2):
        d = pd.read_csv(f2); d.index = pd.to_datetime(d.ts, utc=True).dt.tz_localize(None).dt.normalize(); d = pd.DataFrame({"close": d.close.values, "high": d.high.values, "adj": d.close.values}, index=d.index).dropna(); d["hadj"] = d.high; return d
    print("no local prices for", t); return None
T = pd.DataFrame(json.load(open("data_congress/pelosi_P000197_2026-12-04.json"))["trades"]); T = T[(T.transaction_type == "BUY") & T.symbol.notna()].copy()
T["filed"] = pd.to_datetime(T.filed_date); T["traded"] = pd.to_datetime(T.transaction_date); T["amt"] = (T.amount_min.astype(float) + T.amount_max.astype(float)) / 2
S = T.groupby(["symbol", "filed"]).agg(traded=("traded", "min"), amt=("amt", "sum"), opt=("asset_type_code", lambda x: any(str(v).upper().startswith("O") for v in x))).reset_index().sort_values("filed")
print("buy lines", len(T), "-> signals", len(S), "| tickers", S.symbol.nunique(), "| with options", int(S.opt.sum()), "| span", S.filed.min().date(), S.filed.max().date())
PX = {t: yahoo(t) for t in list(S.symbol.unique()) + ["QQQ", "SPY"]}; qqq, spy = PX["QQQ"], PX["SPY"]
def entry_after(d, day): i = d.index.searchsorted(day, side="right"); return i if i < len(d) else None
def on_or_after(d, day): i = d.index.searchsorted(day, side="left"); return i if i < len(d) else None
rows = []
for r in S.itertuples():
    d = PX.get(r.symbol)
    if d is None: continue
    for mode, i0 in (("disclosure", entry_after(d, r.filed)), ("her trade date", on_or_after(d, r.traded))):
        if i0 is None: continue
        t0 = d.index[i0]; e = d.adj.iloc[i0]; out = dict(sym=r.symbol, filed=r.filed, t0=t0, mode=mode, amt=r.amt, opt=r.opt)
        def bench(b, t1): a = b.adj.asof(t0); z = b.adj.asof(t1); return (z / a - 1) * 100
        for months in (3, 6, 12):
            t1 = t0 + pd.DateOffset(months=months); j = min(d.index.searchsorted(t1, side="left"), len(d) - 1); t1r = d.index[j]
            out[f"h{months}"] = (d.adj.iloc[j] / e - 1) * 100 - 0.2; out[f"h{months}_qqq"] = bench(qqq, t1r); out[f"h{months}_spy"] = bench(spy, t1r); out[f"h{months}_open"] = t1 > d.index[-1]
        for tgt in (10, 15, 25):
            cap = t0 + pd.DateOffset(months=12); w = d[(d.index > t0) & (d.index <= cap)]; hit = w[w.hadj >= e * (1 + tgt / 100)]
            if len(hit): t1r = hit.index[0]; ret = tgt
            else: t1r = w.index[-1] if len(w) else t0; ret = (d.adj.asof(t1r) / e - 1) * 100
            out[f"t{tgt}"] = ret - 0.2; out[f"t{tgt}_days"] = (t1r - t0).days; out[f"t{tgt}_qqq"] = bench(qqq, t1r); out[f"t{tgt}_hit"] = bool(len(hit)); out[f"t{tgt}_open"] = (not len(hit)) and cap > d.index[-1]
        rows.append(out)
R = pd.DataFrame(rows); R.to_csv("data_congress/pelosi_copy_results.csv", index=False); pd.set_option("display.width", 220)
tt = lambda x: x.mean() / x.std() * np.sqrt(len(x)) if len(x) > 2 and x.std() > 0 else np.nan
for mode in ("disclosure", "her trade date"):
    g = R[R["mode"] == mode]; print(f"\n=== entry at {mode}: {len(g)} signals")
    for m in (3, 6, 12):
        x = g[~g[f"h{m}_open"]]; ex = x[f"h{m}"] - x[f"h{m}_qqq"]; exs = x[f"h{m}"] - x[f"h{m}_spy"]
        print(f"  hold {m:2d} months: n {len(x):2d}  mean {x[f'h{m}'].mean():+6.1f}%  median {x[f'h{m}'].median():+6.1f}%  won {np.mean(x[f'h{m}'] > 0) * 100:3.0f}%  | QQQ same dates {x[f'h{m}_qqq'].mean():+6.1f}%  excess vs QQQ {ex.mean():+5.1f}% (t {tt(ex):+.2f}, beat QQQ {np.mean(ex > 0) * 100:.0f}%)  excess vs S&P {exs.mean():+5.1f}% (t {tt(exs):+.2f})")
    for tgt in (10, 15, 25):
        x = g[~g[f"t{tgt}_open"]]; ex = x[f"t{tgt}"] - x[f"t{tgt}_qqq"]
        print(f"  sell at +{tgt}% or 12 months: n {len(x):2d}  target hit {x[f't{tgt}_hit'].mean() * 100:3.0f}%  mean {x[f't{tgt}'].mean():+6.1f}%  median days held {x[f't{tgt}_days'].median():.0f}  worst {x[f't{tgt}'].min():+.0f}%  | QQQ over the same days {x[f't{tgt}_qqq'].mean():+5.1f}%  excess {ex.mean():+5.1f}% (t {tt(ex):+.2f})"
              f"  | per year of capital tied up: copy {x[f't{tgt}'].sum() / max(x[f't{tgt}_days'].sum(), 1) * 365:+.0f}%  QQQ {x[f't{tgt}_qqq'].sum() / max(x[f't{tgt}_days'].sum(), 1) * 365:+.0f}%")
g = R[R["mode"] == "disclosure"]; x = g[~g.h12_open].copy(); x["ex"] = x.h12 - x.h12_qqq
print("\n12-month copy at disclosure, by filing year (n, mean %, excess vs QQQ):", {int(k): (len(v), round(v.h12.mean(), 1), round(v.ex.mean(), 1)) for k, v in x.groupby(x.filed.dt.year)})
print("by ticker (n, mean 12m %, excess):", {k: (len(v), round(v.h12.mean()), round(v.ex.mean())) for k, v in x.groupby("sym")})
print("size-weighted 12m excess vs QQQ:", round(np.average(x.ex, weights=x.amt), 1), "% | options-flagged signals:", round(x[x.opt].ex.mean(), 1), "% (n", int(x.opt.sum()), ") vs shares only", round(x[~x.opt].ex.mean(), 1), "% (n", int((~x.opt).sum()), ")")
