"""Paper ledger (no orders): Connors & Alvarez "Multiple Days Down" (2009). Doc 564, register 022.
Line S (source rule): close above the 200-day average, below the 5-day average, down on at least 4 of the last 5 days -> long at the close; out at the first
close above the 5-day average. Line N: the same on US Tech 100 without the 200-day filter (the strongest version in the test: +59bp a trade 2009-26).
US 500 and US Tech 100. 1bp spread + 1.9bp a night charged. It overlaps the CON book on about 95% of its days (doc 564), so this ledger is a measurement
of the rule on its own, forward from 1 Jan 2027; judged at 15 closed trades a line."""
import os, sys, pandas as pd, numpy as np, yfinance as yf
OUT = "runs/mdd_paper"; os.makedirs(OUT, exist_ok=True); rows = []
for nm, t in (("US500", "^GSPC"), ("USTECH", "^NDX")):
    d = yf.download(t, period="2y", auto_adjust=False, progress=False)
    if hasattr(d.columns, "levels"): d.columns = d.columns.get_level_values(0)
    c = d["Close"].dropna()
    if len(c) < 260: continue
    dn = (c < c.shift(1)).astype(int).rolling(5).sum() >= 4; b5 = c < c.rolling(5).mean(); a200 = c > c.rolling(200).mean(); x = (c > c.rolling(5).mean()).values
    for line, e in (("S source", (dn & b5 & a200).values), ("N no 200-day filter", (dn & b5).values)):
        if line.startswith("N") and nm != "USTECH": continue
        i = 0; v = c.values; n = len(v)
        while i < n:
            if e[i]:
                j = i + 1
                while j < n and not x[j]: j += 1
                if c.index[i] >= pd.Timestamp("2027-01-01"):
                    if j < n: rows.append(dict(market=nm, line=line, entry=str(c.index[i].date()), exit=str(c.index[j].date()), net_bp=round((v[j] / v[i] - 1) * 1e4 - 1 - 1.9 * (j - i), 1), status="closed"))
                    else: rows.append(dict(market=nm, line=line, entry=str(c.index[i].date()), exit="", net_bp="", status="open"))
                i = j if j < n else n
            else: i += 1
L = pd.DataFrame(rows, columns=["market", "line", "entry", "exit", "net_bp", "status"]); L.to_csv(f"{OUT}/ledger.csv", index=False); print(L.tail(8).to_string(index=False) if len(L) else "no signals yet")
