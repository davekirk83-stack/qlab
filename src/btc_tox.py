"""Toxic-selling state for the BTC liquidation books (doc 224 addendum 1; doc 490). Binance BTCUSDT 15-min bars with taker-buy volume (public data API).
TOX = |sum delta| / sum volume over the last 12 bars; SIGN = sum delta / sum volume; RANK = percentile of TOX within the previous 2880 bars; COOL = TOX lower
than 3 bars earlier. toxacc(bar) = True when RANK >= 0.8, SIGN < 0 and not COOL: one-sided selling still accelerating. The books do not take a tap of a
cluster when the bar BEFORE the tap is in that state."""
import json, urllib.request, time
import numpy as np, pandas as pd
def toxacc(bars=4000):
    rows = []; end = None
    while len(rows) < bars:
        u = "https://data-api.binance.vision/api/v3/klines?symbol=BTCUSDT&interval=15m&limit=1000" + (f"&endTime={end}" if end else "")
        for a in range(3):
            try: r = json.load(urllib.request.urlopen(u, timeout=30)); break
            except Exception: r = None; time.sleep(2)
        if not r: break
        rows = r + rows; end = r[0][0] - 1
    d = pd.DataFrame(rows).iloc[:, [0, 5, 9]].astype(float); d.columns = ["t", "vol", "tb"]; d.index = pd.to_datetime(d.t, unit="ms", utc=True); d = d[~d.index.duplicated()].sort_index()
    delta = 2 * d.tb - d.vol; sd, sv = delta.rolling(12).sum(), d.vol.rolling(12).sum(); tox = sd.abs() / sv; sign = sd / sv
    rank = tox.rolling(2880, min_periods=500).rank(pct=True); cool = tox < tox.shift(3)
    return ((rank >= 0.8) & (sign < 0) & ~cool).fillna(False)
if __name__ == "__main__":
    s = toxacc(); print(len(s), s.index[0], s.index[-1], "share toxic-accelerating:", round(float(s.mean()), 3), "| last 8 bars:", s.iloc[-8:].astype(int).tolist())
