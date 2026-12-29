"""Doc 498 - PAPER ledger for the combined breakout book (no orders anywhere; public Binance candles only).
Checker 498: WEAK = made money, unproven -> forward paper, judged on its EXCESS over a random buy in the same trend state.
RULE (fixed 29 Dec 2026, prior-day-high breakout with all levers, as the checker's realistic version):
  Coins   BTC ETH SOL XRP ADA AVAX BNB DOGE LINK LTC (USDT pairs, 15-minute bars, UTC days). One position per coin.
  Signal  the first 15-minute close of the UTC day above the prior day's high.
  Filters daily trend up (yesterday's close above its 50-day average) AND 4-hour swings rising (last two confirmed 4h swing highs and lows both higher).
  Entry   market at the next bar's open. Cost 0.14% each way (Revolut X taker 0.09% + 0.05% slip).
  Stop    prior-day high minus the 15-minute ATR(14), but never closer than 0.35 x the 14-day average daily range. Skip if the risk is under 0.3% or over 6%.
  Exit    no target. Once 1R up, the stop follows each newly confirmed 4-hour swing low (x0.999). 30-day time limit.
BENCHMARK (the drift control): on each coin and UTC day one bar is drawn by a fixed hash from the bars where the SAME two filters are on; buy the next
  open with the same stop sizing and the same exit, one position per coin. The book has to beat this, not zero.
Counted from signals on or after 29 Dec 2026 00:00 UTC. Record 2020-Nov 2026 at these mechanics: about 207 trades a year, 23% winners, +0.35R a trade
(+0.21R in 2024-26), losing runs of 33, about a third of months positive, a handful of trades carry it; unseen coins 2024-26 about zero.
Judge at 100+ counted trades on the excess over the benchmark. Writes runs/breakout_paper/ledger.csv and latest.md."""
import json, time, urllib.request, hashlib, os, sys
import numpy as np, pandas as pd
COINS = ("BTC", "ETH", "SOL", "XRP", "ADA", "AVAX", "BNB", "DOGE", "LINK", "LTC"); CST = 0.0014
START = pd.Timestamp("2026-12-29", tz="UTC"); DATA0 = pd.Timestamp("2026-08-15", tz="UTC")
def fetch(sym, t0=DATA0):
    rows = []; s = int(t0.timestamp() * 1000)
    while True:
        u = f"https://data-api.binance.vision/api/v3/klines?symbol={sym}USDT&interval=15m&limit=1000&startTime={s}"; r = None
        for a in range(4):
            try: r = json.load(urllib.request.urlopen(u, timeout=30)); break
            except Exception: time.sleep(2 + a)
        if r is None: raise RuntimeError(f"no data for {sym}")
        rows += r
        if len(r) < 1000: break
        s = r[-1][0] + 1
    d = pd.DataFrame(rows).iloc[:, :7].astype(float); d.columns = ["t", "open", "high", "low", "close", "vol", "ct"]
    d = d[d.ct < time.time() * 1000]                                            # finished bars only
    d.index = pd.to_datetime(d.t, unit="ms", utc=True); return d[~d.index.duplicated()].sort_index()[["open", "high", "low", "close", "vol"]]
def prep(d):
    O, H, L, C = (d[c].values for c in ("open", "high", "low", "close")); U = d.index; day = U.normalize()
    pc = np.r_[C[0], C[:-1]]; atr = pd.Series(np.maximum(H - L, np.maximum(abs(H - pc), abs(L - pc)))).rolling(14).mean().values
    dl = d.resample("1D").agg({"high": "max", "low": "min", "close": "last"}).dropna(); p = dl.close.shift()
    tr = np.maximum(dl.high - dl.low, np.maximum((dl.high - p).abs(), (dl.low - p).abs()))
    datr = (tr.rolling(14).mean() / dl.close).shift(1).reindex(day).values
    up = (dl.close > dl.close.rolling(50).mean()).shift(1).reindex(day).fillna(False).values.astype(bool); pdh = dl.high.shift(1).reindex(day).values; pdl = dl.low.shift(1).reindex(day).values
    g = d.resample("4h").agg({"high": "max", "low": "min"}).dropna()
    h1 = g.high.where(g.high == g.high.rolling(5, center=True).max()).shift(3).ffill(); l1 = g.low.where(g.low == g.low.rolling(5, center=True).min()).shift(3).ffill()
    def prev(s): x = s.dropna(); ch = x[x != x.shift()]; return ch.shift(1).reindex(s.index, method="ffill")
    bull = ((h1 > prev(h1)) & (l1 > prev(l1))).reindex(U, method="ffill").fillna(False).values.astype(bool); t4l = l1.reindex(U, method="ffill").values
    return dict(O=O, H=H, L=L, C=C, U=U, day=day, atr=atr, datr=datr, up=up, bull=bull, pdh=pdh, pdl=pdl, t4l=t4l, N=len(C))
def book_signals(P):
    out = []; day = P["day"]; starts = np.r_[0, np.nonzero(np.diff(day.asi8))[0] + 1, P["N"]]
    for a, b in zip(starts[:-1], starts[1:]):
        if not np.isfinite(P["pdh"][a]): continue
        for k in range(a, b):
            if P["C"][k] > P["pdh"][a]:
                if np.isfinite(P["atr"][k]): out.append((k, P["pdh"][a] - P["atr"][k]))
                break
    return out
def fbd_signals(P):
    """Second line (doc 500, checker 500: WEAK, different trades from the breakout): the first close of the UTC day under yesterday's low, then a close back
    above it within 12 bars; buy; stop 0.1% under the lowest low since the break. Same filters, stop floor and exit."""
    out = []; day = P["day"]; starts = np.r_[0, np.nonzero(np.diff(day.asi8))[0] + 1, P["N"]]
    for a, b in zip(starts[:-1], starts[1:]):
        if not np.isfinite(P["pdl"][a]): continue
        w = np.nonzero(P["C"][a:b] < P["pdl"][a])[0]
        if not len(w): continue
        kb = a + w[0]
        for k in range(kb + 1, min(b, kb + 13)):
            if P["C"][k] > P["pdl"][a]: out.append((k, P["L"][kb:k + 1].min() * 0.999)); break
    return out
def bench_signals(P, coin):
    out = []; ok = P["up"] & P["bull"] & np.isfinite(P["atr"]) & np.isfinite(P["datr"]); day = P["day"]; starts = np.r_[0, np.nonzero(np.diff(day.asi8))[0] + 1, P["N"]]
    for a, b in zip(starts[:-1], starts[1:]):
        idx = np.nonzero(ok[a:b])[0]
        if not len(idx): continue
        h = int(hashlib.sha256(f"{coin}{day[a].date()}".encode()).hexdigest(), 16); k = a + idx[h % len(idx)]; out.append((k, P["C"][k] - P["atr"][k]))
    return out
def run(P, sigs, filt=True):
    O, H, L, C, U, N = (P[x] for x in ("O", "H", "L", "C", "U", "N")); rows = []; busy = -1
    for k, st0 in sigs:
        if k <= busy or k + 1 >= N: continue
        if filt and not (P["up"][k] and P["bull"][k]): continue
        if not np.isfinite(P["datr"][k]): continue
        c = C[k]; stop = c - max(c - st0, 0.35 * P["datr"][k] * c); e = O[k + 1]; risk = e - stop
        if not (0.003 <= (c - stop) / c <= 0.06) or risk <= 0: continue
        s0 = stop; up1 = False; x = None; kx = k + 1; why = "open"
        for kx in range(k + 1, min(k + 1 + 2880, N)):
            if kx > k + 1 and O[kx] <= stop: x = O[kx]; why = "stop"; break
            if L[kx] <= stop: x = stop; why = "stop"; break
            if H[kx] >= e + risk: up1 = True
            if up1 and np.isfinite(P["t4l"][kx]) and stop < P["t4l"][kx] * 0.999 < C[kx]: stop = P["t4l"][kx] * 0.999
            if kx == k + 2880: x = C[kx]; why = "time"; break
        if x is None:
            busy = N; px = C[N - 1]; rows.append(dict(signal=U[k], entry=e, stop0=s0, stop_now=stop, exit_time=pd.NaT, exit=np.nan, why="open", R=(px - e) / risk - CST * (e + px) / risk, pct=(px / e - 1 - 2 * CST) * 100, last=px))
        else:
            busy = kx; rows.append(dict(signal=U[k], entry=e, stop0=s0, stop_now=stop, exit_time=U[kx], exit=x, why=why, R=(x - e) / risk - CST * (e + x) / risk, pct=(x / e - 1 - 2 * CST) * 100, last=x))
    return rows
def summ(T):
    k = T[T.why != "open"]
    if not len(k): return "0 closed"
    return f"{len(k)} closed, {(k.R > 0).mean():.0%} won, total {k.R.sum():+.1f}R, average {k.R.mean():+.2f}R ({k.pct.mean():+.2f}% of position)"
if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "selftest":      # the repo's own history, to compare with checker 498 (PDH all levers, ten coins)
        sys.path.insert(0, "."); src = open("src/research/crypto_jargon_battery.py").read().split("def signals(")[0]; exec(src); A = []
        for c in COINS:
            P = prep(load(c + "USDT")); A += [dict(r, coin=c, book="book") for r in run(P, book_signals(P))] + [dict(r, coin=c, book="fbd") for r in run(P, fbd_signals(P))] + [dict(r, coin=c, book="bench") for r in run(P, bench_signals(P, c), filt=False)]
        T = pd.DataFrame(A); T = T[T.why != "open"]
        for b, g in T.groupby("book"): print(b, summ(g), "| 2024-26:", summ(g[g.signal >= "2024-01-01"]))
        sys.exit()
    A = []; last = None
    for c in COINS:
        try: P = prep(fetch(c))
        except Exception as ex: print("skipped", c, str(ex)[:80]); continue
        last = P["U"][-1]
        A += [dict(r, coin=c, book="book") for r in run(P, book_signals(P))] + [dict(r, coin=c, book="bench") for r in run(P, bench_signals(P, c), filt=False)] + [dict(r, coin=c, book="fbd") for r in run(P, fbd_signals(P))]
    if last is None: sys.exit("no data")
    T = pd.DataFrame(A); T = T[T.signal >= START].sort_values("signal") if len(T) else T
    os.makedirs("runs/breakout_paper", exist_ok=True); T.to_csv("runs/breakout_paper/ledger.csv", index=False, float_format="%.6g")
    B = T[T.book == "book"] if len(T) else T; X = T[T.book == "bench"] if len(T) else T; bo = B[B.why == "open"] if len(B) else B
    def avg(Z): z = Z[Z.why != "open"] if len(Z) else Z; return z.R.mean() if len(z) else 0.0
    o = [f"# Breakout paper book, 15-minute bars to {last:%Y-%m-%d %H:%M} UTC", "", "Paper only, no orders. Prior-day-high breakout in an uptrend on ten coins, trailed on the 4-hour swings (doc 498, checker 498: weak, unproven).",
         "Counted from 29 Dec 2026. Expect about 4 trades a week, 1 in 4 a winner, long losing runs. Judge at 100+ trades on the excess over the benchmark.", "",
         f"**Book:** {summ(B) if len(B) else '0 closed'}; {len(bo)} open.", f"**Benchmark (random buy in the same trend state, same stop and exit):** {summ(X) if len(X) else '0 closed'}.",
         f"**Second line, failed break of yesterday's low bought back (checker 500: weak; expect about zero):** {summ(T[T.book == 'fbd']) if len(T) else '0 closed'}.", f"**Excess a trade:** {avg(B) - avg(X):+.2f}R (record: about +0.2R).", "", "| Coin | Signal (UTC) | Entry | First stop | Stop now | Exit | Result |", "|---|---|---|---|---|---|---|"]
    for r in (B.itertuples() if len(B) else []):
        o.append(f"| {r.coin} | {r.signal:%d %b %H:%M} | {r.entry:.6g} | {r.stop0:.6g} | {r.stop_now:.6g} | {('open, last ' + format(r.last, '.6g')) if r.why == 'open' else format(r.exit, '.6g') + ' (' + r.why + f', {r.exit_time:%d %b %H:%M})'} | {r.R:+.2f}R ({r.pct:+.1f}%) |")
    open("runs/breakout_paper/latest.md", "w").write("\n".join(o) + "\n"); print("\n".join(o))
