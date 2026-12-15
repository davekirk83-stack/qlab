"""Fetch FINRA Reg SHO daily short-sale volume (consolidated, CNMS) 2018-08 .. today.
Free public files: https://cdn.finra.org/equity/regsho/daily/CNMSshvolYYYYMMDD.txt
Keeps: every symbol that has a daily file in data_stocks/ (US names) + a list of ETFs;
also writes per-day totals over ALL symbols (market-wide short ratio).
Output: data_finra/shortvol_sel.csv.gz (date,symbol,short,exempt,total), data_finra/shortvol_all_totals.csv
"""
import os, sys, io, gzip, csv, datetime as dt, concurrent.futures as cf, requests
OUT = "data_finra"; os.makedirs(OUT, exist_ok=True)
syms = {f[:-7] for f in os.listdir("data_stocks") if f.endswith(".csv.gz") and ".L" not in f}
syms |= {"SPY","QQQ","IWM","DIA","TLT","IEF","GLD","SLV","USO","UNG","XLK","XLF","XLE","XLV","XLY","XLP","XLI","XLU","XLB","VXX","UVXY","SQQQ","TQQQ","SPXU","UPRO","HYG","LQD","EEM","EFA","BITO","IBIT","SMH","ARKK"}
S = requests.Session()
def get(d):
    u = f"https://cdn.finra.org/equity/regsho/daily/CNMSshvol{d:%Y%m%d}.txt"
    for _ in range(3):
        try:
            r = S.get(u, timeout=30)
            if r.status_code == 200: return d, r.text
            if r.status_code in (403, 404): return d, None
        except Exception: pass
    return d, "ERR"
start = dt.date(2018, 8, 1); end = dt.date.today()
days = [start + dt.timedelta(i) for i in range((end-start).days+1) if (start + dt.timedelta(i)).weekday() < 5]
rows = []; tot = []; err = []
with cf.ThreadPoolExecutor(8) as ex:
    for d, t in ex.map(get, days):
        if t is None: continue
        if t == "ERR": err.append(d); continue
        a_s = a_t = 0.0
        for ln in t.splitlines()[1:]:
            p = ln.split("|")
            if len(p) < 5: continue
            try: sv, ex_, tv = float(p[2]), float(p[3]), float(p[4])
            except ValueError: continue
            a_s += sv; a_t += tv
            if p[1] in syms: rows.append((p[0], p[1], sv, ex_, tv))
        tot.append((d.strftime("%Y%m%d"), a_s, a_t))
with gzip.open(f"{OUT}/shortvol_sel.csv.gz", "wt") as f:
    w = csv.writer(f); w.writerow(["date","symbol","short","exempt","total"]); w.writerows(rows)
with open(f"{OUT}/shortvol_all_totals.csv", "w") as f:
    w = csv.writer(f); w.writerow(["date","short","total"]); w.writerows(tot)
print(len(tot), "days", len(rows), "rows", "errors:", err[:10], len(err))
