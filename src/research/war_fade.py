"""Doc 444 - sell the war spike. Rules fixed before the run. Follows checker 439: two months after a war outbreak oil was lower in 18 of 25 events.
EVENT LIST (fixed here: my 12 plus the 13 the checker added; first trading day the market could react; nothing dropped for its outcome):
 1990-08-02 2001-09-17 2002-04-08 2006-07-12 2008-08-08 2011-02-22 2011-03-21 2013-08-27 2014-06-10 2017-06-05 2018-04-16 2019-06-13 2019-06-20 2019-09-16
 2020-01-03 2021-05-10 2022-02-24 2022-03-07 2023-10-09 2024-01-12 2024-04-15 2024-04-19 2024-10-01 2025-06-13 2026-03-02 (first 4% day of the Gulf war).
TRADE  SHORT oil at the close of trading day 5 after the event (D5), cover at the close of day 60 (55 trading days). Also D5->D20, D5->D40, D10->D60, D1->D60.
PRICES spot Brent (FRED, 1987-) for the long history; tradeable: Brent front future (data_commod BRENT, Yahoo; has roll jumps) and the funds BNO (2010-)
 and USO (2006-), which include the roll (a short EARNS the roll cost in contango and pays it in backwardation - wars often mean backwardation).
COST  12bp round trip (IG Brent spread about 5.5bp each way) and nothing for financing on a spread-bet short (IG pays or charges little either way; stated).
CONTROLS (is it war, or is it any spike?): (a) Brent's ordinary 55-day move; (b) every day since 1990 on which Brent's 5-day rise was more than 8% and no
 listed war was within the previous 10 trading days, first such day per 20: the following D5->D60.
ALSO a version with a stop: cover if the close is 10% above the entry (closes only), since the losers are the wars where supply is really lost.
A LEAD = the short makes money after costs on spot AND on both funds, wins at least 60% of events, positive in each half of the list by date, and beats
control (b). Then the checker (stops within the day, events list audit)."""
import numpy as np, pandas as pd
def fred(n): d = pd.read_csv(f"data_risk/{n}.csv"); d.columns = ["date", "v"]; d["date"] = pd.to_datetime(d.date); return pd.to_numeric(d.set_index("date").v, errors="coerce").dropna()
def px(f, col): d = pd.read_csv(f"data_commod/{f}.csv", index_col=0, parse_dates=True)[col].dropna(); return d[(d > 0) & (d.index < "2026-12-23")]
P = {"spot Brent": fred("DCOILBRENTEU"), "Brent future": px("BRENT", "Close"), "Brent fund (BNO)": px("ETF_BNO", "Adj Close"), "WTI fund (USO)": px("ETF_USO", "Adj Close")}; P["spot Brent"] = P["spot Brent"][P["spot Brent"] > 0]
EV = "1990-08-02 2001-09-17 2002-04-08 2006-07-12 2008-08-08 2011-02-22 2011-03-21 2013-08-27 2014-06-10 2017-06-05 2018-04-16 2019-06-13 2019-06-20 2019-09-16 2020-01-03 2021-05-10 2022-02-24 2022-03-07 2023-10-09 2024-01-12 2024-04-15 2024-04-19 2024-10-01 2025-06-13 2026-03-02".split(); C = 0.0012
def leg(p, d, a, b, stop=None):
    i = p.index.searchsorted(pd.Timestamp(d))
    if i >= len(p) or (p.index[i] - pd.Timestamp(d)).days > 5 or i + b >= len(p): return np.nan
    e = p.iloc[i + a]
    if stop:
        for k in range(a + 1, b + 1):
            if p.iloc[i + k] >= e * (1 + stop): return 1 - p.iloc[i + k] / e - C
    return 1 - p.iloc[i + b] / e - C
def rep(lab, x):
    x = pd.Series(x).dropna(); h = len(x) // 2
    return f"{lab:34s} n {len(x):2d} avg {100*x.mean():+6.2f}% med {100*x.median():+6.2f}% won {int((x>0).sum())}/{len(x)} worst {100*x.min():+6.1f}% best {100*x.max():+6.1f}% t {x.mean()/(x.std()/len(x)**.5):+.2f} halves {100*x.iloc[:h].mean():+.1f}/{100*x.iloc[h:].mean():+.1f}"
for nm, p in P.items():
    print("==", nm, f"({p.index[0].date()} -)")
    for lab, a, b in (("short D5 -> D60", 5, 60), ("short D5 -> D20", 5, 20), ("short D5 -> D40", 5, 40), ("short D10 -> D60", 10, 60), ("short D1 -> D60", 1, 60)): print("  " + rep(lab, {d: leg(p, d, a, b) for d in EV}))
    print("  " + rep("short D5 -> D60, cover at +10%", {d: leg(p, d, 5, 60, 0.10) for d in EV})); base = (1 - p.shift(-55) / p - C).dropna(); print(f"  ordinary 55-day short, any day: avg {100*base.mean():+.2f}% won {100*(base>0).mean():.0f}%")
S = P["spot Brent"]; S = S[S.index >= "1990-01-01"]; r5 = S / S.shift(5) - 1; evi = [S.index.searchsorted(pd.Timestamp(d)) for d in EV]; ctl = []; last = -99
for i in range(10, len(S) - 61):
    if r5.iloc[i] > 0.08 and i - last > 20 and not any(0 <= i - e <= 10 for e in evi): ctl.append(1 - S.iloc[i + 55] / S.iloc[i] - C); last = i
print("== control (b): Brent up more than 8% in 5 days with no listed war in the previous 10 days, then short for 55 days"); print("  " + rep("non-war spikes", ctl))
print("== each event, spot Brent: move D0->D5 then the short D5->D60"); print("  " + "  ".join(f"{d} {100*(-(leg(S, d, 0, 5) + C)):+.0f}/{100*leg(S, d, 5, 60):+.0f}" for d in EV if not np.isnan(leg(S, d, 5, 60))))
