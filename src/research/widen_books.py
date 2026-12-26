"""Doc 476 - more trades for the daily books: the three clearest live rules on index markets they do not trade yet.  FIXED BEFORE THE RUN.
DK 26 Dec: "I do want regular daily trading profits too" / "Find ways to improve these, and all our books". The live daily books make about 120 trades a year
on six markets. IG quotes many more indices. Same rules, new markets, data already held (data_daily, Yahoo cash indices, 2010-2026).
RULES (as src/ig_daily_books.py, simplified: no half-out, no pot limits; stops applied on daily bars - gap through at the open, else at the stop):
  IBS    close in the bottom 20% of the day's range -> buy the close; sell at the first close above the previous day's high, or after 5 days. Stop 5 ATR(20).
  RSI4L  close above its 200-day and RSI(4) below 35 -> buy the next open; sell at the open after RSI(4) closes above 55, or after 10 days. Stop 3 ATR.
  TOM    last business day of the month -> buy the close, sell at the close 3 trading days later. Stop 5 ATR.
MARKETS: controls (live now) SPX, NDX, DJI, DAX, FTSE; new: RUT, N225, CAC, STOXX50, HSI, ASX, AEX, IBEX, SMI, KOSPI, TSX.
COST per trade: 0.04% spread + 0.025% a calendar night financing (about 9% a year, today's rate; checker 474).
OPENS: where a market's Yahoo open equals the previous close on more than 20% of days its opens are not real (the FTSE fault, checker 474): RSI4L on that
market is reported but marked UNUSABLE. IBS and TOM use closes only.
PASS (candidate for the DEMO book): net of cost positive in 2010-18 AND 2019-26 with at least 40 trades in each, and t of at least 2.0 over the whole period.
33 new cells are tried; by chance alone about one would pass. Passing cells are judged as a group: the count that pass and their average, against the controls."""
import numpy as np, pandas as pd
out = []
def P(*a):
    s = " ".join(str(x) for x in a); print(s); out.append(s)
def rsi(c, n):
    d = c.diff(); u = d.clip(lower=0).ewm(alpha=1 / n, adjust=False).mean(); dn = (-d.clip(upper=0)).ewm(alpha=1 / n, adjust=False).mean(); return 100 - 100 / (1 + u / dn.replace(0, np.nan))
def load(n):
    d = pd.read_csv(f"data_daily/{n}.csv", index_col=0); d.index = pd.to_datetime(d.index, utc=True).tz_convert(None).normalize(); d = d[~d.index.duplicated()].dropna(); d = d[d.close > 0]
    tr = np.maximum(d.high - d.low, np.maximum((d.high - d.close.shift()).abs(), (d.low - d.close.shift()).abs())); d["atr"] = tr.rolling(20).mean(); d["ma200"] = d.close.rolling(200).mean(); d["r4"] = rsi(d.close, 4); return d
def walk(d, i_entry, px, at_open, stopk, exit_fn, maxd):
    """i_entry: bar of entry; px entry price; returns (exit index, exit price). Stops from the bar after a close entry, or the entry bar itself for an open entry."""
    o, h, l, c = d.open.values, d.high.values, d.low.values, d.close.values; stop = px - stopk * d.atr.values[i_entry - 1 if at_open else i_entry]; n = len(d)
    j = i_entry if at_open else i_entry + 1; held = 0
    while j < n:
        if at_open and j > i_entry and exit_fn(j - 1, held): return j, o[j]          # open books: decided on the last close, out at this open
        if j > i_entry or not at_open:
            if o[j] <= stop: return j, o[j]
        if l[j] <= stop and not (at_open and j == i_entry and o[j] <= stop): return j, stop
        held += 1
        if not at_open and (exit_fn(j, held) or held >= maxd): return j, c[j]
        if at_open and held >= maxd: return (j + 1, o[j + 1]) if j + 1 < n else (j, c[j])
        j += 1
    return None, None
def trades(d, book):
    T = []; n = len(d); c, h, l, o = d.close.values, d.high.values, d.low.values, d.open.values; busy = -1; idx = d.index
    bme = idx == (idx + pd.offsets.BMonthEnd(0)); last_of_month = np.r_[idx.month[:-1] != idx.month[1:], False]
    for i in range(210, n - 12):
        if i <= busy: continue
        if book == "IBS":
            if not (h[i] > l[i] and (c[i] - l[i]) / (h[i] - l[i]) < 0.2): continue
            j, x = walk(d, i, c[i], False, 5, lambda k, held: c[k] > h[k - 1], 5); e = c[i]; t0 = idx[i]
        elif book == "TOM":
            if not last_of_month[i]: continue
            j, x = walk(d, i, c[i], False, 5, lambda k, held: False, 3); e = c[i]; t0 = idx[i]
        else:
            if not (c[i] > d.ma200.values[i] and d.r4.values[i] < 35): continue
            j, x = walk(d, i + 1, o[i + 1], True, 3, lambda k, held: d.r4.values[k] > 55, 10); e = o[i + 1]; t0 = idx[i + 1]
        if j is None: break
        nights = (idx[j] - t0).days; T.append((t0, 100 * (x / e - 1), 100 * (x / e - 1) - 0.04 - 0.025 * nights)); busy = j if book != "RSI4L" else j - 1
    return pd.DataFrame(T, columns=["t", "gross", "net"])
CTRL = ["SPX", "NDX", "DJI", "DAX", "FTSE"]; NEW = ["RUT", "N225", "CAC", "STOXX50", "HSI", "ASX", "AEX", "IBEX", "SMI", "KOSPI", "TSX"]; passed = []; ALLT = {}
P("market   stale opens | book    n    gross   net    t(net) | 2010-18 n  net | 2019-26 n  net | a year | verdict")
for m in CTRL + NEW:
    d = load(m); d = d[d.index >= "2009-01-01"]; stale = float((d.open == d.close.shift()).mean())
    for b in ("IBS", "RSI4L", "TOM"):
        T = trades(d, b); T = T[T.t >= "2010-01-01"]; a, z = T[T.t < "2019-01-01"], T[T.t >= "2019-01-01"]; t = T.net.mean() / T.net.std() * np.sqrt(len(T)) if len(T) > 5 else np.nan
        bad = b == "RSI4L" and stale > 0.20; ok = (not bad) and len(a) >= 40 and len(z) >= 40 and a.net.mean() > 0 and z.net.mean() > 0 and t >= 2.0
        P(f"{m:8s} {100 * stale:4.0f}%      | {b:6s} {len(T):4d}  {T.gross.mean():+.3f} {T.net.mean():+.3f}  {t:+5.1f}  | {len(a):4d} {a.net.mean():+.3f} | {len(z):4d} {z.net.mean():+.3f} | {len(T) / 17:4.1f} | {'UNUSABLE (opens not real)' if bad else 'PASS' if ok else '-'}{'' if m in NEW else '  [control: live now]'}")
        ALLT[(m, b)] = T
        if ok and m in NEW: passed.append((m, b, len(T) / 17, T.net.mean()))
P(f"\nNEW cells passing: {len(passed)} of {3 * len(NEW)}: " + "; ".join(f"{m} {b} ({n:.0f} a year, {x:+.2f}%)" for m, b, n, x in passed))
if passed:
    X = pd.concat([ALLT[(m, b)].assign(cell=f"{m} {b}") for m, b, _, _ in passed]); y = X.groupby(X.t.dt.year).net.agg(["sum", "size"]).round(1)
    P(f"together: {len(X) / 17:.0f} more trades a year, net {X.net.mean():+.3f}% a trade; losing years {int((y['sum'] < 0).sum())} of {len(y)}; by year (sum of net %): {y['sum'].to_dict()}")
C = pd.concat([ALLT[(m, b)] for m in CTRL for b in ("IBS", "RSI4L", "TOM")]); N = pd.concat([ALLT[(m, b)] for m in NEW for b in ("IBS", "RSI4L", "TOM")])
P(f"all control cells: {len(C) / 17:.0f} trades a year, net {C.net.mean():+.3f}% | all new cells, passed or not: {len(N) / 17:.0f} a year, net {N.net.mean():+.3f}% (2010-18 {N[N.t < '2019'].net.mean():+.3f}, 2019-26 {N[N.t >= '2019'].net.mean():+.3f})")
for b in ("IBS", "RSI4L", "TOM"):
    n_ = pd.concat([ALLT[(m, b)] for m in NEW]); c_ = pd.concat([ALLT[(m, b)] for m in CTRL]); P(f"   {b}: controls net {c_.net.mean():+.3f}% (n {len(c_)}) | new markets net {n_.net.mean():+.3f}% (n {len(n_)}; 2010-18 {n_[n_.t < '2019'].net.mean():+.3f}, 2019-26 {n_[n_.t >= '2019'].net.mean():+.3f})")
open("runs/research/widen_books.txt", "w").write("\n".join(out) + "\n")
