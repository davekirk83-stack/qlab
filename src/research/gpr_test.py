"""Doc 437 part 2 - gold and oil after a spike in geopolitical risk. Rules fixed before the run.
DATA  Caldara-Iacoviello daily Geopolitical Risk index (newspaper-based, 1985-; data_risk/gpr_daily.csv; published with a lag of days, so this is a
 historical read: a live version would use the news brief). Gold and oil front futures closes 2000-08 on (data_commod GOLD, WTI; non-positive dropped)
 for the next day; funds GLD / USO for 5 and 20 days (roll cost included).
SPIKE  the index's 7-day average is more than 2 of its own trailing 250-day standard deviations above its trailing 250-day mean, first day of each spike
 (no new spike within 20 days). Also the "threats" and "acts" sub-indices if present.
MEASURE gold and oil over the next 1, 5, 20 trading days from the close of the spike day (and from the close a day later, to allow for news timing) v all days.
A read, no pass mark; t across spikes."""
import numpy as np, pandas as pd
G = pd.read_csv("data_risk/gpr_daily.csv"); print(list(G.columns)[:12]); dc = [c for c in G.columns if c.lower() in ("date", "day")][0]
G["date"] = pd.to_datetime(G[dc].astype(str), errors="coerce") if G[dc].dtype != "int64" else pd.to_datetime(G[dc].astype(str), format="%Y%m%d", errors="coerce"); G = G.dropna(subset=["date"]).set_index("date").sort_index()
def px(f, col="Adj Close"): d = pd.read_csv(f"data_commod/{f}.csv", index_col=0, parse_dates=True)[col].dropna(); return d[(d > 0) & (d.index < "2026-12-22")]
P = {"gold": px("ETF_GLD"), "oil": px("ETF_USO")}; print("index to", G.index[-1].date())
for col in [c for c in ("GPRD", "GPRD_THREAT", "GPRD_ACT") if c in G.columns]:
    s = pd.to_numeric(G[col], errors="coerce").dropna(); m7 = s.rolling(7).mean(); z = (m7 - m7.rolling(250).mean().shift(1)) / m7.rolling(250).std().shift(1); hot = z > 2; ev = []; last = None
    for d in hot[hot].index:
        if last is None or (d - last).days > 28: ev.append(d)
        last = d
    ev = [d for d in ev if d >= pd.Timestamp("2006-06-01")]; print(f"== {col}: {len(ev)} spikes since mid-2006; latest reading z {z.dropna().iloc[-1]:+.1f}; last five: {[str(d.date()) for d in ev[-5:]]}")
    for nm, p in P.items():
        for lag in (0, 1):
            out = []
            for k in (1, 5, 20):
                f = p.shift(-(k + lag)) / p.shift(-lag) - 1; x = pd.Series([f.asof(d) if d in f.index else f.reindex(f.index.union([d])).sort_index().ffill().get(d, np.nan) for d in ev]).dropna(); pos = p.index.searchsorted(pd.DatetimeIndex(ev)); pos = pos[pos < len(p)]; x = f.iloc[pos].dropna()
                out.append(f"{k:2d}d {100*x.mean():+5.2f}% (all {100*f.mean():+.2f}%) up {100*(x>0).mean():3.0f}% t {x.mean()/(x.std()/len(x)**.5):+.1f}")
            print(f"  {nm:4s} entered {'at the first close on or after the spike' if lag == 0 else 'one day later'}: " + " | ".join(out))
