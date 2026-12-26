"""Doc 461 part 2 - range ladder, second improvement round (DK 26 Dec: "Find ways to improve these"; "Search online for ideas about execution").
Doc 391 showed the ladder wins about 70% of the time and still loses roughly its costs: the average loss is over twice the average win.
Ideas taken from published practice (Weissman, Mechanical Trading Systems: Bollinger mean reversion with an ADX filter for a non-trending market;
practitioner breakout/reversion scripts: reject setups in trends, cap risk per trade, deeper entries only). FIXED BEFORE THE RUN:
  BASE     as doc 391 (reference; must reproduce A -43.3% / B -52.3%)
  ADX20    new ladders only while ADX(14) on 15-minute bars at the last closed bar is below 20
  ADX15    same, below 15
  DEEP     only the two deepest rungs (lower band -0.25 and -0.55 ATR), budget split 50/50
  DEEP+ADX20
  DEEP+ADX20+HOLD   (no regime exit)
  TIGHT+ADX20       stop at 1.5 ATR below the average entry instead of 5% (caps the loss near the size of a win)
Same data, costs, periods and PASS rule as doc 391: the variant with the largest pooled sum on A (2020-22) is the candidate; PASS = pooled result after
cost positive on A AND on B (2023-Nov 2026) AND positive in at least 3 of 5 markets. Also reported: average win, average loss, win rate."""
import sys, numpy as np, pandas as pd
sys.path.insert(0, "src"); sys.path.insert(0, "src/research"); import paperbook6 as P
from ladder_improve import load, MK, STOP
def adx(d, n=14):
    h, l, c = d.high, d.low, d.close; up = h.diff(); dn = -l.diff(); pdm = np.where((up > dn) & (up > 0), up, 0.0); mdm = np.where((dn > up) & (dn > 0), dn, 0.0)
    tr = pd.concat([h - l, (h - c.shift()).abs(), (l - c.shift()).abs()], axis=1).max(axis=1); a = tr.ewm(alpha=1 / n, adjust=False).mean()
    pdi = 100 * pd.Series(pdm, index=d.index).ewm(alpha=1 / n, adjust=False).mean() / a; mdi = 100 * pd.Series(mdm, index=d.index).ewm(alpha=1 / n, adjust=False).mean() / a
    return (100 * (pdi - mdi).abs() / (pdi + mdi)).ewm(alpha=1 / n, adjust=False).mean().values
def sim(d, sp, adxmax=None, deep=False, hold=False, tight=None):
    ema, lo_b, hi_b, a, allow = P.indicators(d); O, H, L, C = d.open.values, d.high.values, d.low.values, d.close.values; idx = d.index; AX = adx(d); out = []; p = None; cool = None; h = sp / 2
    bids = [(0.5, -0.25), (0.5, -0.55)] if deep else list(P.BID)
    for i in range(900, len(C)):
        j = i - 1
        if not (np.isfinite(a[j]) and a[j] > 0): continue
        if p and p["u"] > 0 and ema[j] < H[i]:
            p["cash"] += p["u"] * (max(ema[j], O[i]) - h); out.append((p["o"], p["cash"], "mid")); p = None; cool = idx[i]; continue
        ok = allow[j] and (adxmax is None or AX[j] < adxmax)
        if (ok or p) and allow[j] and (cool is None or idx[i] >= cool + pd.Timedelta(hours=P.COOLDOWN_H)):
            for k, (frac, off) in enumerate(bids):
                if (p and k in p["tried"]) or (p is None and not ok): continue
                price = lo_b[j] + off * a[j]
                if price > 0 and L[i] < price:
                    fill = min(price, O[i]) + h
                    if p is None: p = {"o": idx[i], "u": 0.0, "cash": 0.0, "tried": [], "i0": i, "spent": 0.0, "atr": a[j]}
                    p["tried"].append(k); p["u"] += frac / fill; p["cash"] -= frac; p["spent"] += frac
        if p and p["u"] > 0:
            avg = p["spent"] / p["u"]; sl = avg - tight * p["atr"] if tight else avg * (1 - STOP)
            why = ("stop" if L[i] <= sl else "break" if (C[i] < lo_b[i] - 1.5 * a[i] or C[i] > hi_b[i] + 1.5 * a[i]) else "cap" if i - p["i0"] >= P.CAP_BARS else "regime" if (not allow[i] and not hold) else None)
            if why:
                px = (min(sl, O[i]) if why == "stop" else C[i]) - h; p["cash"] += p["u"] * px; out.append((p["o"], p["cash"], why)); p = None; cool = idx[i]
    return out
VAR = {"BASE": {}, "ADX20": dict(adxmax=20), "ADX15": dict(adxmax=15), "DEEP": dict(deep=True), "DEEP+ADX20": dict(deep=True, adxmax=20), "DEEP+ADX20+HOLD": dict(deep=True, adxmax=20, hold=True), "TIGHT+ADX20": dict(adxmax=20, tight=1.5)}
if __name__ == "__main__":
    D = {}; out = []
    for k, (sym, sp) in MK.items():
        d = load(sym); K = 2 * d.high.max(); D[k] = (d, pd.DataFrame({"open": K - d.open, "high": K - d.low, "low": K - d.high, "close": K - d.close}, index=d.index))
    R = {}
    for v, kw in VAR.items():
        rows = []
        for k, (d, m) in D.items():
            for side, x in (("L", d), ("S", m)): rows += [(k, side, t, r, why) for t, r, why in sim(x, MK[k][1], **kw)]
        T = pd.DataFrame(rows, columns=["mkt", "side", "t", "r", "why"]); R[v] = T; A = T[T.t < "2023-01-01"]; B = T[T.t >= "2023-01-01"]
        s = (f"{v:16s} | A n {len(A):5d} sum {100*A.r.sum():+7.1f}% | B n {len(B):5d} sum {100*B.r.sum():+7.1f}% | mean {100*T.r.mean():+.4f}% won {(T.r > 0).mean():.0%} avg win {100*T.r[T.r > 0].mean():+.3f}% avg loss {100*T.r[T.r < 0].mean():+.3f}% | "
             + ", ".join(f"{k} {100*T[T.mkt == k].r.sum():+.0f}%" for k in MK) + f" | by year {(100*T.r.groupby(T.t.dt.year).sum()).round(0).astype(int).to_dict()} | by exit {(100*T.groupby('why').r.sum()).round(0).astype(int).to_dict()}")
        out.append(s); print(s, flush=True)
    cand = max(VAR, key=lambda v: R[v][R[v].t < "2023-01-01"].r.sum()); T = R[cand]; a = T[T.t < "2023-01-01"].r.sum(); b = T[T.t >= "2023-01-01"].r.sum(); mk = sum(T[T.mkt == k].r.sum() > 0 for k in MK)
    out.append(f"\nCANDIDATE (largest sum on A): {cand}: A {100*a:+.1f}%, B {100*b:+.1f}%, markets positive {mk}/5  PASS: {a > 0 and b > 0 and mk >= 3}")
    open("runs/research/ladder_improve2_out.txt", "w").write(__doc__ + "\n" + "\n".join(out) + "\n"); print(out[-1])
