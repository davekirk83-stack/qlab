"""Doc 357b — S&P 500 ADDITION RUN-UP (new idea, 6 Dec 2026; first listed in doc 355 Next). RULES AND PASS MARKS FIXED BEFORE THE RUN.
WHO IS FORCED: index funds and ETFs tracking the S&P 500 hold roughly a fifth of the index's market value and MUST own a new member at the close before its effective date.
Announcement comes after the close about 3-7 trading days earlier, so a stock added is a known forced buy of a few percent of its float. Idea: the added stock beats the
S&P 500 between announcement and the close before the effective date. Account: share account (IG share dealing) or IG share spread bet; holds ~5 trading days, ~20 trades/yr.
No announcement dates in the repo: effective date E = start_date in data_stocks_sp500_membership.csv (first index day); announcement approximated as 6 trading days before E.
RULES (nothing tuned): additions with start_date 2005-06-01 or later whose stock file exists in data_stocks/. Long at the CLOSE of the 6th trading day before E (E-6),
sell at the CLOSE of E-1. Abnormal return = stock return minus SPX return over the same days (SPX from data_daily/SPX.csv). Cost: 15bp round trip (assumed; IG share spread, not checked
against live quotes) plus nothing for funding (share account) or 6.5%/yr x 8 calendar nights for spread bet (reported as net_sb).
Secondary windows (reported, not part of the verdict): [E-20,E-6] anticipation; [E-1,E+10] post-effective reversal.
Data caveat: stocks later removed from the index have no file, so the sample is additions that survived; effect on a 5-day pre-effective window should be small but is not zero.
TRAIN additions 2005-2012 (shown), TEST 2013-Nov 2026 (verdict); TEST halves 2013-19 / 2020-26.
CONTROL: 2000 random draws of the same number of (stock, date) windows from the same stocks and same years, same 6-day window; real mean abnormal must beat >= 90% of them.
M1 MONEY: mean net abnormal... NO: mean NET RAW return per trade (after cost) > 0 on TEST and in both TEST halves.
M2 SPECIFIC: TEST mean abnormal return beats >= 90% of random draws, and TRAIN mean abnormal > 0.
M3 PROOF (reported): per-trade t >= 2 (~200+ trades on test, so this one can be met).
Verdict: M1+M2 -> paper tracking/demo. M1 only -> in testing. M1 fails -> closed. Event check (months, weekdays) only if M1 passes."""
import os, gzip, functools, numpy as np, pandas as pd
os.chdir(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
COST = 0.0015; FUND = 0.065 / 365; LEAD = 6
def spx():
    x = pd.read_csv("data_daily/SPX.csv", index_col=0); x.index = pd.to_datetime(x.index, utc=True).tz_localize(None).normalize()
    return x.close[~x.index.duplicated(keep="last")]
@functools.lru_cache(maxsize=None)
def stock(t):
    p = f"data_stocks/{t}.csv.gz"
    if not os.path.exists(p): return None
    x = pd.read_csv(p, index_col=0, parse_dates=True); return x["Close"].dropna()
def window(c, E, a_off, b_off):
    i = c.index.searchsorted(E)               # index of first trading day >= E
    if i - abs(min(a_off, b_off)) < 0 or i + max(a_off, b_off) >= len(c): return None
    return c.index[i + a_off], c.index[i + b_off]
def ret(c, d0, d1): return c.loc[d1] / c.loc[d0] - 1
def trade(t, E, S, a=-LEAD, b=-1):
    c = stock(t)
    if c is None or len(c) < 300: return None
    w = window(c, E, a, b)
    if w is None or abs((w[0] - E).days) > 40: return None
    d0, d1 = w
    if d0 not in S.index or d1 not in S.index: return None
    rs = ret(c, d0, d1); rm = ret(S, d0, d1); n = (d1 - d0).days
    return dict(t=t, E=E, raw=rs, mkt=rm, ab=rs - rm, net=rs - COST, net_sb=rs - COST - FUND * n)
if __name__ == "__main__":
    S = spx(); mem = pd.read_csv("data_stocks_sp500_membership.csv", parse_dates=["start_date"])
    mem = mem[mem.start_date >= "2005-06-01"]; mem = mem[mem.start_date < "2026-11-15"]
    R = [r for t, E in zip(mem.ticker, mem.start_date) if (r := trade(t, E, S))]
    df = pd.DataFrame(R); df["y"] = df.E.dt.year; print("additions in file", len(mem), "tradeable", len(df))
    df.to_csv("runs/research/index_addition_trades.csv", index=False)
    def rep(nm, d):
        t = d.ab.mean() / (d.ab.std(ddof=1) / np.sqrt(len(d)))
        print(f"{nm:14s} n={len(d):3d} raw {d.raw.mean()*100:+.2f}%  abnormal {d.ab.mean()*100:+.2f}%  net {d.net.mean()*100:+.2f}%  net_sb {d.net_sb.mean()*100:+.2f}%  hit(net>0) {(d.net>0).mean()*100:.0f}%  worst {d.net.min()*100:+.1f}%  t(ab) {t:+.2f}")
    for nm, lo, hi in (("TRAIN 2005-12", 2005, 2012), ("TEST 2013-26", 2013, 2026), ("TEST 2013-19", 2013, 2019), ("TEST 2020-26", 2020, 2026)):
        rep(nm, df[(df.y >= lo) & (df.y <= hi)])
    print("by year (net, n):", {int(y): (round(g.net.mean() * 100, 2), len(g)) for y, g in df.groupby("y")})
    # random control
    rng = np.random.default_rng(7); names = [t for t in mem.ticker if stock(t) is not None]
    for nm, lo, hi in (("TRAIN", 2005, 2012), ("TEST", 2013, 2026)):
        d = df[(df.y >= lo) & (df.y <= hi)]; n = len(d); real = d.ab.mean(); draws = []
        for _ in range(2000):
            ab = []
            while len(ab) < n:
                t = names[rng.integers(len(names))]; c = stock(t); y = rng.integers(lo, hi + 1)
                dd = c.index[(c.index.year == y)]
                if len(dd) < 30: continue
                E = dd[rng.integers(10, len(dd) - 10)]; r = trade(t, E, S)
                if r: ab.append(r["ab"])
            draws.append(np.mean(ab))
        draws = np.array(draws); print(f"{nm}: real abnormal {real*100:+.2f}%  random median {np.median(draws)*100:+.2f}%  percentile {(draws<real).mean()*100:.0f}")
    for nm, a, b in (("anticipation E-20..E-6", -20, -6), ("post E-1..E+10", -1, 10)):
        R2 = [r for t, E in zip(mem.ticker, mem.start_date) if (r := trade(t, E, S, a, b))]; d = pd.DataFrame(R2); d["y"] = d.E.dt.year; d = d[d.y >= 2013]
        print(f"secondary {nm}: TEST n={len(d)} abnormal {d.ab.mean()*100:+.2f}%  raw {d.raw.mean()*100:+.2f}%")
