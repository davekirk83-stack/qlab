"""Doc 441 - a contingency for a Covid-type outbreak or lockdown? What happened. (DK 22 Dec 2026 18:09.) Event list fixed before looking at prices.
EVENTS (first trading day the market could react):
 OTHER OUTBREAK ALERTS: 2003-03-12 WHO global alert on SARS | 2009-04-27 swine flu, WHO emergency (declared Sat 25 Apr) | 2014-08-08 WHO emergency on Ebola |
  2016-02-01 WHO emergency on Zika | 2022-07-25 WHO emergency on mpox (declared Sat 23 Jul).
 COVID, step by step: 2020-01-23 Wuhan locked down | 2020-01-30 WHO declares an emergency | 2020-02-24 first lockdowns OUTSIDE China (northern Italy, announced
  over the weekend) | 2020-03-09 all Italy locked down; oil price war | 2020-03-11 WHO says "pandemic"; US bans travel from Europe that night |
  2020-03-23 the low (Fed unlimited buying) - shown for reference, not a signal anyone had.
 LATER WAVES: 2021-11-26 Omicron named a variant of concern.
DATA daily: S&P 500 (data_daily/SPX.csv), Brent spot (FRED), gold fund GLD, US 10-year yield (FRED). MEASURE on the day, then from that close over 5, 20
and 60 trading days; for the 10-year the change in yield (bp). A read to decide whether a contingency book makes sense; no pass mark."""
import numpy as np, pandas as pd
def fred(n): d = pd.read_csv(f"data_risk/{n}.csv"); d.columns = ["date", "v"]; d["date"] = pd.to_datetime(d.date); return pd.to_numeric(d.set_index("date").v, errors="coerce").dropna()
s = pd.read_csv("data_daily/SPX.csv", index_col=0); s.index = pd.to_datetime(s.index, utc=True).tz_localize(None).normalize(); S = s.close.astype(float); B = fred("DCOILBRENTEU"); B = B[B > 0]; Y = fred("DGS10")
g = pd.read_csv("data_commod/ETF_GLD.csv", index_col=0, parse_dates=True)["Adj Close"].dropna()
EV = [("SARS alert", "2003-03-12"), ("Swine flu emergency", "2009-04-27"), ("Ebola emergency", "2014-08-08"), ("Zika emergency", "2016-02-01"), ("Mpox emergency", "2022-07-25"), ("Wuhan locked down", "2020-01-23"), ("WHO emergency (Covid)", "2020-01-30"),
      ("Italy: first lockdowns outside China", "2020-02-24"), ("All Italy locked; oil price war", "2020-03-09"), ("WHO 'pandemic'; US travel ban", "2020-03-11"), ("(the low, for reference)", "2020-03-23"), ("Omicron named", "2021-11-26")]
def mv(p, d, k, bp=False):
    i = p.index.searchsorted(pd.Timestamp(d))
    if i >= len(p) or i + k >= len(p): return np.nan
    a = p.iloc[i - 1] if k == 0 else p.iloc[i]; b = p.iloc[i + k]; return round(100 * (b - a)) if bp else round(100 * (b / a - 1), 1)
rows = []
for n, d in EV:
    r = dict(event=n, day=d)
    for nm, p, bp in (("S&P", S, False), ("Brent", B, False), ("gold", g, False), ("10yr_bp", Y, True)):
        for k, lab in ((0, "day"), (5, "5d"), (20, "20d"), (60, "60d")): r[f"{nm} {lab}"] = mv(p, d, k, bp)
    rows.append(r)
T = pd.DataFrame(rows); pd.set_option("display.width", 250); pd.set_option("display.max_columns", 30)
for nm in ("S&P", "Brent", "gold", "10yr_bp"): print(f"== {nm}"); print(T[["event", "day"] + [c for c in T.columns if c.startswith(nm + " ")]].to_string(index=False))
c = lambda p, a, b: round(100 * (p.asof(pd.Timestamp(b)) / p.asof(pd.Timestamp(a)) - 1), 1)
print("== Covid, peak to trough and after")
for nm, p in (("S&P 500", S), ("Brent", B), ("gold", g)):
    print(f"  {nm:8s} 19 Feb -> 23 Mar 2020 {c(p,'2020-02-19','2020-03-23'):+6.1f}% | 23 Mar -> 23 Jun {c(p,'2020-03-23','2020-06-23'):+6.1f}% | 19 Feb -> 31 Dec 2020 {c(p,'2020-02-19','2020-12-31'):+6.1f}% | lowest close {p['2020-02-19':'2020-06-30'].idxmin().date()} at {p['2020-02-19':'2020-06-30'].min():.1f}")
print(f"  10-year  19 Feb {Y.asof(pd.Timestamp('2020-02-19'))} -> 9 Mar {Y.asof(pd.Timestamp('2020-03-09'))} -> 18 Mar {Y.asof(pd.Timestamp('2020-03-18'))} -> 23 Mar {Y.asof(pd.Timestamp('2020-03-23'))} -> 31 Dec {Y.asof(pd.Timestamp('2020-12-31'))}")
print(f"  gold fund 9 Mar -> 19 Mar 2020 {c(g,'2020-03-09','2020-03-19'):+.1f}% (sold with everything in the dash for cash), then to 6 Aug {c(g,'2020-03-19','2020-08-06'):+.1f}%")
