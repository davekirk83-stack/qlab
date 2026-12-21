"""Doc 403 - EMA cross combined with Bollinger Bands and with other indicators. DK 21 Dec 15:04 (Barbados): "Can we combine EMA cross with bollinger bands?" /
"Or any other indicators?"
WHERE WE START (doc 391): the EMA cross book on its own has no edge on the six years it was not built on (-0.04 ATR a trade before costs). So a second
indicator cannot "improve" it; the pair has to find something neither has alone. SEARCHED FIRST: no published test of the pair with results was found.
What exists: retail scripts (EMA trend + band squeeze, EMA bands + Bollinger exhaustion) with no figures; one write-up that coded EMA 9/21, RSI and the
Bollinger/Keltner squeeze on Bitcoin and found none made money; an academic paper on EMA-cross parameter choice only. So these are our own fixed designs,
each a recognised way of pairing a trend tool with a second tool.
SAME GROUND AS DOC 391 so the answers compare: 1-hour bars from Dukascopy minutes, US Tech 100, US 500, Wall Street, Germany 40; IG spread per round trip
2.2 / 0.7 / 4.0 / 3.0 points; overnight financing per 22:00 UTC crossed (three on a Friday): longs 1.9bp, shorts 0.5bp. Entry at the next hour's open.
Resting stop in ATR14 from entry (if the hour gaps through it, the open). Indicator exits act at the next hour's open. One position per market per line.
TREND = EMA50 above EMA200 (up) or below (down). Every line trades both ways, mirror image.
 K1 EMA trend + BOLLINGER PULLBACK: trend up and the hour closes below the lower band (20, 2) -> buy; out when a close is back at or above the 20-hour
    average; stop 2 ATR; 48 hours.
 K2 EMA trend + BOLLINGER SQUEEZE BREAKOUT: band width in the lowest fifth of the last 500 hours at any of the last 6 bars, and the hour closes above the
    upper band with the trend up -> buy; out on a close below the 20-hour average; stop 1.5 ATR; 48 hours.
 K3 EMA trend + RSI DIP: trend up and RSI(2) below 10 -> buy; out when RSI(2) is above 70; stop 2 ATR; 24 hours.
 K4 EMA CROSS + ADX: EMA20 crosses above EMA50 while ADX14 is above 25 and higher than 3 hours before -> buy; out on the opposite cross; stop 2 ATR; 96 hours.
 K5 EMA CROSS + DONCHIAN: within 3 hours after EMA20 crosses above EMA50 the hour closes at a 20-hour high -> buy; out on a close at a 10-hour low; stop
    2 ATR; 96 hours.
 K6 EMA trend + KELTNER SQUEEZE (the "TTM" form): Bollinger band inside the Keltner channel (EMA20 +/- 1.5 ATR) at any of the last 6 bars, now released, with
    the close above the 20-hour average and the trend up -> buy; out on a close below the 20-hour average; stop 1.5 ATR; 48 hours.
 K7 EMA trend + STOCHASTIC: trend up and %K(14,3) crosses up through 20 -> buy; out when %K is above 80; stop 2 ATR; 24 hours.
 K0 (yardstick) the EMA trend alone: buy at each new 20-hour high with the trend up, same exit as K5 - what the trend half earns without a partner.
PERIODS as doc 391: UNSEEN-1 2020-2022, UNSEEN-2 2023-Oct 2025, LAST YEAR Nov 2025-Nov 2026 (the year the old book was fitted on; shown separately).
Results in ATR per trade and summed, after costs; before-cost average beside it.
PASS (to independent rebuild, then the line replaces the EMA cross rule on the DEMO; nothing live, DK decides): the line with the most pooled after-cost ATR
in UNSEEN-1 is the candidate; it passes if it is positive after costs in UNSEEN-1 AND UNSEEN-2 AND LAST YEAR, and positive over all three in at least 3
of the 4 markets. Any other line positive in all three periods is reported as a lead. Seven lines are tried, so a single pass is weaker than it looks."""
import sys, numpy as np, pandas as pd
sys.path.insert(0, "src/research"); from emac_long_history import load, MK
def ind(d):
    c, h, l = d.close, d.high, d.low; x = pd.DataFrame(index=d.index); e = lambda n: c.ewm(span=n, adjust=False).mean()
    x["e20"], x["e50"], x["e200"] = e(20), e(50), e(200); pc = c.shift(); tr = np.maximum(h - l, np.maximum((h - pc).abs(), (l - pc).abs())); x["atr"] = tr.rolling(14).mean()
    x["ma"] = c.rolling(20).mean(); sd = c.rolling(20).std(ddof=0); x["up"] = x.ma + 2 * sd; x["lo"] = x.ma - 2 * sd; bw = 4 * sd / x.ma
    x["sq"] = (bw < bw.rolling(500, min_periods=200).quantile(0.2)).rolling(6).max().fillna(0).astype(bool)
    kin = ((x.up < x.e20 + 1.5 * x.atr) & (x.lo > x.e20 - 1.5 * x.atr)); x["ksq"] = kin.shift(1).rolling(6).max().fillna(0).astype(bool) & ~kin
    dl = c.diff(); u = dl.clip(lower=0).ewm(alpha=1 / 2, adjust=False).mean(); dn = (-dl.clip(upper=0)).ewm(alpha=1 / 2, adjust=False).mean(); x["r2"] = 100 - 100 / (1 + u / dn.replace(0, np.nan))
    upm = h.diff(); dnm = -l.diff(); w = lambda s: s.ewm(alpha=1 / 14, adjust=False).mean(); at = w(tr)
    pdi = 100 * w(pd.Series(np.where((upm > dnm) & (upm > 0), upm, 0.0), index=c.index)) / at; ndi = 100 * w(pd.Series(np.where((dnm > upm) & (dnm > 0), dnm, 0.0), index=c.index)) / at
    x["adx"] = w(100 * (pdi - ndi).abs() / (pdi + ndi).replace(0, np.nan))
    x["hh20"] = c >= c.rolling(20).max(); x["ll20"] = c <= c.rolling(20).min(); x["hh10"] = c >= c.rolling(10).max(); x["ll10"] = c <= c.rolling(10).min()
    k = 100 * (c - l.rolling(14).min()) / (h.rolling(14).max() - l.rolling(14).min()).replace(0, np.nan); x["k"] = k.rolling(3).mean()
    x["tu"] = x.e50 > x.e200; x["td"] = x.e50 < x.e200; x["cu"] = (x.e20 > x.e50) & (x.e20.shift() <= x.e50.shift()); x["cd"] = (x.e20 < x.e50) & (x.e20.shift() >= x.e50.shift()); x["c"] = c
    return x
def lines(x):
    c = x.c; f = lambda s: s.fillna(False).values; cu3 = x.cu.rolling(4).max().fillna(0).astype(bool); cd3 = x.cd.rolling(4).max().fillna(0).astype(bool)
    return {  # name: (long entry, short entry, long exit, short exit, stop ATR, max hours)
        "K0 trend alone (yardstick)": (f(x.tu & x.hh20 & ~x.hh20.shift().fillna(False)), f(x.td & x.ll20 & ~x.ll20.shift().fillna(False)), f(x.ll10), f(x.hh10), 2.0, 96),
        "K1 Bollinger pullback": (f(x.tu & (c < x.lo)), f(x.td & (c > x.up)), f(c >= x.ma), f(c <= x.ma), 2.0, 48),
        "K2 Bollinger squeeze breakout": (f(x.tu & x.sq & (c > x.up)), f(x.td & x.sq & (c < x.lo)), f(c < x.ma), f(c > x.ma), 1.5, 48),
        "K3 RSI dip": (f(x.tu & (x.r2 < 10)), f(x.td & (x.r2 > 90)), f(x.r2 > 70), f(x.r2 < 30), 2.0, 24),
        "K4 cross + ADX": (f(x.cu & (x.adx > 25) & (x.adx > x.adx.shift(3))), f(x.cd & (x.adx > 25) & (x.adx > x.adx.shift(3))), f(x.cd), f(x.cu), 2.0, 96),
        "K5 cross + Donchian": (f(cu3 & (x.e20 > x.e50) & x.hh20), f(cd3 & (x.e20 < x.e50) & x.ll20), f(x.ll10), f(x.hh10), 2.0, 96),
        "K6 Keltner squeeze": (f(x.tu & x.ksq & (c > x.ma)), f(x.td & x.ksq & (c < x.ma)), f(c < x.ma), f(c > x.ma), 1.5, 48),
        "K7 Stochastic": (f(x.tu & (x.k > 20) & (x.k.shift() <= 20)), f(x.td & (x.k < 80) & (x.k.shift() >= 80)), f(x.k > 80), f(x.k < 20), 2.0, 24)}
def sim(d, x, L, cost, mkt):
    el, es, xl, xs, stp, mx = L; O, H, Lo, C, a = d.open.values, d.high.values, d.low.values, d.close.values, x.atr.values; idx = d.index; n = len(C); out = []; i = 220
    while i < n - 2:
        s = 1 if el[i] else -1 if es[i] else 0
        if not s or not np.isfinite(a[i]) or a[i] <= 0: i += 1; continue
        e = O[i + 1]; st = e - s * stp * a[i]; ex = xl if s > 0 else xs; px = None; j = i + 1
        while j < n - 1:
            if (s > 0 and Lo[j] <= st) or (s < 0 and H[j] >= st): px = min(st, O[j]) if s > 0 else max(st, O[j]); break
            if ex[j] or j - i >= mx: px = O[j + 1]; j += 1; break
            j += 1
        if px is None: break
        days = pd.date_range(idx[i + 1].normalize(), idx[j].normalize(), freq="D"); nights = sum((3 if dd.dayofweek == 4 else 1) for dd in days if idx[i + 1] < dd + pd.Timedelta(hours=22) <= idx[j] and dd.dayofweek < 5)
        g = s * (px - e); pts = g - cost - nights * e * (0.00019 if s > 0 else 0.00005); out.append((idx[i + 1], mkt, s, pts / a[i], g / a[i], pts)); i = j
    return out
def per(t): return "U1" if t.year <= 2022 else "U2" if t < pd.Timestamp("2025-11-01", tz="UTC") else "LY"
if __name__ == "__main__":
    rows = []
    for k, (sym, cost) in MK.items():
        d = load(sym); x = ind(d)
        for nm, L in lines(x).items(): rows += [(nm,) + r for r in sim(d, x, L, cost, k)]
        print(k, "bars", len(d), d.index[0].date(), d.index[-1].date(), flush=True)
    T = pd.DataFrame(rows, columns=["line", "t", "mkt", "side", "R", "G", "pts"]); T["per"] = T.t.map(per); T.to_csv("runs/research/ema_combo.csv.gz", index=False); res = {}
    for nm, B in T.groupby("line", sort=False):
        s = B.groupby("per").R.sum(); res[nm] = s; mk = B.groupby("mkt").R.sum()
        print(f"\n{nm}: {len(B)} trades, won {(B.R>0).mean():.0%}, after costs {B.R.mean():+.3f} ATR a trade (before costs {B.G.mean():+.3f}), longs {B[B.side>0].R.mean():+.3f} shorts {B[B.side<0].R.mean():+.3f}")
        print("   " + " | ".join(f"{p}: n {int((B.per==p).sum())} {B[B.per==p].R.mean():+.3f}/trade sum {s.get(p,0):+.1f} (before costs {B[B.per==p].G.mean():+.3f})" for p in ("U1", "U2", "LY")))
        print("   by market " + ", ".join(f"{k} {v:+.1f}" for k, v in mk.items()) + " | by year " + str(B.R.groupby(B.t.dt.year).sum().round(1).to_dict()) + f" | all three periods positive: {all(s.get(p,0)>0 for p in ('U1','U2','LY'))}")
    cand = max((k for k in res if not k.startswith("K0")), key=lambda k: res[k].get("U1", -1e9)); s = res[cand]; mk = T[T.line == cand].groupby("mkt").R.sum()
    print(f"\nCANDIDATE (most after-cost ATR in 2020-22): {cand} | U1 {s.get('U1',0):+.1f} U2 {s.get('U2',0):+.1f} LY {s.get('LY',0):+.1f} | markets positive {int((mk>0).sum())}/4 | PASS: {all(s.get(p,0)>0 for p in ('U1','U2','LY')) and (mk>0).sum()>=3}")
