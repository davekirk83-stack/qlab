"""Doc 429 - which trades in the other dip books are dead money? Rules fixed before the run (same cut as docs 427/428, no new thresholds).
CUT at the entry day:  FLAG = the last completed Mon-Fri week closed down more than 2%;  HARD = the entry day itself fell more than 1%.
 KEEP = flag or hard.  DEAD = neither.
BOOKS (livermore_market_rule.books; 3bp + 7%/yr; close fills): RSI4 (live), IBS (live), CON (Connors stack, live), plus RSI4D (demo; below the 200-day).
SAMPLES  out of sample: S&P 500 1963-1999 (data_hist/SPX_yahoo.csv; daily highs and lows are real from 1962).  In sample: S&P+Nasdaq 2000-26, all 16.
DEAD-MONEY FINDING for a book = out of sample DEAD averages below +5bp AND KEEP beats DEAD by t above 2 across years; reported with 2000-26 beside it.
A finding goes to the checker. Nothing live changes without DK."""
import sys, numpy as np, pandas as pd
sys.path.insert(0, "src/research"); import livermore_market_rule as L
f = lambda s: s.fillna(False).values
def run(d, m):
    c = d.close; ma = c.rolling(200).mean(); r4 = L.rsi(c, 4); P, up = L.books(d); r = c.pct_change()
    wk = c.resample("W-FRI").last().dropna(); flag = (wk.pct_change() < -0.02).shift(1).reindex(c.index, method="bfill").fillna(False).astype(bool)
    sh = lambda a: np.r_[np.asarray(a)[1:], False]   # trades() reads states at i-1; shift so they are read on the entry day
    B = {"RSI4": P["RSI4"], "IBS": P["IBS"], "CON": P["CON"], "RSI4D": L.hold(f(ma.notna() & (c < ma) & (r4 < 25)), f(r4 > 55), 10)}; out = []
    for b, p in B.items():
        for t in L.trades(d, p, [sh(flag.values), sh((r < -0.01).values)]): out.append(dict(book=b, mkt=m, t=t[0], r=t[1], flag=bool(t[3]), hard=bool(t[4])))
    return out
h = pd.read_csv("data_hist/SPX_yahoo.csv", index_col=0, parse_dates=True).rename(columns=str.lower)[["open", "high", "low", "close"]].dropna(); h = h[(h.index >= "1962-01-01") & (h.index < "2000-01-01")]
h["atr"] = (h.high - h.low).rolling(14).mean()
O = pd.DataFrame(run(h, "SPX_old")); O = O[O.t >= "1963-01-01"]; I = pd.DataFrame(sum((run(L.load(m), m) for m in L.IDX), []))
def s(x): return f"n {len(x):5d} {1e4*x.r.mean():+6.1f}bp win {100*(x.r>0).mean():3.0f}%" if len(x) else "n     0"
def block(T, lab):
    T = T.copy(); T["yr"] = T.t.dt.year; T["keep"] = T.flag | T.hard; print("==", lab)
    for b in ("RSI4", "IBS", "CON", "RSI4D"):
        x = T[T.book == b]
        if len(x) < 20: print(f"  {b:6s} n {len(x)}"); continue
        dl = (x[x.keep].groupby("yr").r.mean() - x[~x.keep].groupby("yr").r.mean()).dropna(); t = dl.mean() / (dl.std() / len(dl) ** .5) if len(dl) > 2 else np.nan
        print(f"  {b:6s} KEEP {s(x[x.keep])} | DEAD {s(x[~x.keep])} | diff by year {1e4*dl.mean():+.1f}bp t {t:+.2f} yrs+ {(dl>0).sum()}/{len(dl)} | cells: flag&hard {s(x[x.flag&x.hard])}; flag only {s(x[x.flag&~x.hard])}; hard only {s(x[~x.flag&x.hard])}")
block(O, "S&P 500 1963-1999 (out of sample)"); block(I[I.mkt.isin(["SPX", "NDX"])], "S&P+Nasdaq 2000-26"); block(I, "all 16, 2000-26")
I.to_csv("runs/research/dead_trades_dip_books.csv.gz", index=False)
