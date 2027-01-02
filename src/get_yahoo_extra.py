"""Data only (no trading): Yahoo daily history for the tickers in env TICKERS (comma separated) -> data_hist/<T>_yahoo.csv. 2 Jan 2027."""
import os, sys, yfinance as yf
os.makedirs("data_hist", exist_ok=True)
for t in [x.strip() for x in os.environ.get("TICKERS", "").split(",") if x.strip()]:
    try:
        d = yf.download(t, start="1990-01-01", auto_adjust=False, progress=False, timeout=30)
        if hasattr(d.columns, "levels"): d.columns = d.columns.get_level_values(0)
        if len(d): d.to_csv(f"data_hist/{t.replace('^', '')}_yahoo.csv"); print(t, len(d), d.index[0].date(), d.index[-1].date(), flush=True)
        else: print(t, "no data", flush=True)
    except Exception as e: print(t, "failed", e, flush=True)
