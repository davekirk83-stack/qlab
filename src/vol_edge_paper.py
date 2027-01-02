"""Paper ledger (no orders): The Volatility Edge (Zarattini, Aziz, Mele 2025). Doc 560, register 019.
eRV = 10-day st.dev of SPY daily returns, annualised; eVRP = VIX - eRV; contango = VIX < VIX3M.
eVRP>0 & contango: short vol at VIX/100 of equity; eVRP<=0 & contango: short at half; eVRP<=0 & backwardation: long vol at VIX/100; else cash.
Rebalanced only when more than 2 points from target. Proxy for IG's Volatility Index bet: VIXY daily return. 60bp charged on every change of weight
(IG's spread is wide). Ledger is rebuilt from 1 Jan 2027 each run, so it is a forward record. Judged at 6 months against +7 to +10% a year and a worst fall near -30%."""
import os, sys, numpy as np, pandas as pd, yfinance as yf
OUT = "runs/vol_edge_paper"; os.makedirs(OUT, exist_ok=True)
def g(t):
    d = yf.download(t, period="1y", auto_adjust=True, progress=False)
    if hasattr(d.columns, "levels"): d.columns = d.columns.get_level_values(0)
    return d["Close"].dropna()
D = pd.DataFrame({"vix": g("^VIX"), "v3": g("^VIX3M"), "spy": g("SPY"), "vxy": g("VIXY")}).dropna()
if len(D) < 30: sys.exit("no data")
D["erv"] = D.spy.pct_change().rolling(10).std() * np.sqrt(252) * 100; D["evrp"] = D.vix - D.erv; D["con"] = D.vix < D.v3
sz = D.vix / 100; tg = pd.Series(0.0, index=D.index)
tg[(D.evrp > 0) & D.con] = -sz; tg[(D.evrp <= 0) & D.con] = -0.5 * sz; tg[(D.evrp <= 0) & ~D.con] = sz
tg = tg.shift(1).fillna(0); w = []; cur = 0.0
for x in tg.values:
    if abs(x - cur) > 0.02 or (x == 0 and cur != 0) or np.sign(x) != np.sign(cur): cur = x
    w.append(cur)
D["w"] = w; D["ret"] = D.w * D.vxy.pct_change() - 0.006 * D.w.diff().abs().fillna(0)
L = D.loc["2027-01-01":, ["vix", "v3", "erv", "evrp", "w", "ret"]].round(5)
L["equity"] = (1 + L.ret.fillna(0)).cumprod().round(5); L.to_csv(f"{OUT}/ledger.csv")
nxt = "short" if (D.evrp.iloc[-1] > 0 and D.con.iloc[-1]) else "short half" if D.con.iloc[-1] else "long" if D.evrp.iloc[-1] <= 0 else "cash"
print(L.tail(5).to_string()); print("signal for the next session:", nxt, "size", round(float(D.vix.iloc[-1]) / 100 * (0.5 if nxt == "short half" else 0 if nxt == "cash" else 1), 3))
