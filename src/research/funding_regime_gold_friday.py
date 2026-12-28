"""Doc 486 - two ideas found online 28 Dec, not in the record. DK 27 Dec 22:42 (Barbados): "No other new ideas?". RULES FIXED BEFORE THE RUN. First look.
A  BTC NEGATIVE-FUNDING REGIME (K33 Research, The Block May 2026: buying while the perp funding average is negative beat random entries). Binance BTCUSDT funding
   (8-hourly) and daily closes. Signal each UTC day at the close: 7-day average funding < 0 (A1) ; 30-day average < 0 (A2). Hold BTC the next 1, 7, 30 days.
   Compared with all days. Train 2020-22, test 2023 - Nov 2026. As a book: long while the signal is on, flat otherwise, 0.18% per switch (Revolut X taker both ways),
   against buy and hold. PASS: signal days beat all days at 7 and 30 days in BOTH halves and the book beats flat-cash (>0) in both halves, test t of daily book return >= 2.
B  GOLD ON FRIDAYS WHEN FEAR IS UP (beyondpassive: gold drifts up Thursday close to Friday close when the VIX curve is compressed). data_daily/GOLD.csv,
   FRED VIX and 3-month VIX (from Dec 2007). Signal known at Thursday's close: VIX / VIX3M >= 0.95 (B1); >= 1.0 (B2); any Friday (B0). Long Thursday close to
   Friday close, cost 3bp. Train 2008-16, test 2017-26. Other weekdays under the same signal shown as the placebo.
   PASS: net > 0 in both halves, test t >= 2, and Friday beats the other weekdays under the same signal in both halves."""
import pandas as pd, numpy as np
def st(x): x = x.dropna(); return f"n{len(x):4d} {x.mean() * 100:+.2f}% t {x.mean() / x.std() * len(x) ** .5:+.1f}" if len(x) > 8 else f"n{len(x)}"
f = pd.read_csv("data_binance/BTCUSDT_fund.csv.gz"); f.index = pd.to_datetime(f.t, unit="ms"); fd = f.f.resample("1D").mean()
b = pd.read_csv("data_binance/daily/BTCUSDT_1d.csv.gz", parse_dates=["t"]).set_index("t").close; lc = np.log(b)
print("A BTC negative-funding regime")
for nm, w in (("A1 7-day avg < 0", 7), ("A2 30-day avg < 0", 30)):
    sig = (fd.rolling(w).mean() < 0).reindex(lc.index).fillna(False)
    for a, z in (("2020", "2022"), ("2023", "2026-11")):
        s = sig[a:z]; line = f" {nm} {a}-{z[:4]} on {s.mean():.0%} of days |"
        for h in (1, 7, 30):
            fw = (lc.shift(-h) - lc)[a:z]; line += f" next {h}d: signal {fw[s].mean() * 100:+.2f}% v all {fw.mean() * 100:+.2f}% |"
        r = (lc.diff().shift(-1) * sig - 0.0009 * sig.astype(int).diff().abs().fillna(0))[a:z]; bh = lc.diff().shift(-1)[a:z]
        print(line + f" book {r.sum() * 100:+.0f}% (t {r.mean() / r.std() * len(r) ** .5:+.1f}) v hold {bh.sum() * 100:+.0f}%; switches {int(sig[a:z].astype(int).diff().abs().sum())}")
    print(f"   now: {w}-day average funding {fd.rolling(w).mean().iloc[-1] * 3 * 365 * 100:+.1f}% a year, signal {'ON' if sig.iloc[-1] else 'off'} ({fd.index[-1].date()})")
print("B gold on Fridays when fear is up (Thursday close to Friday close, net of 3bp)")
g = pd.read_csv("data_daily/GOLD.csv", index_col=0); g.index = pd.to_datetime(g.index, utc=True).tz_localize(None).normalize(); g = g.close[~g.index.duplicated(keep="last")]
v = pd.read_csv("data_macro/VIXCLS.csv", index_col=0, parse_dates=True).iloc[:, 0]; v3 = pd.read_csv("data_macro/VXVCLS.csv", index_col=0, parse_dates=True).iloc[:, 0]
ratio = (pd.to_numeric(v, errors="coerce") / pd.to_numeric(v3, errors="coerce")).reindex(g.index).ffill(limit=3); r = g.pct_change() - 0.0003; prev = ratio.shift(1)
for nm, m in (("B0 any day", prev > 0), ("B1 ratio >= 0.95", prev >= 0.95), ("B2 ratio >= 1.00", prev >= 1.0)):
    for a, z in (("2008", "2016"), ("2017", "2026")):
        x = r[m][a:z]; fri = x[x.index.dayofweek == 4]; oth = x[x.index.dayofweek != 4]; print(f" {nm:18s} {a}-{z}: Friday {st(fri)} | other days {st(oth)}")
