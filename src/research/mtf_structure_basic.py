"""Doc 494 - the standard multi-timeframe structure entry, as it is taught everywhere (DK 28 Dec 08:24 Barbados: "Try looking online as well please this is for
most people very basic trading strategy"). Sources read first: TradingView education on break of structure ("the higher timeframe sets the primary bias, the lower
timeframe provides entry precision"; entry on the break or on the retest), mql5 ("bullish when its last two swings print a higher high and a higher low"; triggers
only in the direction of the higher-timeframe alignment), TradeZella playbooks (sweep, break of structure, enter the pullback, stop under the swept low, target the
opposing highs), babypips ("H4 for analysis and setup and M15 for entry and confirmation").
What my docs 491-493 got wrong against that: they took confirmations at a 24-hour LOW after a flush (mostly against the 4-hour swing), used a fixed +3% target and
required a higher low before the break. The standard version is WITH the 4-hour swing, on a pullback, target the prior high.
RULES FIXED BEFORE THE RUN. BTC 15-min 2020 - Dec 2026 (and ETH, SOL, XRP, LINK 2020 - Nov 2026 from 5-min bars as the breadth check). Revolut X costs.
 4-HOUR BIAS  swings = highest/lowest of 5 four-hour bars (known 2 bars later). Bullish when the last two known swing highs are rising AND the last two known swing
              lows are rising. (Bearish = mirror; shown for contrast only - Revolut X cannot short.)
 PULLBACK     while bullish, price trades below the most recent known 15-minute swing low (swings = 5 bars, known 2 bars later). The pullback low is tracked.
 CONFIRMATION a 15-minute bar CLOSES above the most recent known 15-minute swing high (the last lower high) = change of character. Must come within 24h.
 ENTRY        E1 market at that close.   E2 resting bid at the broken swing high (retest), 6h.   E3 resting bid at the high of the last down candle before the break
              (the 'order block'), 6h.
 STOP         0.1% under the pullback low. Trades with risk under 0.4% or over 5% of price are skipped.
 TARGET       T2R = 2 x risk.   TPH = the last known 4-hour swing high (skipped if it is less than 1 x risk away).   7-day limit. One trade at a time.
 DISCOUNT     optional: only if the entry is in the lower half of the last 4-hour swing (low to high).
 Results in R (multiples of the risk) and in % of the position, net of costs. Halves to 2023 / 2024-26.
PASS: net R > 0 in both halves on BTC with month-clustered t >= 2, the other four coins pooled also positive, and with-bias better than against-bias.
A pass goes to the independent checker, then a shadow paper book."""
import warnings; warnings.filterwarnings("ignore")
import sys, numpy as np, pandas as pd
TAKER, SLIP = 0.0009, 0.0005; MKC = TAKER + SLIP
def load(sym):
    if sym == "BTCUSDT":
        d = pd.read_csv("data_binance/BTCUSDT_15m_taker.csv.gz", index_col=0, parse_dates=True); d.index = d.index.tz_localize("UTC") if d.index.tz is None else d.index; return d[["open", "high", "low", "close"]]
    b = pd.read_csv(f"data_binance/{sym}_5m.csv.gz"); b.index = pd.to_datetime(b.t, unit="ms", utc=True)
    return b.resample("15min").agg({"o": "first", "h": "max", "l": "min", "c": "last"}).dropna().rename(columns={"o": "open", "h": "high", "l": "low", "c": "close"})
def prep(d):
    O, H, L, C = d.open.values, d.high.values, d.low.values, d.close.values; U = d.index; N = len(C)
    hs, ls = pd.Series(H), pd.Series(L); ph = (hs == hs.rolling(5, center=True).max()).values; pl = (ls == ls.rolling(5, center=True).min()).values
    SH = pd.Series(np.where(ph, H, np.nan)).shift(2).ffill().values; SL = pd.Series(np.where(pl, L, np.nan)).shift(2).ffill().values      # last KNOWN 15m swing high / low
    g = d.resample("4h").agg({"high": "max", "low": "min"}).dropna(); gh, gl = g.high, g.low
    p4h = gh.where(gh == gh.rolling(5, center=True).max()); p4l = gl.where(gl == gl.rolling(5, center=True).min())
    h1 = p4h.shift(3).ffill(); l1 = p4l.shift(3).ffill()                                                    # known once 2 later bars have CLOSED (shift 3 on bar-open stamps)
    def prev(s): x = s.dropna(); ch = x[x != x.shift()]; return ch.shift(1).reindex(s.index, method="ffill")
    h0 = prev(h1); l0 = prev(l1)
    bull = ((h1 > h0) & (l1 > l0)); bear = ((h1 < h0) & (l1 < l0))
    f = lambda s: s.reindex(U, method="ffill").values
    return dict(O=O, H=H, L=L, C=C, U=U, N=N, SH=SH, SL=SL, bull=f(bull).astype(bool), bear=f(bear).astype(bool), h4=f(h1), l4=f(l1))
def run(P, entry="E2", target="T2R", discount=False, bias="bull"):
    O, H, L, C, U, N, SH, SL = (P[k] for k in ("O", "H", "L", "C", "U", "N", "SH", "SL")); ok = P["bull"] if bias == "bull" else (~P["bull"] & ~P["bear"] if bias == "none" else P["bear"])
    out = []; k = 500; pb = None
    while k < N - 700:
        if pb is None:
            if ok[k] and np.isfinite(SL[k]) and L[k] < SL[k] and np.isfinite(SH[k]): pb = dict(lo=L[k], start=k)
            k += 1; continue
        pb["lo"] = min(pb["lo"], L[k])
        if not ok[k] or k - pb["start"] > 96: pb = None; k += 1; continue
        if not (C[k] > SH[k]): k += 1; continue
        lvl = SH[k]; lo = pb["lo"]; kc = k; pb = None                              # confirmation at bar kc
        if entry == "E1": e = C[kc]; ke = kc; cost_in = MKC
        else:
            if entry == "E2": px = lvl
            else:
                j = kc
                while j > kc - 30 and C[j] >= O[j]: j -= 1
                px = H[j] if j > kc - 30 else lvl
                px = min(px, C[kc])
            ke = None
            for q in range(kc + 1, min(N - 1, kc + 24) + 1):
                if L[q] <= px: ke = q; break
                if L[q] < lo: break
            if ke is None: k = kc + 1; continue
            e = px; cost_in = 0.0
        stop = lo * 0.999; risk = e - stop
        if risk / e < 0.004 or risk / e > 0.05: k = kc + 1; continue
        if discount and not (e <= (P["h4"][kc] + P["l4"][kc]) / 2): k = kc + 1; continue
        tgt = e + 2 * risk if target == "T2R" else P["h4"][kc]
        if target == "TPH" and not (np.isfinite(tgt) and tgt >= e + risk): k = kc + 1; continue
        res = None; kx = ke
        if entry != "E1" and L[ke] <= stop: res = (min(stop, O[ke]) - e) / e - MKC
        else:
            for kx in range(ke + 1, min(N - 1, ke + 96 * 7) + 1):
                if L[kx] <= stop: res = (min(stop, O[kx]) - e) / e - MKC - cost_in; break
                if H[kx] >= tgt: res = (tgt - e) / e - cost_in; break
            if res is None: res = (C[kx] - e) / e - MKC - cost_in
        out.append((U[kc], res * 100, res / (risk / e))); k = kx + 1
    return pd.DataFrame(out, columns=["t", "pct", "R"]).set_index("t")
def line(nm, T):
    if len(T) < 10: print(f" {nm}: n{len(T)}"); return
    mid = pd.Timestamp("2024-01-01", tz="UTC"); a, b = T[T.index < mid], T[T.index >= mid]; m = T.R.groupby(T.index.to_period("M")).sum(); cs = T.R.cumsum(); dd = (cs - cs.cummax()).min()
    print(f" {nm:46s} n{len(T):5d} win {(T.R > 0).mean():.0%} mean {T.R.mean():+.3f}R ({T.pct.mean():+.3f}%) total {T.R.sum():+7.1f}R | to 2023 n{len(a)} {a.R.sum():+6.1f}R  2024-26 n{len(b)} {b.R.sum():+6.1f}R | worst fall {dd:+.1f}R month-t {m.mean() / m.std() * len(m) ** .5:+.1f}", flush=True)
P = prep(load("BTCUSDT")); print(f"BTC: 4-hour bias bullish {P['bull'].mean():.0%} of the time, bearish {P['bear'].mean():.0%}")
for e, en in (("E1", "market at the break"), ("E2", "bid at the broken high"), ("E3", "bid at the order block")):
    for tg in ("T2R", "TPH"):
        for dsc in (False, True): line(f"WITH 4h bias, {en}, {tg}{', discount' if dsc else ''}", run(P, e, tg, dsc))
print("contrast (E2, T2R): no clear 4h bias / against the 4h bias (longs while the 4h is bearish)")
line("no clear 4h bias", run(P, "E2", "T2R", False, "none")); line("AGAINST the 4h bias", run(P, "E2", "T2R", False, "bear"))
print("breadth check (WITH 4h bias, E2 and E1, T2R)")
for sym in ("ETHUSDT", "SOLUSDT", "XRPUSDT", "LINKUSDT"):
    try: Q = prep(load(sym)); line(f"{sym} bid at the broken high", run(Q, "E2", "T2R")); line(f"{sym} market at the break", run(Q, "E1", "T2R"))
    except Exception as ex: print(sym, "missing", str(ex)[:60])
