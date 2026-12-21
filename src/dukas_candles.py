"""Doc 286: Dukascopy MINUTE candles (BID) for any instrument -> 1-minute OHLC CSV (one request per day, fast; no ticks).
URL: datafeed/{INSTR}/{yyyy}/{mm-1:02d}/{dd:02d}/BID_candles_min_1.bi5 ; record = >i4 seconds, >i4 open, >i4 close, >i4 low, >i4 high, >f4 volume.
Prices are kept in raw integer units / 1000 (the scale does not matter for returns; checked against the NQ tick build for USATECHIDXUSD).
Usage: python dukas_candles.py INSTR 2020-01-01 2026-11-27 -> data_dukas/{INSTR}_1m.csv.gz"""
import sys, os, lzma, time, urllib.request, datetime as dt, numpy as np, pandas as pd
from concurrent.futures import ThreadPoolExecutor
INSTR, START, END = sys.argv[1], sys.argv[2], sys.argv[3]
TAG = sys.argv[4] if len(sys.argv) > 4 else ""          # e.g. "_2021" -> data_dukas/{INSTR}_2021_1m.csv.gz (per-year chunks so a slow job loses one year, not all)
THREADS = int(os.environ.get("DUKAS_THREADS", "8"))
SIDE = os.environ.get("DUKAS_SIDE", "BID").upper()     # doc 393: "ASK" fetches the buy-side candles -> data_dukas_ask/ (real spreads, honest fills out of hours)
assert SIDE in ("BID", "ASK"); OUTDIR = "data_dukas" if SIDE == "BID" else "data_dukas_ask"
BASE = "https://datafeed.dukascopy.com/datafeed"
def day(d):
    url = f"{BASE}/{INSTR}/{d.year}/{d.month-1:02d}/{d.day:02d}/{SIDE}_candles_min_1.bi5"
    for a in range(6):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"}), timeout=60) as r: raw = r.read(); break
        except Exception as e:
            if "404" in str(e): return None
            time.sleep(1 + 2 * a)
    else:
        print("FAILED", d, flush=True); return None
    # 21 Dec (checker 394c): an empty or broken body on a weekday was silently dropped, leaving ~19% of weekdays missing when many jobs ran at once -> retry those
    b = b""
    for a2 in range(4 if d.weekday() < 5 else 1):
        try: b = lzma.LZMADecompressor().decompress(raw) if raw else b""
        except Exception: b = b""
        if len(b) >= 24: break
        if a2 < (3 if d.weekday() < 5 else 0):
            time.sleep(3 + 4 * a2)
            try:
                with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"}), timeout=60) as r: raw = r.read()
            except Exception: raw = b""
    n = len(b) // 24
    if not n:
        if d.weekday() < 5: print("EMPTY weekday", d, flush=True)
        return None
    a = np.frombuffer(b[:n * 24], dtype=np.dtype([("s", ">i4"), ("o", ">i4"), ("c", ">i4"), ("l", ">i4"), ("h", ">i4"), ("v", ">f4")]))
    t = np.datetime64(dt.datetime(d.year, d.month, d.day)) + a["s"].astype("int64").astype("timedelta64[s]")
    x = pd.DataFrame({"open": a["o"].astype("int64") / 1000, "high": a["h"].astype("int64") / 1000, "low": a["l"].astype("int64") / 1000, "close": a["c"].astype("int64") / 1000, "vol": a["v"].astype("float64")}, index=t)
    return x[x.vol > 0]
days = [x.date() for x in pd.date_range(START, END)]
parts = []
FILL = os.environ.get("DUKAS_FILL", "") == "1"; OUTF = f"{OUTDIR}/{INSTR}{TAG}_1m.csv.gz"
if FILL and os.path.exists(OUTF):     # fill mode: keep what is held, fetch only the weekdays that are missing, merge
    old = pd.read_csv(OUTF, index_col=0, parse_dates=True); have = set(old.index.date); parts.append(old)
    days = [d for d in days if d.weekday() < 5 and d not in have]; print("fill mode: missing weekdays", len(days), flush=True)
with ThreadPoolExecutor(max_workers=THREADS) as ex:
    for i, p in enumerate(ex.map(day, days)):
        if p is not None and len(p): parts.append(p)
        if i % 30 == 0: print("progress", i, "of", len(days), time.strftime("%H:%M:%S"), flush=True)
D = pd.concat(parts).sort_index(); D = D[~D.index.duplicated()]; D.index.name = "ts"; os.makedirs(OUTDIR, exist_ok=True)
D.to_csv(f"{OUTDIR}/{INSTR}{TAG}_1m.csv.gz", compression="gzip"); print(INSTR, len(D), D.index[0], D.index[-1], "days with data", len(set(D.index.date)), "requested", len(days))
