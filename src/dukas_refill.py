"""Doc 287 data gate: refetch the calendar days that have NO bars in data_dukas/{INSTR} files (missing, not thin), slowly
(4 threads, more retries), into data_dukas/{INSTR}_fill_1m.csv.gz. Usage: python dukas_refill.py INSTR CAL"""
import sys, os, glob, time, pandas as pd
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "engine")); import data_gate as G
INSTR, CAL = sys.argv[1], sys.argv[2]
fs = sorted(glob.glob(f"data_dukas/{INSTR}_1m.csv.gz") + glob.glob(f"data_dukas/{INSTR}_20[0-9][0-9]_1m.csv.gz"))
x = pd.concat([pd.read_csv(f, index_col=0, parse_dates=True) for f in fs]); x.index = pd.to_datetime(x.index, utc=True)
a = G.audit(x, CAL, 1, "2020-01-02", "2026-11-26"); days = sorted(set(a["missing_days"]))
# for exchange calendars the UTC calendar day of the session is what the per-day file uses; for Asia sessions the UTC day can be the day before
need = set()
for d in days:
    need.add(pd.Timestamp(d).date())
    if CAL in ("XTKS", "XASX", "XHKG"): need.add((pd.Timestamp(d) - pd.Timedelta(days=1)).date())
print(INSTR, "missing sessions", len(days), "days to fetch", len(need), flush=True)
os.environ["DUKAS_INSTR"] = INSTR
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import dukas_candles_lib as L
from concurrent.futures import ThreadPoolExecutor
got = []
with ThreadPoolExecutor(max_workers=4) as ex:
    for d, p in zip(sorted(need), ex.map(L.day, sorted(need))):
        if p is not None and len(p): got.append(p)
print(INSTR, "days returned with data:", len(got), "of", len(need), flush=True)
if got:
    D = pd.concat(got).sort_index(); D.index.name = "ts"; D.to_csv(f"data_dukas/{INSTR}_fill_1m.csv.gz", compression="gzip")
