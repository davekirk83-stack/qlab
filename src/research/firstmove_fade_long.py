"""Doc 306: DK's NY-open model - fade the first move - on 10 years of QQQ 1-min (2016-Nov 2026).
Rule fixed in doc 244 (Oct 2025-Nov 2026 data): first move = 09:35 -> 10:00 ET; enter against it at the 10:05 open; exit 12:00 ET.
2016-Sep 2025 is data the rule has never seen. Cost 1bp round trip (IG US Tech 100 ~0.45bp spread + slippage)."""
import glob, numpy as np, pandas as pd
COST = 1e-4
fs = sorted(glob.glob("data_alpaca/flow/QQQ_*.csv.gz"))
d = pd.concat([pd.read_csv(f, usecols=["ts", "open", "close"]) for f in fs])
d.index = pd.to_datetime(d.ts, utc=True).dt.tz_convert("America/New_York"); d = d[~d.index.duplicated()]
m = d.index.hour * 60 + d.index.minute; day = d.index.date
def px(mins, col):   # price at a minute (the bar starting then)
    s = d[m == mins][col]; s.index = s.index.date; return s
p935 = px(9 * 60 + 34, "close"); p1000 = px(9 * 60 + 59, "close"); o1005 = px(10 * 60 + 5, "open")
ex = {"11:00": px(10 * 60 + 59, "close"), "12:00": px(11 * 60 + 59, "close"), "13:00": px(12 * 60 + 59, "close"), "15:55": px(15 * 60 + 54, "close")}
D = pd.DataFrame({"fm": p1000 / p935 - 1, "o": o1005}).dropna()
rows = []
for k, e in ex.items():
    r = (-np.sign(D.fm) * (e.reindex(D.index) / D.o - 1) - COST).dropna(); r = r[D.fm.reindex(r.index) != 0]
    yr = r.groupby(pd.to_datetime(r.index).year)
    t = r.mean() / r.std() * np.sqrt(len(r))
    oos = r[pd.to_datetime(r.index) < "2025-10-01"]; ins = r[pd.to_datetime(r.index) >= "2025-10-01"]
    rows.append((k, len(r), round(r.mean() * 1e4, 2), round(t, 2), round((r > 0).mean() * 100, 1), round(oos.mean() * 1e4, 2), round(oos.mean() / oos.std() * np.sqrt(len(oos)), 2),
                 round(ins.mean() * 1e4, 2), round(r.sum() * 100 / ((r.index[-1] - r.index[0]).days / 365.25), 1)))
    if k == "12:00": byyear = (yr.sum() * 100).round(1); big = r[D.fm.reindex(r.index).abs() > D.fm.abs().median()]
print("exit, n, bp/trade, t, win%, unseen-2016-Sep25 bp, unseen t, seen Oct25-Nov26 bp, %/yr (1x notional)")
for x in rows: print(x)
print("\n12:00 exit, % by year:\n", byyear.to_string())
print("\n12:00 exit, first move above median size: n", len(big), "bp", round(big.mean() * 1e4, 2), "t", round(big.mean() / big.std() * np.sqrt(len(big)), 2))
