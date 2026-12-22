"""Month-end prices for the wide US share list (Programme 2, doc 437). For every ticker with a file in data_fund/wide: month-end raw close, month-end
adjusted close (dividends and splits), splits, and each month's median daily dollar volume, from Yahoo via yfinance, 2009 on. Output three wide tables
and one long table in data_fund/wide_px/. Run from GitHub Actions. Delisted names are not on Yahoo: the survivorship limit stands and is stated in the tests."""
import os, glob, sys, time, numpy as np, pandas as pd, yfinance as yf
T = sorted(os.path.basename(f)[:-7] for f in glob.glob("data_fund/wide/*.csv.gz")); n = int(os.environ.get("WIDE_N", "0") or 0); T = T[:n] if n else T
os.makedirs("data_fund/wide_px", exist_ok=True); raw, adj, dv, spl = {}, {}, {}, []; bad = 0
for i in range(0, len(T), 100):
    ch = T[i:i + 100]
    for k in range(3):
        try: df = yf.download(ch, start="2009-01-01", auto_adjust=False, actions=True, group_by="ticker", progress=False, threads=True); break
        except Exception as e: print("retry", i, e, flush=True); time.sleep(20); df = None
    if df is None: bad += len(ch); continue
    for t in ch:
        try:
            x = df[t].dropna(subset=["Close"])
            if len(x) < 60: bad += 1; continue
            raw[t] = x["Close"].resample("ME").last(); adj[t] = x["Adj Close"].resample("ME").last(); dv[t] = (x["Close"] * x["Volume"]).resample("ME").median()
            s = x["Stock Splits"]; s = s[s > 0]; spl += [(t, d.date(), float(v)) for d, v in s.items()]
        except Exception: bad += 1
    print(i + len(ch), "done; ok", len(raw), "bad", bad, flush=True); time.sleep(2)
for nm, d in (("monthly_raw", raw), ("monthly_adj", adj), ("monthly_dollar_volume", dv)): pd.DataFrame(d).round(4).to_csv(f"data_fund/wide_px/{nm}.csv.gz")
pd.DataFrame(spl, columns=["ticker", "date", "ratio"]).to_csv("data_fund/wide_px/splits.csv", index=False); print("tickers ok", len(raw), "bad", bad); sys.exit(0 if len(raw) > 0.5 * len(T) else 1)
