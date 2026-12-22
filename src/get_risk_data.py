"""Risk and long-history series for the gold/oil work (doc 437). Free sources, no keys. Run from GitHub Actions (the research container cannot reach them).
 - Geopolitical Risk index, daily from 1985 and monthly from 1900 (Caldara and Iacoviello, matteoiacoviello.com/gpr.htm)
 - FRED: monthly West Texas crude from 1946 (WTISPLC), Fed funds (FEDFUNDS), consumer prices (CPIAUCSL), 10-year yield monthly (GS10), broad dollar (DTWEXBGS),
   daily Brent and WTI spot (DCOILBRENTEU, DCOILWTICO)."""
import os, io, sys, time, requests, pandas as pd
os.makedirs("data_risk", exist_ok=True); H = {"User-Agent": "Mozilla/5.0 (research; qlab)"}; ok = 0
def get(url, tries=2):
    for i in range(tries):
        try:
            r = requests.get(url, headers=H, timeout=25)
            if r.status_code == 200 and len(r.content) > 500: return r.content
            print(url, r.status_code)
        except Exception as e: print(url, e)
        time.sleep(5)
for nm, url in (("gpr_daily", "https://www.matteoiacoviello.com/gpr_files/data_gpr_daily_recent.xls"), ("gpr_monthly", "https://www.matteoiacoviello.com/gpr_files/data_gpr_export.xls")):
    b = get(url)
    if b is None: continue
    try: d = pd.read_excel(io.BytesIO(b)); d.to_csv(f"data_risk/{nm}.csv", index=False); print(nm, d.shape, list(d.columns)[:8]); ok += 1
    except Exception as e: print(nm, "parse failed", e); open(f"data_risk/{nm}.xls", "wb").write(b)
for s in ("WTISPLC", "FEDFUNDS", "CPIAUCSL", "GS10", "DTWEXBGS", "DCOILBRENTEU", "DCOILWTICO"):
    b = get(f"https://fred.stlouisfed.org/graph/fredgraph.csv?id={s}")
    if b: open(f"data_risk/{s}.csv", "wb").write(b); print(s, len(b)); ok += 1
sys.exit(0 if ok >= 2 else 1)   # FRED times out from GitHub's runners; the risk index alone is enough to commit
