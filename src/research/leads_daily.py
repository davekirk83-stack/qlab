"""Doc 411 - two leads registered for test (DK 21 Dec 18:15 Barbados: "Do all of them please"). Rules fixed before the run.
DATA: 16 stock indices, daily, 2000-Dec 2026. COST: 3bp round trip + 7%/yr financing per night (IG), fills at the close. Loader, cost and trade code
as doc 402 (livermore_market_rule.py). PERIODS 2000-09, 2010-17, 2018-26.
LEAD A - Bollinger dip in an EMA uptrend (from checker 403, found by looking at 16 of 90 versions, so this is its first registered test):
 uptrend = 50-day EMA above 200-day EMA. Buy the close when it is below the lower Bollinger band (20, 2).
 A1 sell at the first close above the 20-day average, or after 20 days.   A2 sell at the first close above the upper band, or after 60 days.
 Compared trade by trade with the live RSI4 book (close above 200-day average and RSI(4) < 25; out at RSI(4) > 55 or 10 days).
 PASS: pooled net per trade positive in all three periods; positive on S&P 500 + Nasdaq 100 together; AND the trades that do NOT overlap an RSI4 trade
 are positive on their own in at least two of three periods (otherwise it is the same trade under another name).
LEAD B - Turnaround Tuesday only in weak or wild markets (from checker 402):
 TT = Monday closes down -> buy the close, sell Tuesday's close.  B1: only when the S&P 500 closed below its 200-day average on the previous trading day.
 B2: only when the market's own 20-day volatility was above its 250-day median on the previous day.
 PASS: filtered trades beat the unfiltered book per trade in all three periods pooled, are net positive in each, and the same holds on S&P + Nasdaq.
 This lead was found on this same data, so a pass here only earns a demo place; the forward demo trades are the real test.
Money first. Not final until rebuilt by the independent checker."""
import sys, numpy as np, pandas as pd
sys.path.insert(0, "src/research"); import livermore_market_rule as L
f = lambda s: s.fillna(False).values
spx = L.load("SPX"); spx_dn = (spx.close < spx.close.rolling(200).mean())
rows = []
for m in L.IDX:
    d = L.load(m); c = d.close; e50 = c.ewm(span=50, adjust=False).mean(); e200 = c.ewm(span=200, adjust=False).mean(); ma = c.rolling(20).mean(); sd = c.rolling(20).std(ddof=0)
    up = (e50 > e200) & (np.arange(len(c)) > 250); lo = ma - 2 * sd; hi = ma + 2 * sd
    P, _ = L.books(d)
    pos = {"A1": L.hold(f(up & (c < lo)), f(c > ma), 20), "A2": L.hold(f(up & (c < lo)), f(c > hi), 60), "RSI4": P["RSI4"], "TT": P["TT"]}
    vol = c.pct_change().rolling(20).std(); wild = vol > vol.rolling(250).median()
    sd_ = spx_dn.reindex(d.index).ffill().fillna(False)
    r4 = pd.Series(P["RSI4"], index=d.index)
    for b, p in pos.items():
        for t in L.trades(d, p, [sd_.values, wild.fillna(False).values, r4.values]):
            # overlap with RSI4: RSI4 in position on entry day or the day before
            i = d.index.get_loc(t[0]); ov = bool(P["RSI4"][i] or P["RSI4"][i - 1])
            rows.append(dict(book=b, mkt=m, t=t[0], r=t[1], nights=t[2], spx_dn=bool(t[3]), wild=bool(t[4]), ovl=ov))
T = pd.DataFrame(rows); T["per"] = T.t.map(L.per)
def line(x, lab):
    if len(x) == 0: return f"{lab}: none"
    byd = x.groupby("t").r.mean(); tt = byd.mean() / (byd.std() / len(byd) ** .5) if len(byd) > 2 else np.nan
    pp = " | ".join(f"{p} {1e4*g.r.mean():+.1f}bp ({len(g)})" for p, g in x.groupby("per"))
    yrs = (x.t.max() - x.t.min()).days / 365.25; nm = x.mkt.nunique()
    eq = x.groupby(x.t.dt.to_period("M")).r.sum() / nm; cum = eq.cumsum(); dd = (cum - cum.cummax()).min()
    return f"{lab}: {len(x)} trades, {len(x)/nm/max(yrs,1):.1f}/yr per market, avg {1e4*x.r.mean():+.1f}bp, win {100*(x.r>0).mean():.0f}%, t(date) {tt:+.1f}, {100*x.r.sum()/nm/max(yrs,1):+.2f}%/yr per market, worst fall {100*dd:.1f}% | {pp}"
out = []
for b in ["RSI4", "A1", "A2"]:
    x = T[T.book == b]; out.append(line(x, f"{b} all 16")); out.append(line(x[x.mkt.isin(["SPX", "NDX"])], f"{b} S&P+Nasdaq"))
    if b != "RSI4": out.append(line(x[~x.ovl], f"{b} NOT overlapping RSI4")); out.append(line(x[x.ovl], f"{b} overlapping RSI4"))
x = T[T.book == "TT"]
for lab, mk in (("TT unfiltered", slice(None)), ("B1 TT, S&P below 200d", x.spx_dn), ("   TT, S&P above 200d", ~x.spx_dn), ("B2 TT, volatility high", x.wild), ("   TT, volatility low", ~x.wild), ("B1+B2 both", x.spx_dn & x.wild)):
    y = x[mk]; out.append(line(y, f"{lab} all 16")); out.append(line(y[y.mkt.isin(["SPX", "NDX"])], f"{lab} S&P+Nasdaq"))
open("runs/research/leads_daily.txt", "w").write("\n".join(out)); print("\n".join(out))
T.to_csv("runs/research/leads_daily_trades.csv.gz", index=False)
