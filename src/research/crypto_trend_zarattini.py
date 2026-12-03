"""Doc 306: copy of the published crypto trend method (Zarattini, Pagani & Barbon 2025, 'Catching Crypto Trends'), BTC and ETH, daily.
Ensemble of Donchian channels (9 lookbacks). Per lookback: go long when the close makes an n-day high; exit when the close falls below a
trailing stop that starts at the channel midpoint and only ratchets up. Signal = share of the 9 that are long. Size = signal x min(1, 25% /
realised 90-day vol) - spot, no leverage (Revolut X). Cost 0.15% per unit traded (Revolut X taker + slippage). Decided at the close, traded
at the next day's close (one-day lag, no look-ahead)."""
import numpy as np, pandas as pd
LB = [5, 10, 20, 30, 60, 90, 150, 250, 360]; TV = 0.25; COST = 0.0015
def run(sym):
    d = pd.read_csv(f"data_daily/{sym}.csv", index_col=0); d.index = pd.to_datetime(d.index, utc=True); d = d.astype(float)
    c, h, l = d.close, d.high, d.low; sig = pd.DataFrame(index=d.index)
    for n in LB:
        up = h.rolling(n).max().shift(1); dn = l.rolling(n).min().shift(1); mid = (up + dn) / 2
        pos = np.zeros(len(d)); stop = np.nan; on = False
        for i in range(len(d)):
            if np.isnan(up.iloc[i]): continue
            if not on and c.iloc[i] >= up.iloc[i]: on = True; stop = mid.iloc[i]
            elif on:
                stop = max(stop, mid.iloc[i])
                if c.iloc[i] < stop: on = False
            pos[i] = on
        sig[n] = pos
    s = sig.mean(axis=1)
    vol = c.pct_change().rolling(90).std() * np.sqrt(365)
    w = (s * np.minimum(1, TV / vol)).fillna(0)
    r = c.pct_change().fillna(0)
    w_held = w.shift(1).fillna(0)          # decided at today's close, held from tomorrow
    net = w_held * r - (w_held.diff().abs().fillna(0)) * COST
    return net, r, w_held
out = {}
for sym in ("BTC", "ETH"):
    net, bh, w = run(sym); out[sym] = net
    def stats(x):
        yrs = len(x) / 365; cagr = (1 + x).prod() ** (1 / yrs) - 1; sh = x.mean() / x.std() * np.sqrt(365); eq = (1 + x).cumprod(); dd = (eq / eq.cummax() - 1).min()
        return f"CAGR {cagr*100:6.1f}%  Sharpe {sh:4.2f}  maxDD {dd*100:6.1f}%"
    x = net[net.index >= net.index[0] + pd.Timedelta(days=400)]; b = bh.reindex(x.index)
    print(sym, x.index[0].date(), "->", x.index[-1].date(), "| trend:", stats(x), "| buy&hold:", stats(b), f"| avg exposure {w.reindex(x.index).mean():.2f}")
    print("   by year (trend vs hold, %):", " ".join(f"{y}:{v*100:+.0f}/{bb*100:+.0f}" for y, v, bb in zip(x.groupby(x.index.year).apply(lambda z: (1+z).prod()-1).index, x.groupby(x.index.year).apply(lambda z: (1+z).prod()-1), b.groupby(b.index.year).apply(lambda z: (1+z).prod()-1))))
p = pd.concat(out, axis=1).dropna(); p = p[p.index >= p.index[0] + pd.Timedelta(days=400)]; pf = p.mean(axis=1)
yrs = len(pf) / 365; print("BTC+ETH 50/50:", f"CAGR {((1+pf).prod()**(1/yrs)-1)*100:.1f}%", f"Sharpe {pf.mean()/pf.std()*np.sqrt(365):.2f}", f"maxDD {(((1+pf).cumprod()/(1+pf).cumprod().cummax())-1).min()*100:.1f}%")
h = pf[pf.index >= "2022-01-01"]; print("   since 2022 (after the paper's main sample starts to overlap):", f"Sharpe {h.mean()/h.std()*np.sqrt(365):.2f}", f"total {((1+h).prod()-1)*100:.0f}%")
