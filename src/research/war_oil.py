"""Doc 439 - "whenever a war breaks out, especially in the Middle East, immediately take out an oil long" (DK 22 Dec 2026 17:49). Rules fixed before the run.
EVENTS (the list is fixed here, before looking at prices; first trading day on which the market could react):
 SURPRISE outbreaks / attacks: 1990-08-02 Iraq invades Kuwait | 2006-07-12 Israel-Lebanon war | 2011-02-21 Libya uprising hits oil | 2014-06-10 ISIS takes
  Mosul | 2019-09-16 Abqaiq attack on Saudi oil plant | 2020-01-03 Soleimani killed | 2022-02-24 Russia invades Ukraine (not Middle East; kept apart) |
  2023-10-09 Hamas attack | 2024-04-15 Iran's first direct strike on Israel | 2024-10-01 Iran missile strike on Israel | 2025-06-13 Israel strikes Iran |
  2026 Gulf war: the largest one-day rise in Brent in February-March 2026 (date taken from the data; marked as such).
 ANNOUNCED wars (the build-up was public for months): 1991-01-17 Desert Storm | 2003-03-20 invasion of Iraq.
DATA  daily spot Brent (FRED DCOILBRENTEU, 1987-) and WTI (DCOILWTICO, 1986-), to 15 Dec 2026. Spot, so no roll cost: a spread bet or fund would do a
 little worse over months. MEASURE: the move ON the day (which you only catch if you are already in, or get in within minutes), then from that day's
 close over the next 1, 5, 20 and 60 trading days; and the best and worst point reached within 20 days (how far it ran, how much heat).
A read to design a book from; no pass mark. 12 events is 12 observations."""
import numpy as np, pandas as pd
def fred(n): d = pd.read_csv(f"data_risk/{n}.csv"); d.columns = ["date", "v"]; d["date"] = pd.to_datetime(d.date); return pd.to_numeric(d.set_index("date").v, errors="coerce").dropna()
B, W = fred("DCOILBRENTEU"), fred("DCOILWTICO"); B = B[B > 0]; W = W[W > 0]; r = B.pct_change(); g26 = r["2026-02-01":"2026-03-31"].idxmax()
S = ["1990-08-02", "2006-07-12", "2011-02-21", "2014-06-10", "2019-09-16", "2020-01-03", "2022-02-24", "2023-10-09", "2024-04-15", "2024-10-01", "2025-06-13", str(g26.date())]; A = ["1991-01-17", "2003-03-20"]
NAME = dict(zip(S + A, ["Kuwait invaded", "Israel-Lebanon", "Libya", "ISIS Mosul", "Abqaiq", "Soleimani", "Ukraine", "Hamas attack", "Iran strike 1", "Iran strike 2", "Israel hits Iran", "Gulf war 2026 (from data)", "Desert Storm", "Iraq invasion"]))
def row(p, d):
    i = p.index.searchsorted(pd.Timestamp(d)); c = p.iloc[i]; f = lambda k: 100 * (p.iloc[min(i + k, len(p) - 1)] / c - 1) if i + k < len(p) else np.nan; w = p.iloc[i + 1:i + 21] / c - 1
    return dict(day=str(p.index[i].date()), price=round(c, 1), on_day=round(100 * (c / p.iloc[i - 1] - 1), 1), d1=round(f(1), 1), d5=round(f(5), 1), d20=round(f(20), 1), d60=round(f(60), 1), best20=round(100 * w.max(), 1), worst20=round(100 * w.min(), 1))
for lab, L in (("SURPRISE", S), ("ANNOUNCED", A)):
    T = pd.DataFrame([dict(event=NAME[d], **row(B, d)) for d in L]); print("==", lab, "(Brent)"); print(T.to_string(index=False))
    if lab == "SURPRISE":
        for nm, X in (("all 12", T), ("Middle East only (ex Ukraine)", T[T.event != "Ukraine"]), ("ex 1990 and 2026", T[~T.event.isin(["Kuwait invaded", "Gulf war 2026 (from data)"])])):
            print(f"  {nm:30s} " + " | ".join(f"{c} avg {X[c].mean():+5.1f}% med {X[c].median():+5.1f}% up {int((X[c]>0).sum())}/{X[c].notna().sum()}" for c in ("on_day", "d1", "d5", "d20", "d60")) + f" | best in 20d avg {X.best20.mean():+.1f}% worst {X.worst20.mean():+.1f}%")
base = {k: 100 * (B.shift(-k) / B - 1)["1990":].mean() for k in (1, 5, 20, 60)}; print("ordinary Brent since 1990:", {k: round(v, 2) for k, v in base.items()})
TW = pd.DataFrame([dict(event=NAME[d], **row(W, d)) for d in S]); print("WTI check, surprise events: " + " | ".join(f"{c} avg {TW[c].mean():+.1f}% up {int((TW[c]>0).sum())}/12" for c in ("on_day", "d1", "d5", "d20", "d60")))
