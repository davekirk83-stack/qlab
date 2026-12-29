"""Doc 514 - PAPER ledger for the slow range-break trade (no orders anywhere; public data only). Checker 514: WEAK = made money, unproven; one paper line
justified, to be judged on its EXCESS over a matched random buy (expect about +0.1R a trade, long losing runs, a few trades carrying it).
RULE (fixed 29 Dec 2026): an established range (structure scanner v2, 4-hour bars) breaks UP and is confirmed (three 4-hour closes in a row beyond the top by
a tenth of the range's height, or one close beyond by a third). Buy that close. Stop = the range top minus a tenth of its height. No target: once 1R up the
stop follows each confirmed 4-hour swing low (x0.999). 30-day limit. One position per market.
MARKETS: BTC ETH SOL XRP BNB DOGE ADA LINK AVAX LTC (Binance); US Tech 100, US 500, gold, US crude (Yahoo futures). Costs: coins 0.14% a side; others 0.01%
a side (crude 0.03%) plus 0.018% a day. BENCHMARK logged beside it: for each real entry, a buy in the same market at a 4-hour bar drawn by fixed hash from the
30 days before it, same stop distance and exit. Counted from confirmations on or after 29 Dec 2026. Writes runs/range_break_paper/ledger.csv and latest.md."""
import os, sys, hashlib, numpy as np, pandas as pd, warnings; warnings.filterwarnings("ignore")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import structure_scanner as S
START = pd.Timestamp("2026-12-29", tz="UTC"); COINS = ("BTC", "ETH", "SOL", "XRP", "BNB", "DOGE", "ADA", "LINK", "AVAX", "LTC"); FUT = {"US Tech 100": 0.0001, "US 500": 0.0001, "Gold": 0.0001, "US crude": 0.0003}
def data(n):
    if n in COINS: return S.binance(n + "USDT", "4h", "2025-06-01")
    return S.load(n)[0]
def one(X, j, e, stop, t):
    H, L, C, O, SL, N = X["H"], X["L"], X["C"], X["O"], X["SL"], len(X["C"]); risk = e - stop; st = stop; armed = False
    for k in range(j + 1, min(j + 181, N)):
        if L[k] <= st: return min(st, O[k]), k, "stop", st
        if not armed and H[k] >= e + risk: armed = True
        if armed and np.isfinite(SL[k]) and st < SL[k] * 0.999 < C[k]: st = SL[k] * 0.999
        if k == j + 180: return C[k], k, "time", st
    return None, N - 1, "open", st
rows = []; asof = None
for n in COINS + tuple(FUT):
    try: d4 = data(n)
    except Exception as ex: print("skipped", n, str(ex)[:70]); continue
    cl, cur, Xw = S.walk(d4); t = d4.index; asof = t[-1] if asof is None else max(asof, t[-1]); SL = np.full(len(t), np.nan); last = np.nan; conf = {int(i) + S.PIV: Xw["L"][int(i)] for i in Xw["sli"]}
    for k in range(len(t)):
        if k in conf: last = conf[k]
        SL[k] = last
    X = dict(H=Xw["H"], L=Xw["L"], C=Xw["C"], O=d4.open.values, SL=SL); cost, fin = (0.0014, 0.0) if n in COINS else (FUT[n], 0.00018); busy = -1
    for r in cl:
        j = r["end"]
        if r["exit"] != 1 or j <= busy or t[j] < START: continue
        w = r["RH"] - r["RL"]; e = X["C"][j]; stop = r["RH"] - 0.1 * w
        if e <= stop: continue
        for book, jj in (("book", j), ("bench", max(j - 1 - int(hashlib.sha256(f"{n}{t[j]}".encode()).hexdigest(), 16) % 180, 60))):
            ee = X["C"][jj]; ss = ee - (e - stop) / e * ee; px, kx, why, stn = one(X, jj, ee, ss, t); lastpx = X["C"][-1] if px is None else px; days = (t[kx] - t[jj]).total_seconds() / 86400
            net = lastpx / ee - 1 - 2 * cost - fin * days; rows.append(dict(market=n, book=book, entered=t[jj], entry=ee, stop0=ss, stop_now=stn, range_low=r["RL"], range_high=r["RH"], exit_time=(t[kx] if px is not None else pd.NaT), exit=px, why=why, pct=net * 100, R=net * ee / (ee - ss)))
            if book == "book": busy = kx if px is not None else len(t)
T = pd.DataFrame(rows); os.makedirs(f"{S.ROOT}/runs/range_break_paper", exist_ok=True); T.to_csv(f"{S.ROOT}/runs/range_break_paper/ledger.csv", index=False, float_format="%.6g")
def summ(Z):
    z = Z[Z.why != "open"] if len(Z) else Z
    return "0 closed" if not len(z) else f"{len(z)} closed, {(z.R > 0).mean():.0%} won, total {z.R.sum():+.1f}R, average {z.R.mean():+.2f}R ({z.pct.mean():+.2f}% of position)"
B = T[T.book == "book"] if len(T) else T; Q = T[T.book == "bench"] if len(T) else T
o = [f"# Range-break paper book, 4-hour bars to {asof:%Y-%m-%d %H:%M} UTC", "", "Paper only, no orders. Buys a confirmed break up out of an established range on 14 markets and trails it (doc 514; independent check: weak, unproven).",
     "Counted from 29 Dec 2026. Expect about one trade a week, four in ten winners, a few trades carrying it. Judge on the excess over the benchmark at 100+ trades.", "",
     f"**Book:** {summ(B)}; {int((B.why == 'open').sum()) if len(B) else 0} open.", f"**Benchmark (a buy in the same market at a random time in the 30 days before, same stop and exit):** {summ(Q)}.", "",
     "| Market | Entered (UTC) | Range broken | Entry | First stop | Stop now | Exit | Result |", "|---|---|---|---|---|---|---|---|"]
for r in (B.itertuples() if len(B) else []):
    o.append(f"| {r.market} | {r.entered:%d %b %H:%M} | {S.fmt(r.range_low)}-{S.fmt(r.range_high)} | {S.fmt(r.entry)} | {S.fmt(r.stop0)} | {S.fmt(r.stop_now)} | {'open' if r.why == 'open' else S.fmt(r.exit) + ' (' + r.why + f', {r.exit_time:%d %b})'} | {r.R:+.2f}R ({r.pct:+.1f}%) |")
open(f"{S.ROOT}/runs/range_break_paper/latest.md", "w").write("\n".join(o) + "\n"); print("\n".join(o))
