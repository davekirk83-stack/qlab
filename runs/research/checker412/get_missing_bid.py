"""Checker 412: try to fetch BID minute candles for the weekdays missing from data_dukas (data gaps, not holidays). Saved in scratchpad only."""
import lzma, time, urllib.request, datetime as dt, numpy as np, pandas as pd
OUT = "/tmp/claude-0/-home-claude/6103913e-5d93-5930-ba67-b97312457994/scratchpad/duka/missing_bid.pkl"
DAYS = "2020-05-14 2020-06-02 2020-06-23 2020-06-26 2021-07-23 2021-07-27 2021-08-09 2022-04-22 2022-04-26 2022-04-27 2022-05-02 2022-06-01 2023-06-27 2023-06-29 2024-06-04 2024-07-10 2024-07-22 2025-10-03 2025-10-27 2025-10-29 2026-07-16 2026-07-23 2026-11-09".split()
def get(d):
    url = f"https://datafeed.dukascopy.com/datafeed/XAUUSD/{d.year}/{d.month-1:02d}/{d.day:02d}/BID_candles_min_1.bi5"
    for a in range(15):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"}), timeout=40) as r: raw = r.read(); break
        except Exception as e:
            if "404" in str(e): return "404"
            time.sleep(2 + a)
    else: return "fail"
    if not raw: return "empty"
    b = lzma.LZMADecompressor().decompress(raw); n = len(b) // 24
    a = np.frombuffer(b[:n * 24], dtype=np.dtype([("s", ">i4"), ("o", ">i4"), ("c", ">i4"), ("l", ">i4"), ("h", ">i4"), ("v", ">f4")]))
    t = np.datetime64(dt.datetime(d.year, d.month, d.day)) + a["s"].astype("int64").astype("timedelta64[s]")
    x = pd.DataFrame({"open": a["o"] / 1000, "high": a["h"] / 1000, "low": a["l"] / 1000, "close": a["c"] / 1000, "vol": a["v"].astype(float)}, index=t); return x[x.vol > 0]
fr = []
for s in DAYS:
    x = get(pd.Timestamp(s)); print(s, x if isinstance(x, str) else len(x), flush=True)
    if not isinstance(x, str) and len(x): fr.append(x); pd.concat(fr).to_pickle(OUT)
    time.sleep(0.5)
print("done", len(fr))
