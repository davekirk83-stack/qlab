"""Checker 412: sample of Dukascopy ASK minute candles (Tue/Wed/Thu, ~one day a week) to measure the feed's own spread by time of day.
Saved outside the repo (scratchpad). Slow and polite: one request at a time."""
import lzma, time, urllib.request, datetime as dt, numpy as np, pandas as pd, os, sys
OUT = "/tmp/claude-0/-home-claude/6103913e-5d93-5930-ba67-b97312457994/scratchpad/duka/ask_sample.pkl"
def get(d):
    url = f"https://datafeed.dukascopy.com/datafeed/XAUUSD/{d.year}/{d.month-1:02d}/{d.day:02d}/ASK_candles_min_1.bi5"
    for a in range(12):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"}), timeout=40) as r: raw = r.read(); break
        except Exception as e:
            if "404" in str(e): return None
            time.sleep(2 + a)
    else: return None
    if not raw: return None
    b = lzma.LZMADecompressor().decompress(raw); n = len(b) // 24
    a = np.frombuffer(b[:n * 24], dtype=np.dtype([("s", ">i4"), ("o", ">i4"), ("c", ">i4"), ("l", ">i4"), ("h", ">i4"), ("v", ">f4")]))
    t = np.datetime64(dt.datetime(d.year, d.month, d.day)) + a["s"].astype("int64").astype("timedelta64[s]")
    x = pd.DataFrame({"aopen": a["o"] / 1000, "aclose": a["c"] / 1000, "avol": a["v"].astype(float)}, index=t); return x[x.avol > 0]
days = [d for d in pd.date_range("2020-01-07", "2026-11-26", freq="D") if d.dayofweek in (1, 2, 3)]
days = days[::int(sys.argv[1]) if len(sys.argv) > 1 else 3]
import random; random.Random(412).shuffle(days)   # random order so a partial sample still spans all years
fr = []; fail = 0
for i, d in enumerate(days):
    x = get(d); 
    if x is None: fail += 1
    else: fr.append(x)
    time.sleep(0.6)
    if i % 2 == 0: print(i, len(days), d.date(), "fail", fail, flush=True); pd.concat(fr).to_pickle(OUT) if fr else None
pd.concat(fr).to_pickle(OUT); print("done", len(fr), "days, failed", fail)
