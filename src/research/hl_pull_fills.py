"""Doc 321 - Hyperliquid leaderboard study (DK 4 Dec 08:00: study public trading leaderboards for technique and execution). Pulls the last 90 days of fills
(public info API, no key) for the selected leaderboard traders (data_hl/selected.csv) and caches each to data_hl/fills_<addr>.csv.gz. Resumable."""
import json, time, os, sys, urllib.request, pandas as pd
URL = "https://api.hyperliquid.xyz/info"; END = int(time.time() * 1000); START = END - 90 * 86400 * 1000
def post(body):
    for k in range(5):
        try:
            rq = urllib.request.Request(URL, data=json.dumps(body).encode(), headers={"Content-Type": "application/json"})
            return json.load(urllib.request.urlopen(rq, timeout=40))
        except Exception as e: time.sleep(2 + 3 * k); err = e
    print("fail", err, flush=True); return None
sel = pd.read_csv("data_hl/selected.csv")
for a in sel.addr:
    f = f"data_hl/fills_{a}.csv.gz"
    if os.path.exists(f): continue
    out = []; t0 = START
    while len(out) < 40000:
        r = post({"type": "userFillsByTime", "user": a, "startTime": t0, "endTime": END, "aggregateByTime": True})
        if not r: break
        out += r
        if len(r) < 2000: break
        t0 = max(x["time"] for x in r) + 1; time.sleep(0.4)
    d = pd.DataFrame(out)
    if len(d): d = d.drop_duplicates(subset=[c for c in ("tid", "hash", "oid", "time", "coin", "sz", "px") if c in d.columns])
    d.to_csv(f, index=False); print(a, len(d), flush=True); time.sleep(0.4)
