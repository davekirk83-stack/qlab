"""Doc 401 - Jesse Livermore's method, tested. DK 21 Dec 14:37 (Barbados): "Do some research into Jesse Livermore."
SOURCE (read first): his own book, How to Trade in Stocks (1940), chapters on pivotal points and the "Livermore Market Key" with its Explanatory Rules; Lefevre's
Reminiscences of a Stock Operator (1923) is a novelised portrait, not a record. Published mechanical tests: Oxford Strat "Livermore System" parts 1-2 (42 futures
1980-2020: CAGR 16%, Sharpe 0.85, worst fall -51%, 40% winners, their own rating C; almost no costs) - a trend-following result of the ordinary kind.
HIS RULES, as written: record a stock's closes in columns. A move of about 6 points against the trend (on a stock priced over 30, so roughly 8-10% then) starts a
"natural reaction" (or rally) and marks the last extreme as a PIVOTAL POINT. The trend is confirmed or reversed when price carries about 3 points THROUGH a
pivotal point. Buy strength through the pivot, never average a loss, add only as the trade moves your way, be out when the pivot on the other side breaks, trade
with the general market, few trades a year.
MECHANISED (fixed before the run): daily closes. Swing size T = 4 x the 20-day average true range (6 points on his 1938 steel stocks was about that), read the
day before. A swing high is confirmed when the close falls T from the running high; a swing low when the close rises T from the running low: those are his
pivotal points. UP when the close is more than T/2 above the last confirmed swing high; DOWN when more than T/2 below the last confirmed swing low. Act at the
next open (next close where there is no open).
 V1 both ways: long in UP, short in DOWN, always in after the first signal.
 V2 pyramid: one third at the signal, a third when the close is T/2 further in favour, the last third at T further; all out at the reversal.
 V3 long only (flat in DOWN).
 V4 (shares only) long only AND only while the S&P 500's own Key is UP - his "general market" rule.
MARKETS: 500 US shares (data_stocks, 2005-Nov 2026; today's index members only, so share results are flattered by survivorship - said in the write-up),
 17 stock indices (data_daily, 2000-), 9 currencies against the dollar (BIS daily, 1976-). Commodity futures are left out of this test: the free continuous
 series are not roll-adjusted and a trend test on them would be fiction.
COSTS as IG charges: shares 5bp a side and 7% a year financing on longs (3% on shorts); indices 1.5bp a side and 7% a year on longs; currencies 2bp a side and
 1% a year either way. Each market 1/N of the book; result = average across markets, percent a year.
PERIODS: IN to 2009, OUT 2010-2026, halves 2010-17 / 2018-26, last 3 years.
PASS (per class, V1; to independent rebuild then demo, nothing live, DK decides): net positive in OUT and both OUT halves, monthly t above 2 in OUT.
For the long-only lines the fair question is whether they beat simply holding the same markets, in return or in worst fall; holding is printed beside them."""
import glob, numpy as np, pandas as pd
def key_state(c, h, l):
    n = len(c); pc = np.r_[c[0], c[:-1]]; tr = np.maximum(h - l, np.maximum(abs(h - pc), abs(l - pc))); atr = pd.Series(tr).rolling(20).mean().shift(1).values
    st = np.zeros(n); ent = np.full(n, np.nan); T_at = np.full(n, np.nan)
    d = 0; hi = lo = c[0]; sh = sl = np.nan; trend = 0; e = np.nan; te = np.nan   # d: current swing direction (+1 rising, -1 falling)
    for i in range(21, n):
        T = 4 * atr[i]
        if not np.isfinite(T) or T <= 0: continue
        x = c[i]
        if d >= 0:
            if x > hi: hi = x
            elif x <= hi - T: sh = hi; d = -1; lo = x          # swing high confirmed: a pivotal point
        if d <= 0:
            if x < lo: lo = x
            elif x >= lo + T: sl = lo; d = 1; hi = x           # swing low confirmed
        if d == 0: d = 1 if x >= lo + T else -1 if x <= hi - T else 0
        if trend <= 0 and np.isfinite(sh) and x > sh + T / 2: trend = 1; e = x; te = T
        elif trend >= 0 and np.isfinite(sl) and x < sl - T / 2: trend = -1; e = x; te = T
        st[i] = trend; ent[i] = e; T_at[i] = te
    return st, ent, T_at
def run(df, cost, fin_long, fin_short, mkt_up=None):
    c = df.close.values.astype(float); h = df.high.values.astype(float); l = df.low.values.astype(float); o = df.open.values.astype(float) if "open" in df else c.copy()
    st, ent, T = key_state(c, h, l); pyr = np.where(st == 0, 0.0, (1 + (st * (c - ent) >= T / 2) + (st * (c - ent) >= T)) / 3.0) * st
    out = {}
    pos = {"V1": st, "V2": pyr, "V3": np.maximum(st, 0), "HOLD": np.ones(len(c))}
    if mkt_up is not None: pos["V4"] = np.maximum(st, 0) * mkt_up.reindex(df.index).ffill().fillna(0).values
    for k, p in pos.items():
        prev = np.r_[0, p[:-1]]; prev2 = np.r_[0, prev[:-1]]                      # prev = position decided at yesterday's close, held from today's open
        pcl = np.r_[c[0], c[:-1]]; r = prev2 * (o / pcl - 1) + prev * (c / o - 1)   # overnight on the old position, day session on the new one
        tc = abs(prev - prev2) * cost; f = (np.maximum(prev, 0) * fin_long + np.maximum(-prev, 0) * fin_short) / 252
        out[k] = pd.Series(r - (0 if k == "HOLD" else tc + f), index=df.index); out[k + "_g"] = pd.Series(r, index=df.index)
        if k == "V1": out["turn"] = pd.Series(abs(prev - prev2), index=df.index)
    return out, pd.Series(st, index=df.index)
def stats(x):
    x = x.dropna(); m = (1 + x).resample("ME").prod() - 1; a = 252 * x.mean(); sd = x.std() * np.sqrt(252); eq = (1 + x).cumprod(); return a, a / sd if sd > 0 else 0, m.mean() / m.std() * np.sqrt(len(m)) if m.std() > 0 else 0, (eq / eq.cummax() - 1).min()
def report(name, R, lines):
    print(f"\n=== {name}: {R['n']} markets ===")
    P = {"IN to 2009": (None, "2009"), "OUT 2010-26": ("2010", None), "2010-17": ("2010", "2017"), "2018-26": ("2018", None), "last 3y": ("2023-12", None)}
    for k in lines:
        if k not in R: continue
        print(f"  {k}" + ("  (trades a year per market: %.1f)" % (R['turn'].mean() * 252 / 2) if k == "V1" else ""))
        for pn, (a, b) in P.items():
            s = stats(R[k].loc[a:b]); g = stats(R[k + "_g"].loc[a:b]) if k + "_g" in R else s
            if len(R[k].loc[a:b].dropna()) < 200: continue
            print(f"     {pn:12s} NET {100*s[0]:+6.1f}%/yr (before costs {100*g[0]:+6.1f})  Sharpe {s[1]:+.2f}  monthly t {s[2]:+.2f}  worst fall {100*s[3]:+.0f}%")
        if k == "V1":
            o = stats(R[k].loc["2010":]); a = stats(R[k].loc["2010":"2017"]); b = stats(R[k].loc["2018":]); print("     PASS:", o[0] > 0 and a[0] > 0 and b[0] > 0 and o[2] > 2)
def pool(parts):
    R = {"n": len(parts)}
    for k in parts[0]:
        R[k] = pd.concat([p[k] for p in parts if k in p], axis=1).mean(axis=1)
    return R
if __name__ == "__main__":
    def idx(f):
        d = pd.read_csv(f, index_col=0); d.index = pd.to_datetime(d.index, utc=True).tz_localize(None).normalize(); return d[~d.index.duplicated()].dropna(subset=["close"])
    spx = idx("data_daily/SPX.csv"); _, spx_st = run(spx, 0, 0, 0); mkt_up = (spx_st.shift(1) > 0).astype(float)
    parts = []
    for n in ["AEX", "ASX", "CAC", "DAX", "DJI", "FTSE", "HSI", "IBEX", "KOSPI", "N225", "NDX", "RUT", "SMI", "SPX", "STOXX50", "TSX"]:
        parts.append(run(idx(f"data_daily/{n}.csv"), 0.00015, 0.07, 0.0)[0])
    RI = pool(parts); report("STOCK INDICES 2000-2026", RI, ["V1", "V2", "V3", "HOLD"])
    x = pd.read_csv("data_fxmacro/BIS_WS_XRU.csv.gz"); x = x[(x.FREQ == "D") & (x.COLLECTION == "A")]; x["v"] = pd.to_numeric(x.OBS_VALUE, errors="coerce")
    fx = x[x.REF_AREA.isin(["AU", "CA", "CH", "DE", "GB", "JP", "NO", "NZ", "SE"])].pivot_table(index="TIME_PERIOD", columns="REF_AREA", values="v"); fx.index = pd.to_datetime(fx.index); fx = fx.loc["1976":]
    parts = []
    for a in fx:
        s = (1 / fx[a]).dropna(); d = pd.DataFrame({"close": s, "high": s, "low": s}); parts.append(run(d, 0.0002, 0.01, 0.01)[0])
    RF = pool(parts); report("CURRENCIES AGAINST THE DOLLAR 1976-2026 (closes only)", RF, ["V1", "V2"])
    parts = []
    for f in sorted(glob.glob("data_stocks/*.csv.gz")):
        if ".L." in f: continue
        d = pd.read_csv(f); d.columns = [k.lower() for k in d.columns]; d.index = pd.to_datetime(d["date"]); d = d[["open", "high", "low", "close"]].dropna()
        if len(d) < 600 or (d.close <= 0).any(): continue
        parts.append(run(d, 0.0005, 0.07, 0.03, mkt_up)[0])
    RS = pool(parts); report("US SHARES 2005-2026 (today's index members: survivorship flatters all share lines)", RS, ["V1", "V2", "V3", "V4", "HOLD"])
    pd.concat({"idx_" + k: v for k, v in RI.items() if k != "n"} | {"fx_" + k: v for k, v in RF.items() if k != "n"} | {"shr_" + k: v for k, v in RS.items() if k != "n"}, axis=1).to_csv("runs/research/livermore_key_daily.csv.gz")
    print("\nS&P 500 Key state now:", int(spx_st.iloc[-1]), "since", str(spx_st[spx_st != spx_st.iloc[-1]].index[-1].date()), "| data to", str(spx.index[-1].date()))
