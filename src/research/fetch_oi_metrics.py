"""Fetch Binance USDT-M futures 'metrics' daily archive (data.binance.vision) and keep one row per day: the 00:00 UTC row
(open interest in coins and USD at the day's start) and the last row (23:55). Free, public. Doc 489 data."""
import sys, io, zipfile, datetime as dt, concurrent.futures as cf, urllib.request, csv, os
os.chdir(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
def get(sym, d):
    u = f"https://data.binance.vision/data/futures/um/daily/metrics/{sym}/{sym}-metrics-{d}.zip"
    for k in range(3):
        try:
            b = urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "qlab"}), timeout=30).read()
            z = zipfile.ZipFile(io.BytesIO(b)); r = list(csv.reader(io.TextIOWrapper(z.open(z.namelist()[0]))))
            h, rows = r[0], r[1:]
            return d, h, rows[0], rows[-1], len(rows)
        except Exception as e:
            if "404" in str(e): return d, None, None, None, 0
    return d, None, None, None, -1
def run(sym, start, end):
    days = []; d = start
    while d <= end: days.append(d.isoformat()); d += dt.timedelta(1)
    out = []
    with cf.ThreadPoolExecutor(12) as ex:
        for r in ex.map(lambda x: get(sym, x), days): out.append(r)
    hdr = next(r[1] for r in out if r[1])
    with open(f"data_long/metrics/{sym}_daily_oi.csv", "w", newline="") as f:
        w = csv.writer(f); w.writerow(["date", "n"] + ["first_" + c for c in hdr] + ["last_" + c for c in hdr])
        for d, h, a, b, n in out:
            if a: w.writerow([d, n] + a + b)
    print(sym, sum(1 for r in out if r[2]), "days ok;", sum(1 for r in out if r[4] == -1), "failed;", sum(1 for r in out if r[4] == 0), "404")
if __name__ == "__main__":
    run(sys.argv[1], dt.date.fromisoformat(sys.argv[2]), dt.date.fromisoformat(sys.argv[3]))
