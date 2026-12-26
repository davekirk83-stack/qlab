"""Doc 467 part 2 - DAILY DIP BOOKS: DO THE TRADES THAT HAVE NOT BOUNCED BY DAY N DESERVE TO BE HELD? RULES FIXED BEFORE THE RUN.
Doc 466: in IBS, RSI4L and RSI4 the trades that run to the time limit average -2.3% to -3.6% and give back a third to two thirds of each book's gains.
That is partly selection (winners leave early). The real question is forward-looking: for a trade STILL OPEN at the close of trading day k after entry,
what did holding on earn from that close to its actual exit (net of overnight financing)? If that is negative, a time stop at day k beats holding.
Data: the 2010-2026 replay ledger of the live rules (runs/research/daily_books_ledger_2010_2026.csv) and the runner's own daily closes.
Books: IBS (limit 5 days), RSI4 and RSI4L (limit 10), TPS (limit 30). k = 2, 3, 4, 5, 7 where below the book's limit.
Also split by state at day k: trade showing a loss at that close v showing a profit.
A time stop at day k is a CANDIDATE for a book (to the independent checker, then demo) only if the mean remaining return of trades still open at day k
is negative in BOTH 2010-18 and 2019-26 with at least 40 trades in each half. (It ignores that an earlier exit frees the book to re-enter; the checker's
replay would have to confirm with the runner itself.)"""
import os, sys, importlib.util, numpy as np, pandas as pd
os.environ.setdefault("IG_MODE", "demo"); os.environ["QLAB_ROOT"] = "/home/claude/qlab"; os.environ.setdefault("IG_OUT", "/tmp/dts_out"); sys.path.insert(0, "src")
spec = importlib.util.spec_from_file_location("m", "src/ig_daily_books.py"); m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
H = {n: m.local(n) for n in m.MKT}; T = pd.read_csv("runs/research/daily_books_ledger_2010_2026.csv", parse_dates=["closed", "entered"])
ff = pd.read_csv("data_risk/FEDFUNDS.csv"); ff.columns = ["d", "ff"]; ff["d"] = pd.to_datetime(ff.d); ff = ff.set_index("d").ff
rows = []
for r in T[T.book.isin(["IBS", "RSI4", "RSI4L", "TPS"])].itertuples():
    c = H[r.market].close; c = c[(c.index >= r.entered) & (c.index <= r.closed)]
    rate = (float(ff.asof(r.entered)) + 2.5) / 365 / 100
    for k in (2, 3, 4, 5, 7):
        if len(c) > k + 1:   # still open after the close of day k (entry day = day 0)
            pk = c.iloc[k]; nights = (r.closed - c.index[k]).days
            rows.append((r.book, r.market, r.entered, k, 100 * (r.exit / pk - 1 - rate * nights), 100 * (pk / r.entry - 1)))
D = pd.DataFrame(rows, columns=["book", "mkt", "t", "k", "rem", "sofar"]); out = []
for b in ("IBS", "RSI4L", "RSI4", "TPS"):
    for k in (2, 3, 4, 5, 7):
        x = D[(D.book == b) & (D.k == k)]
        if len(x) < 30: continue
        a, c2 = x[x.t < "2019"], x[x.t >= "2019"]; lo, hi = x[x.sofar < 0], x[x.sofar >= 0]
        cand = len(a) >= 40 and len(c2) >= 40 and a.rem.mean() < 0 and c2.rem.mean() < 0
        out.append(f"{b:6s} still open after day {k}: n {len(x):4d} remaining {x.rem.mean():+.2f}% (t {x.rem.mean()/x.rem.std()*len(x)**.5:+.1f}) | 2010-18 {a.rem.mean():+.2f} (n {len(a)}) 2019-26 {c2.rem.mean():+.2f} (n {len(c2)}) | showing a loss then: n {len(lo)} remaining {lo.rem.mean():+.2f} | showing a profit: n {len(hi)} remaining {hi.rem.mean():+.2f} | {'CANDIDATE' if cand else 'hold'}")
print("\n".join(out)); open("runs/research/daily_time_stop.txt", "w").write(__doc__ + "\n" + "\n".join(out) + "\n")
