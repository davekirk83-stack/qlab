"""Hourly Binance spot bars with taker-buy volume and trade count (public data API, no key). Writes data_binance/<SYM>_1h_taker.csv.gz."""
import sys, time, json, urllib.request, pandas as pd
for s in sys.argv[1:]:
    out = []; st = int(pd.Timestamp("2019-09-01", tz="UTC").timestamp() * 1000)
    while True:
        for a in range(5):
            try: r = json.load(urllib.request.urlopen(f"https://data-api.binance.vision/api/v3/klines?symbol={s}&interval=1h&startTime={st}&limit=1000", timeout=30)); break
            except Exception as e: time.sleep(2 + a); r = None
        if not r: break
        out += [(x[0], float(x[5]), float(x[9]), int(x[8])) for x in r]; st = r[-1][0] + 3600000
        if len(r) < 1000: break
    pd.DataFrame(out, columns=["t", "v", "tb", "n"]).to_csv(f"data_binance/{s}_1h_taker.csv.gz", index=False); print(s, len(out), flush=True)
