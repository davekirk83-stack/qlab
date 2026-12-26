"""Doc 462 part 1b - CORRECTION of ladder_fx.py, registered before the re-run. The first run (pooled +301% of budget, t 15) is VOID for two faults of mine,
both already known from doc 392 and repeated: (1) bid-only prices - 209 of the 301 points came from entries at 21:00-22:59 UTC, the daily rollover, where
the bid dips as spreads widen and a buy order 'fills' at a price no buyer could get; (2) these currency files are stored at 100 times the price, so the
spread I charged was 100 times too small.
THIS RUN: same single version (DEEP+ADX20+HOLD), same pairs, same PASS rule, but
 - both sides of the price: Dukascopy 1-minute BID (data_dukas) and ASK (data_dukas_ask), prices divided by 100 where the median is above 20;
 - a long ladder BUYS only when the ASK trades below its order (filled at the order or the ask open if lower) and SELLS at the BID (mid exit when the bid
   high reaches the mid line; stop and close-based exits at the bid); a short ladder is the mirror (sells at the bid, buys back at the ask);
 - bands, ATR, ADX and the regime flag are computed on the bid series (longs) / mirrored ask series (shorts);
 - on top of the Dukascopy spread, the amount by which IG's minimum spread exceeds Dukascopy's median spread for that pair is charged per round trip
   (IG minimums as before: EUR/USD 0.6, AUD/USD 0.6, EUR/GBP 0.9, USD/CHF 1.5, EUR/CHF 2.0, AUD/CAD 2.5, AUD/NZD 3.0, NZD/CAD 3.5, GBP/USD 1.2 pips).
PASS = pooled eight unseen pairs positive on A (to end 2022) AND B (2023 on) AND at least 5 of 8 positive. Results by entry hour are printed so a
rollover artefact would show."""
import sys, glob, numpy as np, pandas as pd
sys.path.insert(0, "src"); sys.path.insert(0, "src/research"); import paperbook6 as P
from ladder_improve import STOP; from ladder_improve2 import adx
PIP = 0.0001; MK = {"EURUSD": 0.6, "AUDUSD": 0.6, "EURGBP": 0.9, "USDCHF": 1.5, "EURCHF": 2.0, "AUDCAD": 2.5, "AUDNZD": 3.0, "NZDCAD": 3.5, "GBPUSD": 1.2}
def load(sym, folder):
    fs = sorted(set(glob.glob(f"{folder}/{sym}_*1m.csv.gz") + glob.glob(f"{folder}/{sym}_1m.csv.gz")))
    m = pd.concat([pd.read_csv(f, usecols=["ts", "open", "high", "low", "close"]) for f in fs]); m["ts"] = pd.to_datetime(m.ts, utc=True, format="mixed"); m = m.drop_duplicates("ts").set_index("ts").sort_index()
    if m.close.median() > 20: m = m / 100
    return m
def to15(m): return m.resample("15min", label="left", closed="left").agg({"open": "first", "high": "max", "low": "min", "close": "last"}).dropna()
def sim(s, b, extra):
    """s = series the position is SOLD on and indicators are built on (bid for longs); b = series it is BOUGHT on (ask for longs). Same index."""
    ema, lo_b, hi_b, a, allow = P.indicators(s); AX = adx(s); O, H, L, C = s.open.values, s.high.values, s.low.values, s.close.values; BO, BL = b.open.values, b.low.values
    idx = s.index; out = []; p = None; cool = None; h = extra / 2; bids = [(0.5, -0.25), (0.5, -0.55)]
    for i in range(900, len(C)):
        j = i - 1
        if not (np.isfinite(a[j]) and a[j] > 0): continue
        if p and p["u"] > 0 and ema[j] < H[i]:
            p["cash"] += p["u"] * (max(ema[j], O[i]) - h); out.append((p["o"], p["cash"], "mid")); p = None; cool = idx[i]; continue
        ok = allow[j] and AX[j] < 20
        if (ok or p) and allow[j] and (cool is None or idx[i] >= cool + pd.Timedelta(hours=P.COOLDOWN_H)):
            for k, (frac, off) in enumerate(bids):
                if (p and k in p["tried"]) or (p is None and not ok): continue
                price = lo_b[j] + off * a[j]
                if price > 0 and BL[i] < price:
                    fill = min(price, BO[i]) + h
                    if p is None: p = {"o": idx[i], "u": 0.0, "cash": 0.0, "tried": [], "i0": i, "spent": 0.0}
                    p["tried"].append(k); p["u"] += frac / fill; p["cash"] -= frac; p["spent"] += frac
        if p and p["u"] > 0:
            avg = p["spent"] / p["u"]; sl = avg * (1 - STOP)
            why = "stop" if L[i] <= sl else "break" if (C[i] < lo_b[i] - 1.5 * a[i] or C[i] > hi_b[i] + 1.5 * a[i]) else "cap" if i - p["i0"] >= P.CAP_BARS else None
            if why:
                px = (min(sl, O[i]) if why == "stop" else C[i]) - h; p["cash"] += p["u"] * px; out.append((p["o"], p["cash"], why)); p = None; cool = idx[i]
    return out
rows = []; out = []
for k, igsp in MK.items():
    bid = load(k, "data_dukas"); ask = load(k, "data_dukas_ask"); ix = bid.index.intersection(ask.index); bid, ask = to15(bid.loc[ix]), to15(ask.loc[ix]); ix = bid.index.intersection(ask.index); bid, ask = bid.loc[ix], ask.loc[ix]
    dsp = float((ask.close - bid.close).median()); extra = max(0.0, igsp * PIP - dsp); K = 2 * ask.high.max(); mir = lambda d: pd.DataFrame({"open": K - d.open, "high": K - d.low, "low": K - d.high, "close": K - d.close}, index=d.index)
    r = [(k, "L", t, x, w) for t, x, w in sim(bid, ask, extra)] + [(k, "S", t, x, w) for t, x, w in sim(mir(ask), mir(bid), extra)]; rows += r; T = pd.DataFrame(r, columns=["mkt", "side", "t", "r", "why"])
    s = f"  {k}: {ix[0].date()}..{ix[-1].date()} dukascopy spread {dsp/PIP:.2f} pips + {extra/PIP:.2f} for IG | n {len(T)} A {100*T[T.t < '2023'].r.sum():+6.1f}% B {100*T[T.t >= '2023'].r.sum():+6.1f}% won {(T.r > 0).mean():.0%} avg win {100*T.r[T.r > 0].mean():+.3f}% avg loss {100*T.r[T.r < 0].mean():+.3f}% L {100*T[T.side=='L'].r.sum():+.1f} S {100*T[T.side=='S'].r.sum():+.1f} by year {(100*T.r.groupby(T.t.dt.year).sum()).round(1).to_dict()}"
    out.append(s); print(s, flush=True)
T = pd.DataFrame(rows, columns=["mkt", "side", "t", "r", "why"]); T.to_csv("runs/research/ladder_fx2_trades.csv", index=False); U = T[T.mkt != "GBPUSD"]; a = U[U.t < "2023"].r.sum(); b = U[U.t >= "2023"].r.sum(); pos = sum(U[U.mkt == k].r.sum() > 0 for k in MK if k != "GBPUSD"); mon = U.r.groupby(U.t.dt.strftime("%Y-%m")).sum()
out.append(f"POOLED unseen: A {100*a:+.1f}% B {100*b:+.1f}% pairs positive {pos}/8 | n {len(U)} mean {100*U.r.mean():+.4f}% t {U.r.mean()/U.r.std()*len(U)**.5:+.2f} | months up {100*(mon>0).mean():.0f}% worst month {100*mon.min():+.1f}% | by year {(100*U.r.groupby(U.t.dt.year).sum()).round(1).to_dict()} | PASS {a > 0 and b > 0 and pos >= 5}")
hh = (100 * U.r.groupby(U.t.dt.hour).sum()).round(1); out.append("by entry hour UTC (sum %): " + str(hh.to_dict())); print("\n".join(out[-2:]))
open("runs/research/ladder_fx2_out.txt", "w").write(__doc__ + "\n" + "\n".join(out) + "\n")
