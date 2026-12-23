"""Pull SEC EDGAR quarterly form index, keep Form 10-12B / 10-12B/A / 10-12G filings (the registration a spin-off files).
Data only. Doc 443. Env SEC_UA (declared contact) is read from the environment and never written to disk."""
import os, sys, re, gzip, csv, time, urllib.request
UA = os.environ.get("SEC_UA", "")
if not UA: sys.exit("SEC_UA not set")
rows = []
for y in range(2008, 2027):
    for q in range(1, 5):
        u = f"https://www.sec.gov/Archives/edgar/full-index/{y}/QTR{q}/form.idx"
        for i in range(4):
            try:
                r = urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": UA, "Accept-Encoding": "gzip"}), timeout=90)
                b = r.read()
                if r.headers.get("Content-Encoding") == "gzip": b = gzip.decompress(b)
                break
            except Exception as e:
                b = None; err = e; time.sleep(3 + 3 * i)
        if b is None: print("FAIL", u, err); continue
        for l in b.decode("latin1").splitlines():
            f = l[:17].strip()
            if f in ("10-12B", "10-12B/A"):
                m = re.search(r"\s(\d+)\s+(\d{4}-\d{2}-\d{2})\s+edgar/", l)
                if not m: continue
                nm = l[len(f):m.start()].strip()
                rows.append((f, nm, m.group(1), m.group(2)))
        time.sleep(0.3)
os.makedirs("data_fund/spinoffs", exist_ok=True)
with open("data_fund/spinoffs/form10_filings.csv", "w", newline="") as fh:
    w = csv.writer(fh); w.writerow(["form", "name", "cik", "filed"]); w.writerows(rows)
print(len(rows), "rows")
