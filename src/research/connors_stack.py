"""Doc 313 - NEW BOOK: 'Connors stack' = five published US-index daily strategies (Double 7s, Cumulative RSI2, 3-Day High/Low, R3, Turnaround Tuesday)
traded together on US Tech 100 (NDX) and US500 (SPX): 10 sleeves, each position 0.25x notional, daily mark-to-market, signals at the close, filled at that close.
Rules copied from src/research/published_daily_index.py unchanged (no tuning). Costs: spread 1bp round trip x 0.25 sized, funding 1.9bp/night held.
PASS (fixed before the run, DK 3 Dec 17:17): HOLD-OUT 2016-Nov 2026 book Sharpe >= 0.9 AND positive in >= 8 of 11 calendar years AND max drawdown >= -25%
AND the same at DOUBLE spread Sharpe >= 0.7 AND correlation of daily returns with the IBS sleeve (NDX) < 0.5. Anything less is a fail."""
import sys, numpy as np, pandas as pd
sys.argv = ["x"]; src = open("src/research/published_daily_index.py").read(); exec(src[:src.index("mk = {")])
SZ = 0.25
def sleeve_daily(d, e, x, spread_mult=1.0):
    c = d.close; r = c.pct_change().fillna(0.0); out = pd.Series(0.0, index=d.index); t = trades(c, e.fillna(False), x)
    for _, row in t.iterrows():
        i = c.index.get_loc(row.t0); j = c.index.get_loc(row.t1)
        out.iloc[i + 1:j + 1] += SZ * r.iloc[i + 1:j + 1].values - SZ * FUND * 1.0
        out.iloc[j] -= SZ * SPREAD * spread_mult
    return out, t
def load(f):
    d = pd.read_csv(f"data_daily/{f}.csv", index_col=0); d.index = pd.to_datetime(d.index, utc=True); d = d.astype(float).dropna(); return d[d.high > d.low]
def stats(s):
    s = s[s.index >= "2016-01-01"]; sh = s.mean() / s.std() * np.sqrt(252); eq = (1 + s).cumprod(); dd = (eq / eq.cummax() - 1).min()
    y = s.groupby(s.index.year).apply(lambda x: (1 + x).prod() - 1); return sh, dd, (y > 0).sum(), len(y), (1 + s).prod() ** (252 / len(s)) - 1, y
res = {}
for mult in (1.0, 2.0):
    cols = {}
    for nm, f in (("NDX", "NDX"), ("SPX", "SPX")):
        d = load(f)
        for s, (e, x) in strategies(d).items():
            if s.startswith("IBS"): continue
            cols[f"{s}|{nm}"], _ = sleeve_daily(d, e, x, mult)
    P = pd.DataFrame(cols).fillna(0.0); res[mult] = P
P = res[1.0]; book = P.sum(axis=1); book2 = res[2.0].sum(axis=1)
d = load("NDX"); e, x = strategies(d)["IBS < 0.2"]; ibs, _ = sleeve_daily(d, e, x); ibs = ibs.reindex(book.index).fillna(0)
sh, dd, yp, yn, cagr, y = stats(book); sh2, dd2, *_ = stats(book2)
corr = book[book.index >= "2016-01-01"].corr(ibs[ibs.index >= "2016-01-01"])
print("sleeves hold-out Sharpe:"); print(P[P.index >= "2016-01-01"].apply(lambda s: s.mean() / s.std() * np.sqrt(252)).round(2).to_string())
print(f"\nBOOK hold-out 2016-26: Sharpe {sh:.2f}  CAGR {cagr*100:.1f}%  maxDD {dd*100:.1f}%  years+ {yp}/{yn}  | double spread Sharpe {sh2:.2f} DD {dd2*100:.1f}% | corr w/ IBS {corr:.2f}")
print("by year %:", (y * 100).round(1).to_dict())
tr = book[book.index < "2016-01-01"]; print(f"train 2000-15 Sharpe {tr.mean()/tr.std()*np.sqrt(252):.2f}")
exp = (P != 0).sum(axis=1)
print("peak concurrent sleeves", int(exp.max()), "=> peak exposure", exp.max() * SZ, "x")
ok = sh >= 0.9 and yp >= 8 and dd >= -0.25 and sh2 >= 0.7 and corr < 0.5
print("\nPRE-REGISTERED VERDICT:", "PASS" if ok else "FAIL")
book.to_csv("runs/research/connors_stack_daily.csv")
