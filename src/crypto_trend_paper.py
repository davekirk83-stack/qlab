"""Paper ledger (no orders; Binance public daily bars): Donchian trend on ten coins, long only. Doc 566b, register 026.
Buy a close above the highest high of the prior 55 days while above the 200-day average; sell a close below the lowest low of the prior 20 days. 20bp round trip.
Re-audit 2 Jan 2027 (2020-26, ten coins): 123 trades, mean +41% a trade, median -4%, 41% won; 2020-21 and 2023-24 made it, 2022, 2025 and 2026 lost
(-3 to -20% a trade). A few big winners carry it. Marked FAIL in November (t 1.98). Forward from 2 Jan 2027; judged over a full year."""
import os, sys, json, time, urllib.request, pandas as pd
OUT = "runs/crypto_trend_paper"; os.makedirs(OUT, exist_ok=True); rows = []
for coin in ("BTC", "ETH", "SOL", "XRP", "DOGE", "AVAX", "LINK", "ADA", "LTC", "BNB"):
    r = None
    for a in range(4):
        try: r = json.load(urllib.request.urlopen(f"https://data-api.binance.vision/api/v3/klines?symbol={coin}USDT&interval=1d&limit=700", timeout=30)); break
        except Exception: time.sleep(2 + a)
    if not r: print("skipped", coin); continue
    d = pd.DataFrame(r).iloc[:-1, :5]; d.columns = ["t", "o", "h", "l", "c"]; d.index = pd.to_datetime(d.t, unit="ms", utc=True); d = d[["o", "h", "l", "c"]].astype(float)
    hh = d.h.rolling(55).max().shift(1); ll = d.l.rolling(20).min().shift(1); ma = d.c.rolling(200).mean(); pos = False; e = t0 = None
    for t, c, h_, l_, m_ in zip(d.index, d.c, hh, ll, ma):
        if not pos and h_ == h_ and m_ == m_ and c > h_ and c > m_ and t >= pd.Timestamp("2027-01-02", tz="UTC"): pos, e, t0 = True, c, t
        elif pos and l_ == l_ and c < l_: rows.append(dict(coin=coin, entry_day=str(t0.date()), entry=e, exit_day=str(t.date()), exit=c, net_pct=round((c / e - 1) * 100 - 0.2, 2), status="closed")); pos = False
    if pos: rows.append(dict(coin=coin, entry_day=str(t0.date()), entry=e, exit_day="", exit="", net_pct=round((float(d.c.iloc[-1]) / e - 1) * 100 - 0.2, 2), status="open"))
L = pd.DataFrame(rows, columns=["coin", "entry_day", "entry", "exit_day", "exit", "net_pct", "status"]); L.to_csv(f"{OUT}/ledger.csv", index=False); print(L.to_string(index=False) if len(L) else "no trades yet")
