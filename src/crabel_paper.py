"""Paper ledger (no orders): Toby Crabel's opening-range breakout after a narrow-range day (NR4), US Tech 100. Doc 566b, register 027.
Day after the narrowest cash-session range of the last 4: buy at open + stretch or sell at open - stretch (stretch = 10-day average of the smaller of
open-to-high and open-to-low), stop at the other side, out at the cash close. Re-audit 2 Jan 2027 on QQQ 2016-26: +6.7bp a trade after 0.5bp (702 trades, t 2.2;
2016-20 +8.9, 2021-26 +4.9), about 64 trades a year. The November test (daily bars, 16 markets, NR7) was zero after costs. Overlaps noise momentum (same market,
same direction of idea) - that overlap is what the ledger is for. Yahoo NQ=F 5-minute bars, cash hours. Judged at 40 trades."""
import os, sys, numpy as np, pandas as pd, yfinance as yf
OUT = "runs/crabel_paper"; os.makedirs(OUT, exist_ok=True); LED = f"{OUT}/ledger.csv"
d = yf.download("NQ=F", period="60d", interval="5m", auto_adjust=False, progress=False)
if hasattr(d.columns, "levels"): d.columns = d.columns.get_level_values(0)
if len(d) < 500: sys.exit("no data")
d.index = d.index.tz_convert("America/New_York"); m = d.index.hour * 60 + d.index.minute; d = d[(m >= 570) & (m < 960)]; d["d"] = d.index.date
g = d.groupby("d"); D = pd.DataFrame({"o": g.Open.first(), "h": g.High.max(), "l": g.Low.min(), "c": g.Close.last(), "n": g.Close.count()}); D = D[D.n >= 70]
D["rng"] = D.h - D.l; D["nr4"] = (D.rng == D.rng.rolling(4).min()).shift(1); D["st"] = np.minimum(D.o - D.l, D.h - D.o).rolling(10).mean().shift(1); rows = []
for day in D.index[(D.nr4 == True).values]:
    s = D.st[day]
    if not s == s or s <= 0 or str(day) < "2027-01-01": continue
    b = d[d.d == day]; o = D.o[day]; up, dn = o + s, o - s; side = 0; e = None; res = None
    for h, l in zip(b.High.values, b.Low.values):
        if side == 0:
            if h >= up and l <= dn: break
            if h >= up: side, e = 1, up
            elif l <= dn: side, e = -1, dn
        elif side > 0 and l <= dn: res = (dn - e) / e * 1e4; break
        elif side < 0 and h >= up: res = (e - up) / e * 1e4; break
    if side and res is None: res = (float(b.Close.iloc[-1]) - e) * side / e * 1e4
    if res is not None: rows.append(dict(day=str(day), side=side, entry=round(e, 2), stretch=round(s, 2), net_bp=round(res - 0.5, 1)))
L = pd.DataFrame(rows, columns=["day", "side", "entry", "stretch", "net_bp"])
if os.path.exists(LED): O = pd.read_csv(LED, dtype=str); L = pd.concat([O[~O.day.isin(L.day.astype(str))], L.astype(str)]).sort_values("day")
L.to_csv(LED, index=False); print(L.tail(8).to_string(index=False) if len(L) else "no trades yet")
