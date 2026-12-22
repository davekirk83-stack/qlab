"""Wider US share list for the stock analysis system (Programme 2, doc 437): annual-report figures for every NYSE and Nasdaq company in the SEC's list
(data_fund/universe/sec_listed_*.csv, about 6,000 companies), same tags as get_fundamentals.py, annual forms only (10-K, 10-K/A, 10-KT, 20-F, 40-F) to keep
the files small. Output data_fund/wide/<TICKER>.csv.gz. Needs env SEC_UA (a contact, as the SEC asks); it is never written to the repo. Resumable."""
import os, sys, re, glob, json, gzip, csv, time, urllib.request, pandas as pd
UA = os.environ.get("SEC_UA") or sys.exit("SEC_UA not set"); src = open("src/get_fundamentals.py").read(); TAGS = set(re.search(r'TAGS = """(.*?)"""', src, re.S).group(1).split())
FORMS = {"10-K", "10-K/A", "10-KT", "20-F", "20-F/A", "40-F"}; OUT = "data_fund/wide"; os.makedirs(OUT, exist_ok=True)
U = pd.read_csv(sorted(glob.glob("data_fund/universe/sec_listed_*.csv"))[-1]); n = int(os.environ.get("WIDE_N", "0") or 0); U = U.iloc[:n] if n else U; ok = empty = fail = 0; log = []
for i, r in U.iterrows():
    t = str(r.ticker).replace("/", "-"); f = f"{OUT}/{t}.csv.gz"
    if os.path.exists(f): ok += 1; continue
    b = None
    for k in range(3):
        try:
            rq = urllib.request.Request(f"https://data.sec.gov/api/xbrl/companyfacts/CIK{int(r.cik):010d}.json", headers={"User-Agent": UA, "Accept-Encoding": "gzip"})
            with urllib.request.urlopen(rq, timeout=60) as h: b = h.read(); b = gzip.decompress(b) if h.headers.get("Content-Encoding") == "gzip" else b
            break
        except urllib.error.HTTPError as e:
            if e.code == 404: break
            time.sleep(3 + 5 * k)
        except Exception: time.sleep(3 + 5 * k)
    time.sleep(0.12)
    if not b: fail += 1; log.append((t, r.cik, "no_facts", 0)); continue
    d = json.loads(b); rows = []
    for ns in ("us-gaap", "dei"):
        for tag, body in d.get("facts", {}).get(ns, {}).items():
            if tag not in TAGS: continue
            for unit, vals in body.get("units", {}).items():
                for v in vals:
                    if v.get("form") in FORMS: rows.append((tag, unit, v.get("start", ""), v["end"], v["val"], v.get("fy", ""), v.get("fp", ""), v["form"], v["filed"]))
    if not rows: empty += 1; log.append((t, r.cik, "no_annual_rows", 0)); continue
    with gzip.open(f, "wt", newline="") as fh: w = csv.writer(fh); w.writerow("tag unit start end val fy fp form filed".split()); w.writerows(rows)
    ok += 1; log.append((t, r.cik, "ok", len(rows)))
    if ok % 250 == 0: print(ok, empty, fail, flush=True)
pd.DataFrame(log, columns=["ticker", "cik", "status", "rows"]).to_csv("data_fund/universe/wide_fetch_log.csv", index=False); print("done ok", ok, "no annual rows", empty, "failed", fail)
