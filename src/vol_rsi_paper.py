"""Paper ledger (no orders): one-day long mid-term volatility on a short-RSI spike. Source: Quantpedia 16 Dec 2026 (S. Beluska).
Rule kept on paper (doc 560, register 016): Wilder RSI(5) of VIXM crosses up through 85 at the close -> long VIXM close to next close (line A, 1 day) and
for 3 days (line B). The only cell of the source's 24 that made money after 10bp on our data in both the 1-, 2- and 3-day holds (42 signals 2011-26).
Also logs the source's own preferred cells (80/6 and 85/5) signal days so the claim can be judged forward. Judged at 15 closed trades."""
import os, sys, pandas as pd, numpy as np, yfinance as yf
OUT = "runs/vol_rsi_paper"; os.makedirs(OUT, exist_ok=True); LED = f"{OUT}/ledger.csv"
d = yf.download("VIXM", period="6mo", auto_adjust=True, progress=False)
if hasattr(d.columns, "levels"): d.columns = d.columns.get_level_values(0)
c = d["Close"].dropna()
if len(c) < 40: sys.exit("no data")
def rsi(c, n):
    x = c.diff(); u = x.clip(lower=0).ewm(alpha=1 / n, adjust=False).mean(); w = (-x.clip(upper=0)).ewm(alpha=1 / n, adjust=False).mean(); return 100 - 100 / (1 + u / w)
rows = []
for lab, n, X, hold in (("A 85/5 1d", 5, 85, 1), ("B 85/5 3d", 5, 85, 3), ("S 80/6 1d (source's pick)", 6, 80, 1)):
    r = rsi(c, n); s = (r.shift(1) < X) & (r >= X)
    for t in c.index[s]:
        i = c.index.get_loc(t)
        if i + hold < len(c): rows.append(dict(line=lab, signal=str(t.date()), entry=round(float(c.iloc[i]), 4), exit_day=str(c.index[i + hold].date()), exit=round(float(c.iloc[i + hold]), 4), ret_pct=round((float(c.iloc[i + hold]) / float(c.iloc[i]) - 1 - 0.001) * 100, 3), status="closed"))
        else: rows.append(dict(line=lab, signal=str(t.date()), entry=round(float(c.iloc[i]), 4), exit_day="", exit="", ret_pct="", status="open"))
N = pd.DataFrame(rows)
if os.path.exists(LED):
    O = pd.read_csv(LED, dtype=str); N = N.astype(str)
    O = O[~(O.status == "open")]; N = N[~(N.line + N.signal).isin(O.line + O.signal)]; N = pd.concat([O, N])
N = N[pd.to_datetime(N.signal) >= "2027-01-01"] if len(N) else N     # forward record only
N.to_csv(LED, index=False); print(N.tail(10).to_string(index=False) if len(N) else "no signals yet")
