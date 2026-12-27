"""Doc 479 - commodity trend PAPER book (no orders anywhere). DK 26 Dec: "I feel like you can work on these and get them into profit".
Rule (src/research/commod_trend_carry.py M5; fixed): for each of 13 commodities, at each month end: long if its ETF's 12-month return is above zero, else short;
stake = 15% / its 60-day annualised volatility, capped at 2 units; held for the next month. Signals and results are measured on the commodity ETFs
(their returns include the cost of rolling futures). Costs charged: 0.10% of stake each time a position changes, and 1% a year (IG's forward contracts: about 0.7% a year in roll spread if rolled quarterly, 1.3% if every contract - checker 481, from IG's published spreads; on IG's daily-funded bets the 3% a year charge takes most of the profit, so this book assumes forwards).
Test 2008-26 (checker 481): +2 to +3% a year on the stake after realistic costs, t 1.4-1.8, both halves alike, worst year -13%, worst fall -16%, 4 losing years of 19;
a third of the profit came from 2014-15 and it is the best of five rules tried. Made money; not proven. Too big for the present pot at IG's minimum stakes: paper only.
PAPER START: positions set at the December 2026 month end, results counted from January 2027. Judged at 24 months, or earlier if the fall from a peak passes 20%.
Writes runs/commod_trend/latest.md and ledger.csv (one row per market per completed month)."""
import os, numpy as np, pandas as pd
PAIRS = ["USO", "BNO", "UNG", "UGA", "GLD", "SLV", "PPLT", "PALL", "CPER", "CORN", "WEAT", "SOYB", "CANE"]
NAME = {"USO": "US crude", "BNO": "Brent", "UNG": "Natural gas", "UGA": "Gasoline", "GLD": "Gold", "SLV": "Silver", "PPLT": "Platinum", "PALL": "Palladium", "CPER": "Copper", "CORN": "Corn", "WEAT": "Wheat", "SOYB": "Soybeans", "CANE": "Sugar"}
START = pd.Timestamp("2026-12-31"); rows = []; now = []
for e in PAIRS:
    c = pd.read_csv(f"data_commod/ETF_{e}.csv", index_col=0, parse_dates=True)["Adj Close"].dropna(); c = c[~c.index.isin(pd.to_datetime(["2014-12-04", "2015-02-02"]))] if e == "CPER" else c;   # two bad CPER prints (checker 481)
    m = c.resample("ME").last(); done = m[m.index <= c.index[-1] + pd.offsets.MonthEnd(0)]
    complete = m.index[m.index <= c.index[-1]] if c.index[-1] == c.index[-1] + pd.offsets.BMonthEnd(0) else m.index[:-1]      # month ends that have fully passed
    mom = m / m.shift(12) - 1; vol = (c.pct_change().rolling(60).std() * np.sqrt(252)).resample("ME").last(); pos = (np.sign(mom) * (0.15 / vol).clip(upper=2))
    r = m.pct_change(); p = pos.shift(1); net = p * r - 0.001 * (p - p.shift(1)).abs().fillna(0) - 0.01 / 12 * p.abs()
    for d in complete:
        if d > START and pd.notna(net.get(d)): rows.append(dict(month=d.strftime("%Y-%m"), market=NAME[e], stake=round(float(p[d]), 2), etf_return_pct=round(100 * float(r[d]), 2), net_pct=round(100 * float(net[d]), 3)))
    last = complete[-1]; cur = float(pos[last]); mtd = float(c.iloc[-1] / m[last] - 1)
    now.append((NAME[e], "long" if cur > 0 else "short", abs(cur), 100 * float(mom[last]), 100 * float(vol[last]), 100 * mtd, 100 * mtd * cur, last))
L = pd.DataFrame(rows); L.to_csv("runs/commod_trend/ledger.csv", index=False)
o = [f"# Commodity trend paper book, prices to {pd.read_csv('data_commod/ETF_GLD.csv', index_col=0, parse_dates=True).index[-1].date()}", "", "Paper only. Long what has risen over 12 months, short what has fallen; smaller stakes in wilder markets. Counted from January 2027.", "",
     f"Positions set at the {now[0][7].strftime('%B %Y')} month end:", "", "| Market | Side | Stake (units) | 12-month return | Volatility | This month so far | On the stake |", "|---|---|---|---|---|---|---|"]
o += [f"| {n} | {s} | {k:.2f} | {mo:+.0f}% | {v:.0f}% | {mt:+.1f}% | {st:+.1f}% |" for n, s, k, mo, v, mt, st, _ in now]
if len(L):
    pf = L.groupby("month").net_pct.mean(); o += ["", f"Completed months: {len(pf)}; book result {pf.sum():+.1f}% on the stake (average of the 13 markets); worst month {pf.min():+.1f}%."]
else: o += ["", "No completed month yet."]
open("runs/commod_trend/latest.md", "w").write("\n".join(o) + "\n"); print("\n".join(o))
