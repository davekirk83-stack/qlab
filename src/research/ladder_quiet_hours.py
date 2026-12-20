"""Doc 392 - range ladder in the quiet hours only. DK 20 Dec 05:21 (Barbados), on doc 391: "They can be, but you haven't managed it yet".
WHERE IT CAME FROM (found by looking, so a hypothesis): split by the hour an episode opened, doc 391's 19,600 honest ladder episodes lose at the busy
times (US open, London morning, Asia on the indices) and make a little in the dead hours after the US close: episodes opened 21:00-24:00 UTC were
positive in both 2020-22 and 2023-26 on FTSE, GBP/USD and US Tech 100, about flat on US 500, mixed on USD/JPY. Plain reason it could be real: a
mean-reverting ladder needs nothing to happen; after the US close there is no scheduled news and little flow, and that is true every day.
FIXED BEFORE THE RUN (this file committed first).
RULE: doc 391's BASE ladder unchanged (EMA20 +/- 2 ATR14 band on 15-minute bars, four rungs, exit at the mid, stop, break, 48-bar cap, regime exit,
6-hour cool-off, both sides), except that a NEW episode may only start (first rung fill) on a bar that begins 21:00-23:45 UTC. Later rungs and exits
happen whenever they happen.
COST: the wider out-of-hours IG spread on every rung, half on entry and half on exit: US Tech 100 2.2, US 500 0.7, FTSE 4.0, GBP/USD 1.8 pips,
USD/JPY 1.8 pips, Wall Street 5.3, Germany 40 5.5, gold 0.44, EUR/USD 1.5 pips, AUD/USD 1.5 pips. Overnight financing on positions held through
22:00 UTC is NOT included (episodes last hours; the indices' financing for one night is about 1.9bp of the money in the ladder) - reported as a
sensitivity by subtracting 1.9bp x the share of the budget filled from every index episode that spans 22:00.
FOUND-ON markets (shown, not counted): US Tech 100, US 500, FTSE, GBP/USD, USD/JPY.
UNSEEN markets (the test): Wall Street, Germany 40, gold, EUR/USD, AUD/USD.
PERIODS A 2020-2022, B 2023-Nov 2026.
PASS (a quiet-hours ladder is built on the DEMO in place of the all-hours one; nothing live): on the UNSEEN markets pooled, positive after cost in
A AND in B, AND at least 3 of the 5 unseen markets positive over the whole period, AND still positive pooled after the financing sensitivity.
Money first. Not final until independently rebuilt."""
import sys, numpy as np, pandas as pd
sys.path.insert(0, "src"); sys.path.insert(0, "src/research"); import paperbook6 as P, ladder_improve as LI
STOP = LI.STOP
MK = {"NQ": ("USATECHIDXUSD", 2.2, 1), "US500": ("USA500IDXUSD", 0.7, 1), "FTSE": ("GBRIDXGBP", 4.0, 1), "GBPUSD": ("GBPUSD", 0.00018, 0), "USDJPY": ("USDJPY", 0.018, 0),
      "WALLST": ("USA30IDXUSD", 5.3, 1), "DAX": ("DEUIDXEUR", 5.5, 1), "GOLD": ("XAUUSD", 0.44, 1), "EURUSD": ("EURUSD", 0.00015, 0), "AUDUSD": ("AUDUSD", 0.00015, 0)}
UNSEEN = ["WALLST", "DAX", "GOLD", "EURUSD", "AUDUSD"]
def sim(d, sp, h0=21, h1=24):
    ema, lo_b, hi_b, a, allow = P.indicators(d); O, H, L, C = d.open.values, d.high.values, d.low.values, d.close.values; idx = d.index; hr = idx.hour
    out = []; p = None; cool = None; h = sp / 2
    for i in range(900, len(C)):
        j = i - 1
        if not (np.isfinite(a[j]) and a[j] > 0): continue
        if p and p["u"] > 0 and ema[j] < H[i]:
            p["cash"] += p["u"] * (max(ema[j], O[i]) - h); out.append((p["o"], p["cash"], "mid", p["spent"], idx[i])); p = None; cool = idx[i]; continue
        if allow[j] and (cool is None or idx[i] >= cool + pd.Timedelta(hours=P.COOLDOWN_H)):
            for k, (frac, off) in enumerate(P.BID):
                if (p and k in p["tried"]) or (p is None and not (h0 <= hr[i] < h1)): continue
                price = lo_b[j] + off * a[j]
                if price > 0 and L[i] < price:
                    fill = min(price, O[i]) + h
                    if p is None: p = {"o": idx[i], "u": 0.0, "cash": 0.0, "tried": [], "i0": i, "spent": 0.0}
                    p["tried"].append(k); p["u"] += frac / fill; p["cash"] -= frac; p["spent"] += frac
        if p and p["u"] > 0:
            avg = p["spent"] / p["u"]
            why = ("stop" if L[i] <= avg * (1 - STOP) else "break" if (C[i] < lo_b[i] - 1.5 * a[i] or C[i] > hi_b[i] + 1.5 * a[i]) else "cap" if i - p["i0"] >= P.CAP_BARS else "regime" if not allow[i] else None)
            if why:
                px = (min(avg * (1 - STOP), O[i]) if why == "stop" else C[i]) - h; p["cash"] += p["u"] * px; out.append((p["o"], p["cash"], why, p["spent"], idx[i])); p = None; cool = idx[i]
    return out
if __name__ == "__main__":
    rows = []
    for k, (sym, sp, isidx) in MK.items():
        d = LI.load(sym); K = 2 * d.high.max(); m = pd.DataFrame({"open": K - d.open, "high": K - d.low, "low": K - d.high, "close": K - d.close}, index=d.index)
        for side, x in (("L", d), ("S", m)):
            for t, r, why, spent, tx in sim(x, sp):
                spans = (t.normalize() + pd.Timedelta(hours=22) > t and t.normalize() + pd.Timedelta(hours=22) <= tx) or (tx.normalize() > t.normalize())
                rows.append((k, side, t, r, why, r - (0.00019 * spent if (isidx and spans and side == "L") else 0.0)))
        print(k, "done", flush=True)
    T = pd.DataFrame(rows, columns=["mkt", "side", "t", "r", "why", "r_fin"]); T.to_csv("runs/research/ladder_quiet_hours.csv", index=False)
    for grp, ms in (("FOUND-ON", [k for k in MK if k not in UNSEEN]), ("UNSEEN", UNSEEN)):
        X = T[T.mkt.isin(ms)]; A = X[X.t < "2023-01-01"]; B = X[X.t >= "2023-01-01"]
        print(f"\n{grp}: A 2020-22 n {len(A)} sum {100*A.r.sum():+.1f}% mean {100*A.r.mean():+.4f}% won {(A.r > 0).mean():.0%} | B 2023-26 n {len(B)} sum {100*B.r.sum():+.1f}% mean {100*B.r.mean():+.4f}% won {(B.r > 0).mean():.0%} | with financing {100*X.r_fin.sum():+.1f}% (without {100*X.r.sum():+.1f}%)")
        for k in ms:
            x = X[X.mkt == k]; print(f"   {k:7s} n {len(x):4d} A {100*x[x.t < '2023-01-01'].r.sum():+6.1f}% B {100*x[x.t >= '2023-01-01'].r.sum():+6.1f}% | L {100*x[x.side == 'L'].r.sum():+.1f}% S {100*x[x.side == 'S'].r.sum():+.1f}% | by year {(100*x.r.groupby(x.t.dt.year).sum()).round(1).to_dict()} | exits {(100*x.groupby('why').r.sum()).round(1).to_dict()}")
    U = T[T.mkt.isin(UNSEEN)]; a = U[U.t < "2023-01-01"].r.sum(); b = U[U.t >= "2023-01-01"].r.sum(); mk = sum(U[U.mkt == k].r.sum() > 0 for k in UNSEEN)
    print(f"\nUNSEEN: A {100*a:+.1f}%, B {100*b:+.1f}%, markets positive {mk}/5, with financing {100*U.r_fin.sum():+.1f}%\nPASS: {a > 0 and b > 0 and mk >= 3 and U.r_fin.sum() > 0}")
