"""Doc 477 - daily bars for 30 coins from Binance's public data API, back to each coin's listing (data only). -> data_binance/daily/<SYM>USDT_1d.csv.gz"""
import json, os, time, urllib.request, pandas as pd
COINS = ["BTC", "ETH", "SOL", "XRP", "BNB", "DOGE", "ADA", "LINK", "AVAX", "LTC", "DOT", "TRX", "TON", "SUI", "NEAR", "UNI", "AAVE", "HBAR", "XLM", "ICP", "FIL", "INJ", "ARB", "OP", "APT", "ATOM", "FET", "ONDO", "BCH", "ETC"]
os.makedirs("data_binance/daily", exist_ok=True)
for c in COINS:
    rows = []; start = 0
    try:
        while True:
            r = json.load(urllib.request.urlopen(urllib.request.Request(f"https://data-api.binance.vision/api/v3/klines?symbol={c}USDT&interval=1d&limit=1000&startTime={start}", headers={"User-Agent": "qlab"}), timeout=30))
            if not r: break
            rows += r; start = r[-1][0] + 1
            if len(r) < 1000: break
            time.sleep(0.25)
        x = pd.DataFrame(rows).iloc[:, :6]; x.columns = ["t", "open", "high", "low", "close", "volume"]; x.index = pd.to_datetime(x.t, unit="ms"); x = x.drop(columns="t").astype(float).iloc[:-1]
        x.to_csv(f"data_binance/daily/{c}USDT_1d.csv.gz"); print(c, len(x), x.index[0].date(), x.index[-1].date(), flush=True)
    except Exception as e: print(c, "failed", str(e)[:80], flush=True)
