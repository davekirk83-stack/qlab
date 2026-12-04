"""Doc 332 - DK's event and calendar rule (4 Dec 11:36) applied to the books we already trade or hold on demo. Day-level: each sleeve's daily result on event days
against its other ACTIVE days (days with a non-zero result), 2016-Nov 2026, split into halves at 1 Jul 2021.
Sleeves: noise momentum, Williams breakout (WVB), S3, overnight-fear (ONF) from runs/research/stack_book_daily.csv (doc 294); RSI4, RSI4L, TPS (six-market average) from
the checker's simulator src/research/dipsim_clean.py; the IBS dip book on US Tech 100 from src/research/ladder_ibs.py (version A).
Events: payrolls day (first Friday), the day before payrolls, CPI day, FOMC statement day (from 2018). Calendar months. A sit-out is PROPOSED only when the event days are
worse than the other active days in both halves AND removing them raises the sleeve's Sharpe; it would still need confirming on other data before any live change."""
import sys, io, contextlib, numpy as np, pandas as pd
sys.path.insert(0, "src"); sys.path.insert(0, "src/research"); import fomc, dipsim_clean as m
S = pd.read_csv("runs/research/stack_book_daily.csv", index_col=0); S.index = pd.to_datetime(S.index, utc=True).tz_localize(None).normalize(); S = S[["NM US Tech 100", "WVB US Tech 100", "S3", "ONF"]]
spx = m.load("SPX"); su = spx.close > spx.ma
for book in ("RSI4", "RSI4L", "TPS"):
    P = pd.DataFrame({k: m.sim(d := m.load(f), book, "A", su.reindex(d.index, method="ffill").fillna(False).values) for k, f in m.MK.items()}).fillna(0.0).mean(axis=1)
    P.index = P.index.tz_localize(None).normalize(); S[book + " (6 markets)"] = P.reindex(S.index).fillna(0.0)
src = open("src/research/ladder_ibs.py").read(); ns = {}
with contextlib.redirect_stdout(io.StringIO()): exec(src[:src.index("res = {}")], ns)
ib, _, _ = ns["run"](ns["load"]("NDX"), 0, 0); ib.index = ib.index.tz_localize(None).normalize(); S["IBS US Tech 100"] = ib.reindex(S.index).fillna(0.0)
bd = pd.bdate_range("2015-12-01", "2027-01-31"); nfp = pd.DatetimeIndex([x for x in bd if x.dayofweek == 4 and x.day <= 7]); pre = pd.DatetimeIndex([bd[bd.get_loc(x) - 1] for x in nfp])
cpi = pd.to_datetime(open("data_cpi_dates.txt").read().split()); fo = pd.DatetimeIndex(fomc.FOMC).tz_localize(None) if pd.DatetimeIndex(fomc.FOMC).tz is not None else pd.DatetimeIndex(fomc.FOMC)
EV = {"Payrolls day": nfp, "Day before payrolls": pre, "CPI day": cpi, "FOMC day": fo}; half = pd.Timestamp("2021-07-01"); sh = lambda x: x.mean() / x.std() * np.sqrt(252) if x.std() > 0 else np.nan
for col in S.columns:
    r = S[col] * 1e4; act = r != 0; print(f"\n=== {col}: active days {int(act.sum())}, mean {r[act].mean():+.1f}bp on active days, Sharpe {sh(S[col]):.2f}")
    for ev, D in EV.items():
        e = act & r.index.isin(D); o = act & ~r.index.isin(D); h1 = r.index < half
        a1, b1, a2, b2 = r[e & h1].mean(), r[o & h1].mean(), r[e & ~h1].mean(), r[o & ~h1].mean(); x, y = r[e], r[o]
        t = (x.mean() - y.mean()) / np.sqrt(x.var() / max(len(x), 1) + y.var() / len(y)) if len(x) > 5 else np.nan; s2 = sh(S[col].where(~S.index.isin(D), 0.0))
        flag = "PROPOSE" if (a1 < b1 and a2 < b2 and s2 > sh(S[col]) + 0.02) else ""
        print(f"  {ev:20s} n {len(x):4d} mean {x.mean():+7.1f} vs {y.mean():+6.1f} (t {t:+.2f}) | halves {a1:+.0f} vs {b1:+.0f}, {a2:+.0f} vs {b2:+.0f} | Sharpe without {s2:.2f} {flag}")
    mo = r[act].groupby(r[act].index.month).mean(); m1 = r[act & (r.index < half)].groupby(r[act & (r.index < half)].index.month).mean(); m2 = r[act & (r.index >= half)].groupby(r[act & (r.index >= half)].index.month).mean()
    bad = [int(k) for k in mo.index if m1.get(k, 0) < 0 and m2.get(k, 0) < 0]; print("  months (mean bp on active days):", {int(k): round(v, 1) for k, v in mo.items()}, "| negative in both halves:", bad or "none")
