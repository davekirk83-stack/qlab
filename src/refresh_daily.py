"""Bring the local daily index files in data_daily/ up to date from Yahoo's chart API (free). Added 4 Dec 2026 (doc 347): the files had stood at
6 Nov for a month, so offline checks used stale volatility (the IBS risk figure given to DK was wrong because of it). Appends completed days only
(never today's unfinished bar), in the files' own format. Run: python src/refresh_daily.py   (also run by the daily research session)."""
import json, sys, time, urllib.request, datetime as dt
import pandas as pd
T = {"NDX": "^NDX", "SPX": "^GSPC", "DJI": "^DJI", "DAX": "^GDAXI", "FTSE": "^FTSE", "RUT": "^RUT", "N225": "^N225", "GOLD": "GC=F", "VIX": "^VIX", "CAC": "^FCHI",
     "STOXX50": "^STOXX50E", "ASX": "^AXJO", "HSI": "^HSI", "IBEX": "^IBEX", "SMI": "^SSMI", "AEX": "^AEX", "TSX": "^GSPTSE", "KOSPI": "^KS11",
     # added 22 Dec 2026 (doc 430, the daily read): these had stood at 6 Nov. Same Yahoo symbols the files were built from; a jump of more than 60% on the first new row is refused.
     "BTC": "BTC-USD", "ETH": "ETH-USD", "OIL": "CL=F", "SILVER": "SI=F", "COPPER": "HG=F", "NATGAS": "NG=F", "EURUSD": "EURUSD=X", "GBPUSD": "GBPUSD=X", "USDJPY": "JPY=X", "AUDUSD": "AUDUSD=X", "USDCAD": "CAD=X"}
today = dt.datetime.now(dt.timezone.utc).date(); bad = 0
for f, tk in T.items():
    try:
        d = pd.read_csv(f"data_daily/{f}.csv", index_col=0); d.index = pd.to_datetime(d.index, utc=True); last = d.index[-1]
        u = f"https://query1.finance.yahoo.com/v8/finance/chart/{urllib.request.quote(tk)}?range=6mo&interval=1d"
        j = json.load(urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0"}), timeout=30))["chart"]["result"][0]; q = j["indicators"]["quote"][0]
        n = pd.DataFrame({k: q[k] for k in ("open", "high", "low", "close")}, index=pd.to_datetime(j["timestamp"], unit="s", utc=True)).dropna()
        n = n[(n.index.normalize() > last.normalize()) & (n.index.date < today)]; n = n[[c for c in d.columns if c in n.columns]]
        if len(n) and abs(float(n.close.iloc[0]) / float(d.close.iloc[-1]) - 1) > 0.6: print(f"{f}: first new close {float(n.close.iloc[0]):.4f} v file {float(d.close.iloc[-1]):.4f} - scale mismatch, not appended"); n = n.iloc[:0]
        if len(n):
            n.index = n.index.normalize() + (last - last.normalize())            # keep the file's own time-of-day stamp
            pd.concat([d, n.reindex(columns=d.columns)]).to_csv(f"data_daily/{f}.csv")
        print(f"{f:8s} {tk:10s} was {last.date()} +{len(n)} rows -> {(n.index[-1] if len(n) else last).date()} close {float((n if len(n) else d).close.iloc[-1]):.1f}")
    except Exception as e: bad += 1; print(f"{f}: FAILED {e}")
    time.sleep(0.4)
sys.exit(1 if bad > 10 else 0)
