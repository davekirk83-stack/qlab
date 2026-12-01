"""Doc 285 fix (left undone until 1 Dec): refill the ~19% of US-cash-hour NQ bars missing from the 2020-25 Dukascopy history.
The original month jobs ran 24 threads x 20 jobs at once and Dukascopy silently dropped hours. This refetches ONLY the hours inside the NYSE
session (plus the hour before the open) that have fewer than 12 five-minute bars, slowly (3 threads, 8 retries, long backoff), rebuilds
those hours' bars exactly as nq_month_5m.py does, and merges them into data_nq_cache/nq_5m_YYYY_MM.csv.gz (existing bars kept).
Usage: python nq_refill_5m.py YYYY MM"""
import sys, os, time, numpy as np, pandas as pd, exchange_calendars as xc
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); os.environ.setdefault("NQ_TICK_OUT", "/tmp/nqt")
import get_nq_ticks as G
Y, M = int(sys.argv[1]), int(sys.argv[2]); f = f"data_nq_cache/nq_5m_{Y}_{M:02d}.csv.gz"
old = pd.read_csv(f, index_col=0); old.index = pd.to_datetime(old.index, utc=True)
sch = xc.get_calendar("XNYS").schedule.loc[f"{Y}-{M:02d}-01":str((pd.Timestamp(f"{Y}-{M:02d}-01") + pd.offsets.MonthEnd(0)).date())]
hours = set()
for o, c in zip(sch.open, sch.close):
    for h in pd.date_range(o.floor("h") - pd.Timedelta("1h"), c, freq="h", inclusive="left"): hours.add(h)
cnt = old.groupby(old.index.floor("h")).size()
need = sorted(h for h in hours if cnt.get(h, 0) < 12)
print(f"{Y}-{M:02d}: {len(need)} of {len(hours)} session hours need refilling", flush=True)
def fetch(h):
    for k in range(8):
        p = G.fetch_hour((h.date(), h.hour))
        if p is not None and len(p): return p
        time.sleep(5 + 10 * k)
    return None
with ThreadPoolExecutor(max_workers=3) as ex: parts = [p for p in ex.map(fetch, need) if p is not None]
if not parts: print("nothing fetched"); sys.exit(0)
new = []
for t in parts:
    t = t.sort_values("ts").copy(); t["ts"] = pd.to_datetime(t.ts, utc=True); t["mid"] = (t.ask + t.bid) / 2
    t["sgn"] = pd.Series(np.sign(t.mid.diff().fillna(0).values)).replace(0, np.nan).ffill().fillna(0).values; t = t.set_index("ts"); r = t.mid.resample("5min")
    new.append(pd.DataFrame({"open": r.first(), "high": r.max(), "low": r.min(), "close": r.last(), "vol": r.count(),
                             "delta": (t.sgn > 0).resample("5min").sum() - (t.sgn < 0).resample("5min").sum(), "spread": (t.ask - t.bid).resample("5min").mean()}).dropna(subset=["close"]))
N = pd.concat(new); b = pd.concat([old, N[~N.index.isin(old.index)]]).sort_index(); b.index.name = "ts"
b.to_csv(f, compression="gzip"); print(f"{Y}-{M:02d}: fetched {len(parts)}/{len(need)} hours, added {len(b) - len(old)} bars ({len(old)} -> {len(b)})", flush=True)
