"""Doc 323 - does DK's STAGGERED SELLING improve the dip books we already trade LIVE? (DK 4 Dec 10:00: "consider whether this development improves any books we already trade")
Books, rules as in src/ig_daily_books.py (decided on the final close, traded at the NEXT OPEN): 6 markets = US500, NQ, WALLST, DAX, FTSE, GOLD (data_daily).
  RSI4  : close > 200-day and RSI(4) < 25 -> buy; sell when RSI(4) > 55 or after 10 days; stop 3 ATR(20) under the entry (intraday, gap fills at the open).
  RSI4L : same with RSI(4) < 35.
  TPS   : close > 200-day and RSI(2) < 25 on two closes running -> rung 1 (1/10); rungs 2,3,4 (2/10,3/10,4/10) each on a final close below the previous
          rung's signal close; out when RSI(2) > 70, after 30 days, or a close 15% under the average entry.
  All: no NEW position while the US 500 closed below its 200-day (doc 220). One position/ladder per market per book.
Versions: A = as traded (all out at the book's exit). C = HALF of what is held is sold at the next open after the FIRST UP CLOSE (close > previous close) since entry,
unless the full exit fires on that close; the rest leaves at the book's normal exit; for TPS no further rungs are added after the half-out.
Costs: 0.5bp per unit per fill, funding 1.9bp per night on the held notional. Daily mark-to-market at closes. Portfolio = equal weight of the 6 markets.
Train 2000-2015 shown; VERDICT on hold-out 2016-Nov 2026, per book.
PASS (fixed now), per book: portfolio Sharpe of C >= A + 0.05 AND C's worst drawdown not deeper than A's AND train Sharpe of C >= A AND C's Sharpe higher on >= 4 of 6 markets.
Also shown: C scaled to A's volatility (return and drawdown), so smaller size is not what is being rewarded."""
import numpy as np, pandas as pd
MK = {"US500": "SPX", "NQ": "NDX", "WALLST": "DJI", "DAX": "DAX", "FTSE": "FTSE", "GOLD": "GOLD"}; HALF = 0.5e-4; FUND = 1.9e-4
def rsi(c, n):
    d = c.diff(); up = d.clip(lower=0).ewm(alpha=1 / n, adjust=False).mean(); dn = (-d.clip(upper=0)).ewm(alpha=1 / n, adjust=False).mean(); return 100 - 100 / (1 + up / dn.replace(0, np.nan))
def load(f):
    d = pd.read_csv(f"data_daily/{f}.csv", index_col=0); d.index = pd.to_datetime(d.index, utc=True).normalize(); d = d[["open", "high", "low", "close"]].astype(float).dropna(); d = d[d.high > d.low]
    tr = np.maximum(d.high - d.low, np.maximum((d.high - d.close.shift()).abs(), (d.low - d.close.shift()).abs())); d["atr"] = tr.rolling(20).mean(); d["ma200"] = d.close.rolling(200).mean()
    d["r2"] = rsi(d.close, 2); d["r4"] = rsi(d.close, 4); return d
spx = load("SPX"); SPX_UP = (spx.close > spx.ma200)
def run(d, book, stag):
    o, h, l, c, atr, r2, r4 = (d[k].values for k in ("open", "high", "low", "close", "atr", "r2", "r4")); up = (d.close > d.ma200).values
    reg = SPX_UP.reindex(d.index, method="ffill").fillna(False).values; n = len(d); ret = np.zeros(n)
    lots = []; halved = False; days = 0; stop = None; pend = None; last_sig = None        # lots = [(qty, entry_px)]; pend = action for the next open
    for i in range(200, n):
        q0 = sum(q for q, _ in lots); r = 0.0
        if pend:                                                                           # act at today's open
            if pend[0] == "exit" and q0 > 0: r += q0 * (o[i] / c[i - 1] - 1) - q0 * HALF; lots = []; q0 = 0.0; halved = False
            elif pend[0] == "half" and q0 > 0: r += 0.5 * q0 * (o[i] / c[i - 1] - 1) - 0.5 * q0 * HALF; lots = [(q * 0.5, p) for q, p in lots]; q0 *= 0.5; halved = True
            elif pend[0] == "buy":
                lots.append((pend[1], o[i])); r -= pend[1] * HALF; r += pend[1] * (c[i] / o[i] - 1)
                if len(lots) == 1: days = 0; stop = o[i] - 3 * atr[i - 1] if book != "TPS" else o[i] * 0.80
            pend = None
        if q0 > 0:                                                                          # held from yesterday's close through today (bought-today lots handled above)
            held = sum(q for q, _ in lots[:-1]) if (len(lots) and lots[-1][1] == o[i] and r != 0 and False) else None
        qh = sum(q for q, p in lots if p != o[i]) if lots else 0.0                          # lots held overnight (entered before today)
        if qh > 0:
            if stop is not None and l[i] <= stop:                                           # stop hit intraday: everything out
                fill = min(stop, o[i]); qall = sum(q for q, _ in lots)
                r += qh * (fill / c[i - 1] - 1) - qh * FUND - qall * HALF
                r -= sum(q * (c[i] / o[i] - 1) + 0 for q, p in lots if p == o[i]) * 0     # lots bought at today's open leave at the stop too
                for q, p in lots:
                    if p == o[i]: r += q * (fill / o[i] - 1) - q * (c[i] / o[i] - 1)
                lots = []; halved = False; ret[i] += r; continue
            r += qh * (c[i] / c[i - 1] - 1) - qh * FUND
        ret[i] += r
        if lots:
            days += 1; qall = sum(q for q, _ in lots); avg = sum(q * p for q, p in lots) / qall
            ex = (r4[i] > 55 or days >= 10) if book != "TPS" else (r2[i] > 70 or days >= 30 or c[i] <= avg * 0.85)
            if ex: pend = ("exit",)
            elif stag and not halved and c[i] > c[i - 1]: pend = ("half",)
            elif book == "TPS" and not halved and len(lots) < 4 and c[i] < last_sig: pend = ("buy", (len(lots) + 1) / 10); last_sig = c[i]
        else:
            th = 25 if book in ("RSI4", "TPS") else 35
            sig = up[i] and reg[i] and ((r4[i] < th) if book != "TPS" else (r2[i] < 25 and r2[i - 1] < 25))
            if sig: pend = ("buy", 1.0 if book != "TPS" else 0.1); last_sig = c[i]; halved = False
    return pd.Series(ret, index=d.index)
def st(s):
    eq = (1 + s).cumprod(); return eq.iloc[-1] ** (252 / len(s)) - 1, (eq / eq.cummax() - 1).min(), (s.mean() / s.std() * np.sqrt(252) if s.std() > 0 else 0)
D = {m: load(f) for m, f in MK.items()}
for book in ("RSI4", "RSI4L", "TPS"):
    P = {}; better = 0
    for v, stg in (("A", 0), ("C", 1)):
        P[v] = pd.DataFrame({m: run(D[m], book, stg) for m in MK}).fillna(0.0)
    ho = lambda s: s[s.index >= "2016-01-01"]; trn = lambda s: s[(s.index >= "2001-01-01") & (s.index < "2016-01-01")]
    print(f"\n== {book}")
    for m in MK:
        a, c_ = st(ho(P["A"][m]))[2], st(ho(P["C"][m]))[2]; better += c_ > a; print(f"   {m:7s} hold-out Sharpe A {a:5.2f}  C {c_:5.2f}")
    A, C = P["A"].mean(axis=1), P["C"].mean(axis=1); res = {}
    for lab, f in (("train 2001-15", trn), ("HOLD-OUT 2016-26", ho)):
        for v, s in (("A", A), ("C", C)):
            res[(lab, v)] = st(f(s)); cg, dd, sh = res[(lab, v)]; print(f"{v} {lab:17s} CAGR {cg*100:5.2f}%  maxDD {dd*100:6.2f}%  Sharpe {sh:4.2f}")
    k = ho(A).std() / ho(C).std(); cg, dd, sh = st(ho(C) * k); print(f"C at A's volatility (x{k:.2f}): CAGR {cg*100:.2f}% maxDD {dd*100:.2f}%  | A: {res[('HOLD-OUT 2016-26','A')][0]*100:.2f}% / {res[('HOLD-OUT 2016-26','A')][1]*100:.2f}%")
    a, c_ = res[("HOLD-OUT 2016-26", "A")], res[("HOLD-OUT 2016-26", "C")]
    ok = (c_[2] >= a[2] + 0.05) and (c_[1] >= a[1]) and (res[("train 2001-15", "C")][2] >= res[("train 2001-15", "A")][2]) and better >= 4
    print(f"markets with higher Sharpe under C: {better}/6  ->  PRE-REGISTERED VERDICT {book}:", "PASS" if ok else "FAIL")
