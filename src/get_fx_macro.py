"""Doc 398 - currencies on higher time frames: free long history. DK 20 Dec 12:00 / 12:19 (Barbados): "some currency trades should be approached on higher
time frames or based on previous historical patterns based on dollar strength or interest rates" / "Do the study and look online". Data only.
BIS bulk files (central-bank policy rates daily, US-dollar exchange rates daily, effective exchange rates), then FRED series with a short timeout
(first run 20 Dec hung on FRED from the runner), then OECD long yields through DBnomics. Output data_fxmacro/."""
import os, io, time, zipfile, urllib.request, subprocess
OUT = "data_fxmacro"; os.makedirs(OUT, exist_ok=True)
def get(url, t=60):
    try:
        r = subprocess.run(["curl", "-sL", "--max-time", str(t), "-A", "Mozilla/5.0", "-H", "Accept: text/csv,application/zip,*/*", url], capture_output=True)
        return r.stdout if r.returncode == 0 and len(r.stdout) > 200 else None
    except Exception as e: print("err", url, e, flush=True); return None
KEEP = ("US", "GB", "JP", "DE", "XM", "AU", "CA", "CH", "NZ", "NO", "SE", "MX", "ZA", "TR", "BR", "HU", "PL", "CZ", "IN", "KR", "SG", "CN", "IL", "CL", "CO", "ID", "TH")   # doc 504: high-yield and emerging currencies added
import csv, gzip
for ds in ("WS_CBPOL", "WS_XRU", "WS_EER"):
    raw = get(f"https://data.bis.org/static/bulk/{ds}_csv_flat.zip", 300)
    if not raw: print(ds, "BIS failed", flush=True); continue
    try:
        z = zipfile.ZipFile(io.BytesIO(raw)); nm = z.namelist()[0]; rd = csv.reader(io.TextIOWrapper(z.open(nm), encoding="utf-8", errors="replace")); hd = [h.split(":")[0] for h in next(rd)]
        ix = {h: i for i, h in enumerate(hd)}; cols = [c for c in ("FREQ", "EER_TYPE", "EER_BASKET", "REF_AREA", "CURRENCY", "COLLECTION", "TIME_PERIOD", "OBS_VALUE") if c in ix]; n = 0
        with gzip.open(f"{OUT}/BIS_{ds}.csv.gz", "wt") as f:
            w = csv.writer(f); w.writerow(cols)
            for r in rd:
                if len(r) < len(hd): continue
                if r[ix["REF_AREA"]].split(":")[0] not in KEEP or r[ix["FREQ"]].split(":")[0] not in ("D", "M"): continue
                if ds == "WS_EER" and r[ix["FREQ"]].split(":")[0] != "M": continue
                w.writerow([r[ix[c]].split(":")[0] for c in cols]); n += 1
        print(ds, "rows kept", n, cols, os.path.getsize(f"{OUT}/BIS_{ds}.csv.gz"), flush=True)
    except Exception as e: print(ds, "parse failed", e, flush=True)
C = ["US", "GB", "JP", "DE", "EZ", "AU", "CA", "CH", "NZ", "NO", "SE"]
IDS = ["DEXUSEU", "DEXGEUS", "DEXUSUK", "DEXJPUS", "DEXUSAL", "DEXCAUS", "DEXSZUS", "DEXUSNZ", "DEXNOUS", "DEXSDUS", "DTWEXBGS", "DTWEXAFEGS", "DTWEXM", "DGS2", "DGS10", "DFF", "VIXCLS"]
IDS += [f"IR3TIB01{c}M156N" for c in C] + [f"IRLTLT01{c}M156N" for c in C]
bad = 0
for i in IDS:
    raw = get(f"https://fred.stlouisfed.org/graph/fredgraph.csv?id={i}", 25)
    if raw and (raw[:16].lower().startswith(b"observation_date") or raw[:4] == b"DATE"):
        open(f"{OUT}/{i}.csv", "wb").write(raw); ls = raw.decode().strip().split("\n"); print(i, len(ls), ls[1][:10], ls[-1][:22], flush=True)
    else:
        bad += 1; print(i, "FRED failed", flush=True)
        if bad >= 3 and not any(f.startswith("DEX") for f in os.listdir(OUT)): print("FRED unreachable - stopping FRED", flush=True); break
for c in ["USA", "GBR", "JPN", "DEU", "AUS", "CAN", "CHE", "NZL", "NOR", "SWE"]:
    for k in ("IRLT", "IR3TIB"):
        raw = get(f"https://api.db.nomics.world/v22/series/OECD/MEI/{c}.{k}01.ST.M?observations=1&format=json", 40)
        if raw and len(raw) > 2000: open(f"{OUT}/DBN_{k}_{c}.json", "wb").write(raw); print("dbnomics", c, k, len(raw), flush=True)
        else: print("dbnomics", c, k, "failed", flush=True)
