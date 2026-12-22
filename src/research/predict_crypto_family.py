"""Doc 417 - prediction build 3, first non-price family: CRYPTO funding and momentum (standing build, doc 407/413). Rules fixed before the run.
WHY: crypto is the one class where no fixed price signal passed at 5 days; its lead was the opposite of shares - strength runs (50-day highs +3.7% v +1.1%).
LOOKED FIRST (record): funding settlement timing (doc 393) and stablecoin flow (382) were about hours and weeks; funding as a daily signal is untested here.
The common published reading: negative funding = crowded shorts = better forward returns; very high funding = crowded longs = worse.
DATA: Binance 10 coins (BTC ETH SOL BNB XRP ADA DOGE AVAX LINK LTC), 5-minute bars to daily closes at 00:00 UTC, perpetual funding every 8 hours, 2020-Nov 2026.
SIGNALS (fixed, textbook; known at the daily close):
 FUND_NEG  average funding over the last 3 days (9 settlements) below zero         FUND_HOT  the same average above 0.03% per 8 hours (about 33% a year)
 HIGH50    close is the 50-day high        HIGH50_COOL  50-day high and NOT FUND_HOT        HIGH50_HOT  50-day high and FUND_HOT
 LOW50_NEG close is the 50-day low and FUND_NEG (capitulation)                    TREND  close above its 100-day average
SCORE: move over the next 1, 3, 5 and 10 days entered at the NEXT day's close, against all days; edge within the same date against the other coins
(which coin) and timing against all days (when). t across QUARTERS (one observation a quarter; only 6-7 years of data, so years are too few).
A signal is WORKING at a horizon when |t| is above 3, right in two-thirds of quarters with the signal, and the same sign in 2024-26 on its own.
7 signals x 4 horizons = 28 cells, hence t above 3. Uncosted (prediction layer). Revolut X costs about 0.2% a round trip: any book needs an edge well above that.
Not final until independently rebuilt."""
import glob, numpy as np, pandas as pd
Z = []
for f in sorted(glob.glob("data_binance/*USDT_5m.csv.gz")):
    n = f.split("/")[-1].replace("USDT_5m.csv.gz", ""); x = pd.read_csv(f); x.index = pd.to_datetime(x.t, unit="ms"); c = x.c.resample("1D").last().dropna()
    fu = pd.read_csv(f.replace("_5m", "_fund")); fu.index = pd.to_datetime(fu.t, unit="ms"); f3 = fu.f.rolling(9).mean().resample("1D").last().reindex(c.index).ffill()
    S = pd.DataFrame({"c": c, "f3": f3}); hi = c >= c.rolling(50).max(); lo = c <= c.rolling(50).min(); hot = f3 > 0.0003; neg = f3 < 0
    S["FUND_NEG"] = neg; S["FUND_HOT"] = hot; S["HIGH50"] = hi; S["HIGH50_COOL"] = hi & ~hot; S["HIGH50_HOT"] = hi & hot; S["LOW50_NEG"] = lo & neg; S["TREND"] = c > c.rolling(100).mean()
    S[c.rolling(100).mean().isna() | f3.isna()] = np.nan
    for h in (1, 3, 5, 10): S[f"r{h}"] = c.shift(-1 - h) / c.shift(-1) - 1
    S["coin"] = n; Z.append(S.dropna(subset=["FUND_NEG"]))
Z = pd.concat(Z); Z.index.name = "date"; Z = Z.reset_index(); SIG = ["FUND_NEG", "FUND_HOT", "HIGH50", "HIGH50_COOL", "HIGH50_HOT", "LOW50_NEG", "TREND"]
for s in SIG: Z[s] = Z[s].astype(bool)
out = [f"coins {Z.coin.nunique()}, days {Z.date.min().date()} to {Z.date.max().date()}, coin-days {len(Z)}"]; res = []
for h in (1, 3, 5, 10):
    y = Z.dropna(subset=[f"r{h}"]); allm = y[f"r{h}"].mean(); base_d = y.groupby("date")[f"r{h}"].mean(); allq = y.groupby(y.date.dt.to_period("Q"))[f"r{h}"].mean()
    for s in SIG:
        x = y[y[s]]
        if len(x) < 60: res.append(dict(h=h, signal=s, n=len(x))); continue
        e = (x.groupby("date")[f"r{h}"].mean() - base_d).dropna(); eq = e.groupby(e.index.to_period("Q")).mean(); te = eq.mean() / (eq.std() / len(eq) ** .5)
        tq = (x.groupby(x.date.dt.to_period("Q"))[f"r{h}"].mean() - allq).dropna(); tt = tq.mean() / (tq.std() / len(tq) ** .5); gap = x[f"r{h}"].mean() - allm
        rec = x[x.date.dt.year >= 2024][f"r{h}"].mean() - y[y.date.dt.year >= 2024][f"r{h}"].mean(); be = x[x.coin.isin(["BTC", "ETH"])][f"r{h}"].mean() - y[y.coin.isin(["BTC", "ETH"])][f"r{h}"].mean()
        ok = bool(abs(tt) > 3 and (np.sign(tq) == np.sign(gap)).mean() >= 2 / 3 and np.sign(rec) == np.sign(gap))
        res.append(dict(h=h, signal=s, n=len(x), after=100 * x[f"r{h}"].mean(), alldays=100 * allm, timing_gap=100 * gap, timing_t=tt, quarters=f"{int((np.sign(tq)==np.sign(gap)).sum())}/{len(tq)}", gap_2024_26=100 * rec,
                        btc_eth_gap=100 * be, which_coin_edge=100 * e.mean(), which_t=te, up=100 * (x[f"r{h}"] > 0).mean(), working=ok))
R = pd.DataFrame(res); pd.set_option("display.width", 250); print(out[0]); print(R.round(2).to_string(index=False)); R.round(3).to_csv("runs/predict/crypto_family_scorecard.csv", index=False)
last = Z.groupby("coin").tail(1); print("latest day", last.date.max().date(), {s: list(last[last[s]].coin) for s in SIG})
