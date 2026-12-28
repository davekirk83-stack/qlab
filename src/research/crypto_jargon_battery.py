"""Doc 497 - the 19 cards DK sent 28 Dec 16:41 (Barbados), no text: @Crypto_jargon "20 crypto day-trading charts to study" (card 10 not in the set).
Each card is a textbook setup shown on ONE hand-picked chart ("Illustrative historical example only, not performance evidence" is printed on every card).
This runs each as a rule on every occurrence. RULES FIXED BEFORE THE RUN. BTC, ETH, SOL, XRP 15-min, 2020 - late 2026; day = UTC day (the cards' 5:30 AM IST).
Entry at the signal bar's close at market (0.14%); stop as the card says (0.14% on a stop); two exits for every setup:
  2R  = resting target at twice the risk, 3-day limit;    RUN = no target, once 1R up the stop follows each new known 4-hour swing low (high for shorts), 30 days.
Trades with risk under 0.3% or over 6% of price skipped; one trade at a time per setup per coin. Shown: trades, target-hit rate against the 33.3% a coin flip gives
at 2:1, mean R before and after costs, halves, and the four coins separately.
 01 Opening range: first hour of the UTC day; first 15m close outside while the other edge is intact; stop mid-range. Long and short.
 02 Round number: 3+ bars rejected within 0.3% under a round level in 24h and no close above it; first close above; stop 1 ATR under the level. Long.
 03 VWAP reclaim: 8+ consecutive closes under the day's VWAP, then a close above; stop under the low of that stretch. Long.
 04 Prior-day high: first close of the day above yesterday's high; stop 1 ATR under it. Long.
 05 Pivot R1: first close above R1 (classic pivots from yesterday); stop at the pivot. Long.
 06 Breakout retest: after 04, a bar whose low comes back within 0.2% of the level and closes above it; stop 0.5 ATR under the level. Long.
 07 Failed breakout: after 04, a close back under the level within 12 bars; stop above the high since the break. Short.
 08 Volume climax: volume 5x the prior 24h average and a lower wick of 60%+ of the bar; stop under the wick. Long.
 09 NR7: an hourly bar with the narrowest range of 7; first 15m close outside it in the next hour; stop the other side. Both ways.
 11 Bollinger squeeze: band width at its 96-bar low within the last 4 bars; close outside a band; stop at the mid-band. Both ways.
 12 Bull flag: a rise of 4%+ within 12 bars, a pullback of 15-50% of it lasting 6+ bars, then a close above the pole high; stop under the flag low. Long.
 13 VWAP stretch: high 3%+ above the day's VWAP, then a close under the previous bar's low; stop above the day's high. Short.
 14 Head and shoulders: three swing highs, middle one highest by 0.5%+, shoulders within 1.5%; close under the lower trough within 30 bars; stop at the right shoulder. Short.
 15 Ascending triangle: two swing highs within 0.3%, swing lows rising; close above; stop under the last swing low. Long.
 16 Inside bar (1h): an hour inside the prior hour; first 15m close outside the mother bar within 2h; stop the other side. Both ways.
 17 US open: the 2h range before the US cash open; first 15m close outside it within 2h after; stop mid-range. Both ways.
 18 Support turns resistance: a close under yesterday's low, then a bar whose high returns within 0.2% of it and closes under; stop 0.5 ATR above. Short.
 19 Higher-low pullback: three rising swing lows with rising swing highs; enter when the third low is confirmed; stop under it. Long.
 20 Swing-high break with ATR stop: close above the last swing high; stop 1.5 ATR under entry. Long.
PASS: net R > 0 on the pooled four coins in both halves (to 2023 / 2024-26), month-clustered t >= 2, and at least three of four coins positive.
19 setups x 2 exits = 38 looks: one or two will pass by luck at t 2; a pass goes to the independent checker with a random-entry control (doc 495's lesson: the
RUN exit on longs collects the coins' rise, so longs are judged against random longs with the same exit)."""
import warnings; warnings.filterwarnings("ignore")
import numpy as np, pandas as pd, sys
def load(sym):
    if sym == "BTCUSDT":
        d = pd.read_csv("data_binance/BTCUSDT_15m_taker.csv.gz", index_col=0, parse_dates=True); d.index = d.index.tz_localize("UTC") if d.index.tz is None else d.index; return d[["open", "high", "low", "close", "vol"]]
    b = pd.read_csv(f"data_binance/{sym}_5m.csv.gz"); b.index = pd.to_datetime(b.t, unit="ms", utc=True)
    return b.resample("15min").agg({"o": "first", "h": "max", "l": "min", "c": "last", "v": "sum"}).dropna().rename(columns={"o": "open", "h": "high", "l": "low", "c": "close", "v": "vol"})
def signals(d):
    O, H, L, C, V = (d[c].values for c in ("open", "high", "low", "close", "vol")); U = d.index; N = len(C); S = {}
    pc = np.r_[C[0], C[:-1]]; tr = np.maximum(H - L, np.maximum(abs(H - pc), abs(L - pc))); ATR = pd.Series(tr).rolling(14).mean().values
    dayi = U.normalize(); dg = d.groupby(dayi); DH, DL, DCl = dg.high.max().shift(1), dg.low.min().shift(1), dg.close.last().shift(1)
    PDH = DH.reindex(dayi).values; PDL = DL.reindex(dayi).values; PP = ((DH + DL + DCl) / 3).reindex(dayi).values; R1 = 2 * PP - PDL
    tp = (H + L + C) / 3; VW = (pd.Series(tp * V).groupby(dayi.values).cumsum() / pd.Series(V).groupby(dayi.values).cumsum().replace(0, np.nan)).values
    starts = np.r_[0, np.nonzero(np.diff(dayi.asi8))[0] + 1, N]
    hs, ls = pd.Series(H), pd.Series(L); ph = (hs == hs.rolling(5, center=True).max()).values; pl = (ls == ls.rolling(5, center=True).min()).values
    SH = pd.Series(np.where(ph, H, np.nan)).shift(2).ffill().values
    s01, s04, s05, s06, s07, s03, s13, s18 = [], [], [], [], [], [], [], []
    for a, b in zip(starts[:-1], starts[1:]):
        if b - a < 90: continue
        hi, lo = H[a:a + 4].max(), L[a:a + 4].min(); mh, ml = hi, lo
        for k in range(a + 4, b):
            if C[k] > hi and ml >= lo: s01.append((k, 1, (hi + lo) / 2)); break
            if C[k] < lo and mh <= hi: s01.append((k, -1, (hi + lo) / 2)); break
            mh = max(mh, H[k]); ml = min(ml, L[k])
        if np.isfinite(PDH[a]):
            kb = None
            for k in range(a, b):
                if kb is None:
                    if C[k] > PDH[a]: kb = k; s04.append((k, 1, PDH[a] - ATR[k])); hh = H[k]; done6 = done7 = False
                else:
                    hh = max(hh, H[k])
                    if not done6 and abs(L[k] / PDH[a] - 1) <= 0.002 and C[k] > PDH[a]: s06.append((k, 1, PDH[a] - 0.5 * ATR[k])); done6 = True
                    if not done7 and k <= kb + 12 and C[k] < PDH[a]: s07.append((k, -1, hh)); done7 = True
            for k in range(a, b):
                if C[k] > R1[a]:
                    if k > a: s05.append((k, 1, PP[a] if PP[a] < C[k] else C[k] - ATR[k]))
                    break
            kb = None
            for k in range(a, b):
                if kb is None:
                    if C[k] < PDL[a]: kb = k
                elif abs(H[k] / PDL[a] - 1) <= 0.002 and C[k] < PDL[a]: s18.append((k, -1, PDL[a] + 0.5 * ATR[k])); break
        run = 0; lowrun = np.inf; got = False; dayhi = -np.inf; armed = False; got13 = False
        for k in range(a + 1, b):
            if not np.isfinite(VW[k]): continue
            if C[k] < VW[k]: run += 1; lowrun = min(lowrun, L[k])
            else:
                if run >= 8 and not got: s03.append((k, 1, lowrun * 0.999)); got = True
                run = 0; lowrun = np.inf
            dayhi = max(dayhi, H[k])
            if H[k] >= VW[k] * 1.03: armed = True
            if armed and not got13 and C[k] < L[k - 1]: s13.append((k, -1, dayhi * 1.001)); got13 = True
    S["01 opening range"] = s01; S["03 VWAP reclaim"] = s03; S["04 prior-day high"] = s04; S["05 pivot R1"] = s05; S["06 breakout retest"] = s06; S["07 failed breakout"] = s07; S["13 VWAP stretch (short)"] = s13; S["18 support turns resistance"] = s18
    mag = 10.0 ** np.floor(np.log10(C)); step = np.where(C / mag >= 3, mag / 10, mag / 20); lvl = np.ceil(pc / step) * step
    rej = pd.Series(((H >= lvl * 0.997) & (C < lvl)).astype(float)); s02 = []; last = -999
    for k in np.nonzero((C > lvl) & (pc <= lvl))[0]:
        if k < 100 or k - last < 96: continue
        w = slice(k - 96, k); tests = ((H[w] >= lvl[k] * 0.997) & (C[w] < lvl[k])).sum()
        if tests >= 3 and (C[w] <= lvl[k]).all(): s02.append((k, 1, lvl[k] - ATR[k])); last = k
    S["02 round number"] = s02
    va = pd.Series(V).rolling(96).mean().shift(1).values; rng = H - L; wick = np.minimum(O, C) - L
    S["08 volume climax"] = [(k, 1, L[k] * 0.999) for k in np.nonzero((V >= 5 * va) & (rng > 0) & (wick >= 0.6 * rng))[0]]
    g = d.resample("1h").agg({"high": "max", "low": "min"}).dropna(); r1h = (g.high - g.low); nr7 = (r1h == r1h.rolling(7).min()).values; inside = ((g.high < g.high.shift(1)) & (g.low > g.low.shift(1))).values
    pos = U.get_indexer(g.index + pd.Timedelta(hours=1)); gh, gl = g.high.values, g.low.values; s09, s16 = [], []
    for i in range(8, len(g) - 3):
        k0 = pos[i]
        if k0 < 0: continue
        if nr7[i]:
            for k in range(k0, min(N, k0 + 4)):
                if C[k] > gh[i]: s09.append((k, 1, gl[i])); break
                if C[k] < gl[i]: s09.append((k, -1, gh[i])); break
        if inside[i]:
            for k in range(k0, min(N, k0 + 8)):
                if C[k] > gh[i - 1]: s16.append((k, 1, gl[i - 1])); break
                if C[k] < gl[i - 1]: s16.append((k, -1, gh[i - 1])); break
    S["09 NR7 hour"] = s09; S["16 inside bar 1h"] = s16
    m = pd.Series(C).rolling(20).mean(); sd = pd.Series(C).rolling(20).std(); wid = (4 * sd / m); sq = (wid <= wid.rolling(96).min() * 1.0001).rolling(4).max().shift(1).fillna(0).values > 0
    up, dn, mid = (m + 2 * sd).values, (m - 2 * sd).values, m.values
    S["11 Bollinger squeeze"] = [(k, 1, mid[k]) for k in np.nonzero(sq & (C > up) & (pc <= np.r_[up[0], up[:-1]]))[0]] + [(k, -1, mid[k]) for k in np.nonzero(sq & (C < dn) & (pc >= np.r_[dn[0], dn[:-1]]))[0]]
    s12 = []; prevmax = pd.Series(H).rolling(35).max().shift(6).values
    for k in np.nonzero((C > prevmax) & (pc <= prevmax))[0]:
        if k < 60: continue
        w0 = k - 40; ih = w0 + int(np.argmax(H[w0:k - 5])); phv = H[ih]; plv = L[max(0, ih - 12):ih + 1].min()
        if phv / plv - 1 < 0.04 or k - ih < 6: continue
        fl = L[ih + 1:k].min(); ret = (phv - fl) / (phv - plv)
        if 0.15 <= ret <= 0.5 and H[ih + 1:k].max() <= phv: s12.append((k, 1, fl * 0.999))
    S["12 bull flag"] = s12
    PH = np.nonzero(ph)[0]; PL = np.nonzero(pl)[0]; s14, s15, s19 = [], [], []
    for a_, b_, c_ in zip(PH[:-2], PH[1:-1], PH[2:]):
        if c_ - a_ > 120: continue
        h1, h2, h3 = H[a_], H[b_], H[c_]
        if h2 >= max(h1, h3) * 1.005 and abs(h1 / h3 - 1) <= 0.015:
            neck = min(L[a_:b_ + 1].min(), L[b_:c_ + 1].min())
            for k in range(c_ + 3, min(N, c_ + 31)):
                if H[k] > h3: break
                if C[k] < neck: s14.append((k, -1, h3 * 1.001)); break
    for a_, b_ in zip(PH[:-1], PH[1:]):
        if b_ - a_ > 80 or abs(H[a_] / H[b_] - 1) > 0.003: continue
        lows = PL[(PL > a_ - 20) & (PL < b_ + 20)]
        if len(lows) >= 2 and L[lows[-1]] > L[lows[-2]]:
            top = max(H[a_], H[b_])
            for k in range(max(b_, lows[-1]) + 3, min(N, b_ + 41)):
                if L[k] < L[lows[-1]]: break
                if C[k] > top: s15.append((k, 1, L[lows[-1]] * 0.999)); break
    for i in range(2, len(PL)):
        a_, b_, c_ = PL[i - 2], PL[i - 1], PL[i]
        if c_ - a_ > 150 or not (L[a_] < L[b_] < L[c_]): continue
        hh = PH[(PH > a_) & (PH < c_)]
        if len(hh) >= 2 and H[hh[-1]] > H[hh[-2]] and c_ + 2 < N: s19.append((c_ + 2, 1, L[c_] * 0.999))
    S["14 head and shoulders"] = s14; S["15 ascending triangle"] = s15; S["19 higher-low pullback"] = s19
    S["20 swing-high break, ATR stop"] = [(k, 1, C[k] - 1.5 * ATR[k]) for k in np.nonzero((C > SH) & (pc <= np.r_[SH[0], SH[:-1]]) & np.isfinite(SH) & np.isfinite(ATR))[0]]
    ny = U.tz_convert("America/New_York"); op = np.nonzero((ny.hour == 9) & (ny.minute == 30) & (ny.dayofweek < 5))[0]; s17 = []
    for k0 in op:
        if k0 < 10 or k0 + 9 >= N: continue
        hi, lo = H[k0 - 8:k0].max(), L[k0 - 8:k0].min()
        for k in range(k0, k0 + 8):
            if C[k] > hi: s17.append((k, 1, (hi + lo) / 2)); break
            if C[k] < lo: s17.append((k, -1, (hi + lo) / 2)); break
    S["17 US open range"] = s17
    g4 = d.resample("4h").agg({"high": "max", "low": "min"}).dropna()
    t4l = g4.low.where(g4.low == g4.low.rolling(5, center=True).min()).shift(3).ffill().reindex(U, method="ffill").values; t4h = g4.high.where(g4.high == g4.high.rolling(5, center=True).max()).shift(3).ffill().reindex(U, method="ffill").values
    return dict(O=O, H=H, L=L, C=C, U=U, N=N, t4l=t4l, t4h=t4h), S
def sim(P, sigs, mode):
    O, H, L, C, U, N, t4l, t4h = (P[k] for k in ("O", "H", "L", "C", "U", "N", "t4l", "t4h")); out = []; busy = -1; CST = 0.0014
    for k, sd, stop in sorted(sigs):
        if k <= busy or k >= N - 96 * 31 or not np.isfinite(stop): continue
        e = C[k]; risk = (e - stop) * sd
        if risk / e < 0.003 or risk / e > 0.06: continue
        tgt = e + sd * 2 * risk; lim = k + (288 if mode == "2R" else 2880); up1 = False; res = None; hit = False; kx = k
        for kx in range(k + 1, min(N - 1, lim) + 1):
            if (L[kx] <= stop) if sd == 1 else (H[kx] >= stop): px = min(stop, O[kx]) if sd == 1 else max(stop, O[kx]); res = sd * (px - e) / risk - CST * e / risk; break
            if mode == "2R":
                if (H[kx] >= tgt) if sd == 1 else (L[kx] <= tgt): res = 2.0; hit = True; break
            else:
                if not up1 and ((H[kx] >= e + risk) if sd == 1 else (L[kx] <= e - risk)): up1 = True
                if up1:
                    if sd == 1 and np.isfinite(t4l[kx]) and t4l[kx] * 0.999 < C[kx]: stop = max(stop, t4l[kx] * 0.999)
                    if sd == -1 and np.isfinite(t4h[kx]) and t4h[kx] * 1.001 > C[kx]: stop = min(stop, t4h[kx] * 1.001)
        if res is None: res = sd * (C[kx] - e) / risk - CST * e / risk
        out.append((U[k], res - CST * e / risk, hit, CST * e / risk * (1 if hit else 2))); busy = kx
    return pd.DataFrame(out, columns=["t", "R", "hit", "cost"]).set_index("t")
COINS = ("BTCUSDT", "ETHUSDT", "SOLUSDT", "XRPUSDT"); DATA = {c: signals(load(c)) for c in COINS}; names = sorted(DATA["BTCUSDT"][1])
mid = pd.Timestamp("2024-01-01", tz="UTC")
for mode in ("2R", "RUN"):
    print(f"\nEXIT = {mode}   (pooled four coins; R net of costs)")
    for nm in names:
        T = {c: sim(DATA[c][0], DATA[c][1][nm], mode) for c in COINS}; A = pd.concat(T.values()).sort_index()
        if len(A) < 30: print(f" {nm:30s} n{len(A)}"); continue
        m = A.R.groupby(A.index.to_period("M")).sum(); a, b = A[A.index < mid], A[A.index >= mid]; gross = (A.R + A.cost).mean()
        flag = "PASS" if (a.R.sum() > 0 and b.R.sum() > 0 and m.mean() / m.std() * len(m) ** .5 >= 2 and sum(t.R.sum() > 0 for t in T.values()) >= 3) else ""
        print(f" {nm:30s} n{len(A):6d}" + (f" hit {A.hit.mean():.1%}" if mode == "2R" else f" won {(A.R > 0).mean():.0%}") + f" gross {gross:+.3f}R net {A.R.mean():+.3f}R | to 2023 {a.R.sum():+7.0f}R 2024-26 {b.R.sum():+7.0f}R | month-t {m.mean() / m.std() * len(m) ** .5:+.1f} | " + " ".join(f"{c[:3]} {t.R.mean():+.2f}" for c, t in T.items()) + f" {flag}", flush=True)
