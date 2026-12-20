"""Fetch free public Binance USDT-M 5m klines and funding history (data.binance.vision), monthly zips -> data_binance/{SYM}_5m.csv.gz, {SYM}_fund.csv.gz"""
import io, sys, zipfile, requests, pandas as pd
from concurrent.futures import ThreadPoolExecutor
SYMS = ["BTCUSDT","ETHUSDT","SOLUSDT","BNBUSDT","XRPUSDT","DOGEUSDT","ADAUSDT","LTCUSDT","LINKUSDT","AVAXUSDT"]
MONTHS = [f"{y}-{m:02d}" for y in range(2020, 2027) for m in range(1, 13) if (y, m) <= (2026, 11)]
B = "https://data.binance.vision/data/futures/um/monthly"
def get(url):
    for _ in range(3):
        try:
            r = requests.get(url, timeout=60)
            if r.status_code == 200: return zipfile.ZipFile(io.BytesIO(r.content)).open(zipfile.ZipFile(io.BytesIO(r.content)).namelist()[0]).read()
            if r.status_code == 404: return None
        except Exception: pass
    return None
def one(a):
    s, m, kind = a
    u = f"{B}/klines/{s}/5m/{s}-5m-{m}.zip" if kind == "k" else f"{B}/fundingRate/{s}/{s}-fundingRate-{m}.zip"
    b = get(u)
    if b is None: return None
    df = pd.read_csv(io.BytesIO(b), header=None)
    if kind == "k": df = df[pd.to_numeric(df.iloc[:, 0], errors="coerce").notna()].iloc[:, :6].astype(float); df.columns = ["t","o","h","l","c","v"]
    else: df = df[pd.to_numeric(df.iloc[:, 0], errors="coerce").notna()].iloc[:, [0, 2]].astype(float); df.columns = ["t","f"]
    return df
for s in SYMS:
    for kind, nm in (("k", "5m"), ("f", "fund")):
        with ThreadPoolExecutor(8) as ex: parts = [p for p in ex.map(one, [(s, m, kind) for m in MONTHS]) if p is not None]
        if parts:
            x = pd.concat(parts).drop_duplicates("t").sort_values("t"); x.to_csv(f"data_binance/{s}_{nm}.csv.gz", index=False); print(s, nm, len(x), pd.to_datetime(x.t.iloc[0], unit="ms"), pd.to_datetime(x.t.iloc[-1], unit="ms"), flush=True)
