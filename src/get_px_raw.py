"""Closes not adjusted for dividends, plus splits and dividends, for the US share list (yfinance): needed to turn filed share counts into market value
on each date (doc 408 history test). Data only. Writes data_fund/px/<T>.csv.gz"""
import os, glob, pandas as pd, yfinance as yf
os.makedirs("data_fund/px", exist_ok=True)
ticks = sorted(os.path.basename(f)[:-7] for f in glob.glob("data_stocks/*.csv.gz")); ticks = [t for t in ticks if not t.endswith(".L")]; got = 0
for i in range(0, len(ticks), 50):
    ch = ticks[i:i + 50]
    df = yf.download([x.replace(".", "-") for x in ch], start="2005-01-01", auto_adjust=False, actions=True, group_by="ticker", progress=False, threads=True)
    for x in ch:
        try:
            s = df[x.replace(".", "-")][["Close", "Adj Close", "Stock Splits", "Dividends"]].dropna(subset=["Close"])
            if len(s) > 50: s.round(4).to_csv(f"data_fund/px/{x}.csv.gz"); got += 1
        except Exception as e: print("px fail", x, e)
    print(i, got, flush=True)
print("prices ok", got)
