"""Doc 391 part 2 - the range ladder, honestly priced, on the long history with five fixed changes. DK 20 Dec: "I feel like you could definitely improve
EMA cross and range ladder if you tried".
WHAT THE DEMO FILLS SAY (69 trades since 26 Oct): every exit type together is positive except the "regime" exit (12 trades, -GBP 46.61); longs lost and
shorts won in a falling market (US Tech 100 shorts +48.85, US 500 longs -20.74). So the candidates are: only ladder WITH the larger trend, and do not
exit on the regime flag.
FIXED BEFORE THE RUN (this file committed first).
LADDER = the IG range engine's rule as tested honestly in doc 194 (resting orders priced from the LAST CLOSED 15-minute bar): EMA20 +/- 2 ATR14 band;
allowed while "containment" (share of the last 50 closes inside the band) is above its own expanding median; four buy rungs at the lower band +0.30,
+0.05, -0.25, -0.55 ATR with 15/25/30/30% of the budget; one exit at the mid EMA; stop MARGIN_STOP/LEV below the average entry; exit on a close 1.5 ATR
outside the band, after 48 bars, or when the regime flag goes off; 6-hour cool-off. Shorts by the mirror (K - price), as in doc 194.
DATA: Dukascopy 1-minute, resampled to 15-minute, Jan 2020 - Nov 2026: US Tech 100, US 500, FTSE 100, GBP/USD, USD/JPY (the five the demo trades).
COST: IG spread per round trip (2.2 / 0.7 / 1.5 points; 1.2 pips; 1.2 pips), half on each fill and half on the exit, on every rung.
VARIANTS: BASE;  TREND = a side is only laddered with the larger trend (buy ladders only while the last closed bar is above its 800-bar EMA, about
200 hours; sell ladders only below);  COUNTER = the opposite (shown for contrast);  HOLD = no regime exit;  TWO = first two rungs only;  TREND+HOLD.
Result = sum of episode results as a fraction of one ladder budget. PERIOD A 2020-2022, PERIOD B 2023-Nov 2026.
The ONE variant with the largest pooled sum on A is the candidate. PASS (becomes the demo ladder's rule; nothing live - DK took the ladders off live on
9 Nov): pooled result after cost positive on A AND on B, AND positive over the whole period in at least 3 of the 5 markets. Money first. Not final
until independently rebuilt."""
import sys, glob, numpy as np, pandas as pd
sys.path.insert(0, "src"); import paperbook6 as P
STOP = P.MARGIN_STOP / P.LEV
MK = {"NQ": ("USATECHIDXUSD", 2.2), "US500": ("USA500IDXUSD", 0.7), "FTSE": ("GBRIDXGBP", 1.5), "GBPUSD": ("GBPUSD", 0.00012), "USDJPY": ("USDJPY", 0.012)}
def load(sym):
    fs = sorted(set(glob.glob(f"data_dukas/{sym}_*1m.csv.gz") + glob.glob(f"data_dukas/{sym}_1m.csv.gz")))
    m = pd.concat([pd.read_csv(f, usecols=["ts", "open", "high", "low", "close"], parse_dates=["ts"]) for f in fs]).drop_duplicates("ts").set_index("ts").sort_index()
    m.index = pd.to_datetime(m.index, utc=True); return m.resample("15min", label="left", closed="left").agg({"open": "first", "high": "max", "low": "min", "close": "last"}).dropna()
def sim(d, sp, trend=0, hold=False, rungs=4):
    """Long ladder on d. trend: +1 only above the 800-bar EMA, -1 only below, 0 any. Returns [(open time, result fraction, why)]."""
    ema, lo_b, hi_b, a, allow = P.indicators(d); O, H, L, C = d.open.values, d.high.values, d.low.values, d.close.values; idx = d.index
    big = pd.Series(C).ewm(span=800, adjust=False).mean().values; out = []; p = None; cool = None; h = sp / 2
    for i in range(900, len(C)):
        j = i - 1
        if not (np.isfinite(a[j]) and a[j] > 0): continue
        if p and p["u"] > 0 and ema[j] < H[i]:
            p["cash"] += p["u"] * (max(ema[j], O[i]) - h); out.append((p["o"], p["cash"], "mid")); p = None; cool = idx[i]; continue
        ok = allow[j] and (trend == 0 or (trend == 1 and C[j] > big[j]) or (trend == -1 and C[j] < big[j]))
        if (ok or p) and allow[j] and (cool is None or idx[i] >= cool + pd.Timedelta(hours=P.COOLDOWN_H)):
            for k, (frac, off) in enumerate(P.BID[:rungs]):
                if (p and k in p["tried"]) or (p is None and not ok): continue
                price = lo_b[j] + off * a[j]
                if price > 0 and L[i] < price:
                    fill = min(price, O[i]) + h
                    if p is None: p = {"o": idx[i], "u": 0.0, "cash": 0.0, "tried": [], "i0": i, "spent": 0.0}
                    p["tried"].append(k); p["u"] += frac / fill; p["cash"] -= frac; p["spent"] += frac
        if p and p["u"] > 0:
            avg = p["spent"] / p["u"]
            why = ("stop" if L[i] <= avg * (1 - STOP) else "break" if (C[i] < lo_b[i] - 1.5 * a[i] or C[i] > hi_b[i] + 1.5 * a[i])
                   else "cap" if i - p["i0"] >= P.CAP_BARS else "regime" if (not allow[i] and not hold) else None)
            if why:
                px = (min(avg * (1 - STOP), O[i]) if why == "stop" else C[i]) - h; p["cash"] += p["u"] * px; out.append((p["o"], p["cash"], why)); p = None; cool = idx[i]
    return out
VAR = {"BASE": {}, "TREND": dict(trend=1), "COUNTER": dict(trend=-1), "HOLD": dict(hold=True), "TWO": dict(rungs=2), "TREND+HOLD": dict(trend=1, hold=True)}
if __name__ == "__main__":
    D = {}
    for k, (sym, sp) in MK.items():
        d = load(sym); K = 2 * d.high.max(); m = pd.DataFrame({"open": K - d.open, "high": K - d.low, "low": K - d.high, "close": K - d.close}, index=d.index); D[k] = (d, m); print(f"{k}: {d.index[0].date()} to {d.index[-1].date()}, {len(d)} bars; stop {STOP:.2%} of the average entry")
    R = {}
    for v, kw in VAR.items():
        rows = []
        for k, (d, m) in D.items():
            for side, x in (("L", d), ("S", m)):
                rows += [(k, side, t, r, why) for t, r, why in sim(x, MK[k][1], **kw)]
        T = pd.DataFrame(rows, columns=["mkt", "side", "t", "r", "why"]); R[v] = T; T.to_csv(f"runs/research/ladder_improve_{v.replace('+', '_')}.csv", index=False)
        A = T[T.t < "2023-01-01"]; B = T[T.t >= "2023-01-01"]
        print(f"{v:10s} | A 2020-22: n {len(A):5d} sum {100*A.r.sum():+7.1f}% mean {100*A.r.mean():+.3f}% won {(A.r > 0).mean():.0%} | B 2023-26: n {len(B):5d} sum {100*B.r.sum():+7.1f}% mean {100*B.r.mean():+.3f}% won {(B.r > 0).mean():.0%} | by market "
              + ", ".join(f"{k} {100*T[T.mkt == k].r.sum():+.0f}%" for k in MK) + f" | L {100*T[T.side == 'L'].r.sum():+.0f}% S {100*T[T.side == 'S'].r.sum():+.0f}% | by year {(100*T.r.groupby(T.t.dt.year).sum()).round(0).astype(int).to_dict()} | by exit {(100*T.groupby('why').r.sum()).round(0).astype(int).to_dict()}")
    cand = max(VAR, key=lambda v: R[v][R[v].t < "2023-01-01"].r.sum()); T = R[cand]; a = T[T.t < "2023-01-01"].r.sum(); b = T[T.t >= "2023-01-01"].r.sum(); mk = sum(T[T.mkt == k].r.sum() > 0 for k in MK)
    print(f"\nCANDIDATE (largest sum on A): {cand}: A {100*a:+.1f}%, B {100*b:+.1f}%, markets positive {mk}/5\nPASS: {a > 0 and b > 0 and mk >= 3}")
