"""Paper ledger (no orders): bear-rally fade short (doc 221 G1; register 034; checker 569). Forward from 1 Jan 2027, five indices.
Rule: at a daily close, US 500 below its 200-day AND the market below its own 200-day AND RSI(4) > 75 -> short at the next open; out at the open after RSI(4) < 45
or on the 10th day; stop 3 x 20-day ATR above the entry. 2bp a side. Checker 569's own backtest on these five indices: 259 trades 2000-26, +0.122 ATR a trade,
but 2000-12 +0.272 and 2013-26 -0.186 (85 trades): it has lost money since 2013. Kept on paper, not on demo, for that reason. Judged at 20 trades."""
import os, sys, numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
START = pd.Timestamp(os.environ.get("BRF_START", "2027-01-01")); OUT = "runs/brf_paper"; os.makedirs(OUT, exist_ok=True)
def load(n):
    d = pd.read_csv(f"data_daily/{n}.csv", index_col=0); d.index = pd.to_datetime(d.index, utc=True).tz_localize(None).normalize(); return d[~d.index.duplicated(keep="last")][["open", "high", "low", "close"]].astype(float).dropna()
def rsi(c, n):
    x = c.diff(); u = x.clip(lower=0).ewm(alpha=1 / n, adjust=False).mean(); dn = (-x.clip(upper=0)).ewm(alpha=1 / n, adjust=False).mean(); return 100 - 100 / (1 + u / dn)
sp = load("SPX"); bear = (sp.close < sp.close.rolling(200).mean()); rows = []
for n in ("SPX", "NDX", "DJI", "DAX", "FTSE"):
    d = load(n); O, H, L, C = d.open.values, d.high.values, d.low.values, d.close.values; r4 = rsi(d.close, 4).values; ma = d.close.rolling(200).mean().values
    tr = np.maximum(H - L, np.maximum(abs(H - np.roll(C, 1)), abs(L - np.roll(C, 1)))); atr = pd.Series(tr).rolling(20).mean().values; b = bear.reindex(d.index).ffill().fillna(False).values; i = 200
    while i < len(C) - 1:
        if not (b[i] and C[i] < ma[i] and r4[i] > 75): i += 1; continue
        j0 = i + 1; e = O[j0]; st = e + 3 * atr[i]; x = None; j = j0
        while j < len(C):
            if H[j] >= st: x = max(st, O[j]) if j > j0 else st; break
            if j + 1 < len(C) and (r4[j] < 45 or j - j0 + 1 >= 10): j += 1; x = O[j]; break
            j += 1
        if d.index[j0] >= START: rows.append(dict(market=n, entry_day=str(d.index[j0].date()), entry=round(e, 1), exit_day=str(d.index[min(j, len(C) - 1)].date()) if x is not None else "", exit=round(x, 1) if x is not None else "", net_pct=round(((e - (x if x is not None else C[-1])) / e - 0.0004) * 100, 2), atr_multiple=round((e - (x if x is not None else C[-1])) / atr[i], 2), status="closed" if x is not None else "open"))
        i = (j if x is not None else len(C))
L = pd.DataFrame(rows, columns=["market", "entry_day", "entry", "exit_day", "exit", "net_pct", "atr_multiple", "status"]); L.to_csv(f"{OUT}/ledger.csv", index=False); print(len(L), "rows"); print(L.tail(6).to_string(index=False) if len(L) else "")
