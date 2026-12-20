"""Doc 398 - currencies on higher time frames: free long history from FRED. DK 20 Dec 12:00 / 12:19 (Barbados): "some currency trades should be approached on
higher time frames or based on previous historical patterns based on dollar strength or interest rates" / "Do the study and look online". Data only.
Daily exchange rates from 1971, monthly 3-month interbank and 10-year government yields per country (OECD via FRED), dollar indices. Output data_fxmacro/<id>.csv"""
import os, time, urllib.request
OUT = "data_fxmacro"; os.makedirs(OUT, exist_ok=True)
C = ["US", "GB", "JP", "DE", "EZ", "AU", "CA", "CH", "NZ", "NO", "SE"]
IDS = ["DEXUSEU", "DEXGEUS", "DEXUSUK", "DEXJPUS", "DEXUSAL", "DEXCAUS", "DEXSZUS", "DEXUSNZ", "DEXNOUS", "DEXSDUS", "DTWEXBGS", "DTWEXAFEGS", "DTWEXM", "DTWEXB", "DGS2", "DGS10", "DFF", "VIXCLS"]
IDS += [f"IR3TIB01{c}M156N" for c in C] + [f"IRLTLT01{c}M156N" for c in C] + [f"IRSTCI01{c}M156N" for c in C]
for i in IDS:
    for a in range(4):
        try:
            raw = urllib.request.urlopen(urllib.request.Request(f"https://fred.stlouisfed.org/graph/fredgraph.csv?id={i}", headers={"User-Agent": "Mozilla/5.0"}), timeout=90).read()
            if raw[:16].lower().startswith(b"observation_date") or raw[:4] == b"DATE":
                open(f"{OUT}/{i}.csv", "wb").write(raw); ls = raw.decode().strip().split("\n"); print(i, len(ls), ls[1][:10], ls[-1][:22], flush=True)
            else: print(i, "not a series", raw[:60], flush=True)
            break
        except Exception as e: print(i, "retry", e, flush=True); time.sleep(8 * (a + 1))
    time.sleep(1)
