"""Doc 482 - one-second Bitcoin and Ether prices around every Fed decision and US CPI release, 2020-2026 (Binance public data API; data only).
From 5 minutes before to 30 minutes after each release -> data_binance/events_1s/<SYM>_<kind>_<date>.csv.gz"""
import json, os, sys, time, urllib.request, pandas as pd
sys.path.insert(0, "src"); import fomc as FM
fomc = [d for d in FM.FOMC if pd.Timestamp("2020-01-01") <= d <= pd.Timestamp("2026-11-27") and d != pd.Timestamp("2020-03-15")]
cpi = sorted(d for d in pd.to_datetime(open("data_cpi_dates.txt").read().split()) if pd.Timestamp("2020-01-01") <= d <= pd.Timestamp("2026-11-27"))
n = 0
for kind, dates, hhmm in (("fed", fomc, "14:00"), ("cpi", cpi, "08:30")):
    for d in dates:
        t0 = pd.Timestamp(f"{d.date()} {hhmm}", tz="America/New_York").tz_convert("UTC"); a = int((t0 - pd.Timedelta(minutes=5)).timestamp() * 1000); z = int((t0 + pd.Timedelta(minutes=30)).timestamp() * 1000)
        for sym in ("BTC", "ETH"):
            f = f"data_binance/events_1s/{sym}_{kind}_{d.date()}.csv.gz"
            if os.path.exists(f): continue
            rows = []; s = a
            try:
                while s < z:
                    r = json.load(urllib.request.urlopen(urllib.request.Request(f"https://data-api.binance.vision/api/v3/klines?symbol={sym}USDT&interval=1s&startTime={s}&endTime={z}&limit=1000", headers={"User-Agent": "qlab"}), timeout=30))
                    if not r: break
                    rows += r; s = r[-1][0] + 1000; time.sleep(0.12)
                x = pd.DataFrame(rows).iloc[:, :6]; x.columns = ["t", "open", "high", "low", "close", "volume"]; x.to_csv(f, index=False); n += 1
            except Exception as e: print("failed", f, str(e)[:80], flush=True)
print("files written", n, "| held", len(os.listdir("data_binance/events_1s")))
