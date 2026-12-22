"""Doc 439 part 2 - what bonds did in all of this (DK 22 Dec 17:49: "We also haven't talked about bond behaviour in all of this"). Rules fixed before the run.
DATA  US Treasury yields, daily: 10-year (FRED DGS10, 1962-), 2-year (DGS2, 1976-), 10-year inflation expectation (T10YIE, 2003-); monthly 10-year (GS10) for
 the 1970s. A yield going UP means bond prices going DOWN. Rough price effect on a 10-year bond: about 8% for each 1 percentage point.
B1 WAR DAYS  the same event list as war_oil.py: change in the 10-year and 2-year yield on the day, and over the next 5, 20 and 60 trading days (in hundredths
   of a percentage point, "bp"). Flight to safety = yields fall; inflation scare = yields rise.
B2 OIL SHOCKS  the five named shocks of doc 437: 10-year yield at the start, at oil's peak, and 6 and 12 months after oil's peak.
B3 BY REGIME, all days 1987-2026: the 10-year yield's change on days Brent rose by more than 2 of its own 60-day standard deviations, split by whether
   inflation was already high (consumer prices up more than 3% on a year before, known with a month's lag) or not; and the following 5 and 20 days.
A read; no pass mark."""
import numpy as np, pandas as pd
def fred(n): d = pd.read_csv(f"data_risk/{n}.csv"); d.columns = ["date", "v"]; d["date"] = pd.to_datetime(d.date); return pd.to_numeric(d.set_index("date").v, errors="coerce").dropna()
Y10, Y2, BE, B, CPI, G10 = fred("DGS10"), fred("DGS2"), fred("T10YIE"), fred("DCOILBRENTEU"), fred("CPIAUCSL"), fred("GS10"); B = B[B > 0]; print("10-year now", Y10.iloc[-1], "on", Y10.index[-1].date(), "| 2-year", Y2.iloc[-1], "| inflation expectation", BE.iloc[-1])
g26 = B.pct_change()["2026-02-01":"2026-03-31"].idxmax(); EV = [("Kuwait invaded", "1990-08-02"), ("Desert Storm (announced)", "1991-01-17"), ("Iraq invasion (announced)", "2003-03-20"), ("Israel-Lebanon", "2006-07-12"), ("Libya", "2011-02-22"), ("ISIS Mosul", "2014-06-10"), ("Abqaiq", "2019-09-16"), ("Soleimani", "2020-01-03"), ("Ukraine", "2022-02-24"), ("Hamas attack", "2023-10-09"), ("Iran strike 1", "2024-04-15"), ("Iran strike 2", "2024-10-01"), ("Israel hits Iran", "2025-06-13"), ("Gulf war 2026", str(g26.date()))]
def ch(s, d, k):
    i = s.index.searchsorted(pd.Timestamp(d)); return round(100 * (s.iloc[min(i + k, len(s) - 1)] - s.iloc[i - 1 if k == 0 else i])) if i + k < len(s) + (k == 0) and i < len(s) else np.nan
T = pd.DataFrame([dict(event=n, day=d, y10=Y10.asof(pd.Timestamp(d)), on_day=ch(Y10, d, 0), d5=ch(Y10, d, 5), d20=ch(Y10, d, 20), d60=ch(Y10, d, 60), two_yr_on_day=ch(Y2, d, 0), two_yr_d20=ch(Y2, d, 20)) for n, d in EV]); print("== B1 10-year yield around war days (bp; minus = bonds rallied)"); print(T.to_string(index=False))
print("  averages: " + " | ".join(f"{c} avg {T[c].mean():+.0f}bp, yields fell in {int((T[c]<0).sum())}/{T[c].notna().sum()}" for c in ("on_day", "d5", "d20", "d60")))
print("== B2 10-year yield through the oil shocks (monthly averages)")
for nm, a, p in (("1973 embargo", "1973-10", "1974-01"), ("1979 Iran", "1978-12", "1980-04"), ("1990 Kuwait", "1990-07", "1990-10"), ("2022 Ukraine", "2021-12", "2022-06"), ("2026 Gulf", "2026-01", "2026-11")):
    a, p = pd.Timestamp(a + "-01"), pd.Timestamp(p + "-01"); g = lambda d: G10.get(d, np.nan); print(f"  {nm:13s} start {g(a):5.2f} -> oil's peak {g(p):5.2f} ({g(p)-g(a):+.2f}) -> 6 months on {g(p + pd.DateOffset(months=6)):5.2f} -> 12 months on {g(p + pd.DateOffset(months=12)):5.2f}")
print("== B3 10-year yield on big oil-up days, by inflation regime (1987-2026)")
r = B.pct_change(); z = r / r.rolling(60).std().shift(1); infl = (CPI / CPI.shift(12) - 1).shift(1).reindex(Y10.index, method="ffill"); d0 = Y10.diff(); ix = Y10.index.intersection(z.index); up = z.reindex(ix) > 2; dn = z.reindex(ix) < -2
for lab, m in (("inflation above 3%", infl.reindex(ix) > 0.03), ("inflation 3% or below", infl.reindex(ix) <= 0.03)):
    for nm, e in (("oil up big", up), ("oil down big", dn)):
        x = e & m; f5 = (Y10.shift(-5) - Y10).reindex(ix); f20 = (Y10.shift(-20) - Y10).reindex(ix); print(f"  {lab:22s} {nm:12s} days {int(x.sum()):4d}  yield same day {100*d0.reindex(ix)[x].mean():+5.1f}bp  next 5 days {100*f5[x].mean():+5.1f}bp  next 20 days {100*f20[x].mean():+5.1f}bp")
