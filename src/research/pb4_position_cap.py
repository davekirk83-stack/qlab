"""Paper book 4 (death-cross short v1, doc 82): does a CAP ON SIMULTANEOUS SHORTS cut the correlated-squeeze losses?
Raised by the weekly reviews of 26 Dec (12 alt shorts stopped on one 22 Dec bar, -£198) and 2 Jan 2027 (about 25 alt shorts stopped 28-31 Dec,
-£142). Two bad weeks are a hypothesis, tested here on the longest history this container can get.
RULES FIXED BEFORE THE RUN (committed before any output exists):
 Data: Coinbase public 1-hour candles, 2021-01-01 to 2026-12-31, the book's 25 alts (data_1h_coinbase/, fetched 2 Jan 2027), resampled to
   4-hour bars exactly as paperbook4.bars4h (label left, closed left). 4h OHLC from 1h bars equals 4h OHLC from 15m bars.
 Signal, exit, costs: imported unchanged from src/paperbook4.py (indicators(), manage(): EMA20/50 anticipated death cross, 3-ATR trail from the
   lowest low, 180-bar cap, 4.5bp each side). One position per coin.
 Portfolio: every position gets equity/20 of margin at 3x (15% of equity in notional, fixed at the equity when it opens); P&L compounds.
   Signals on the same 4h bar are taken in alphabetical order. A signal is skipped when the open-position count is at the cap.
 Variants: CAP 20 (the registered book, baseline), CAP 10, CAP 5; and CLUSTER: cap 20 but no new short if 3 or more were opened in the
   previous 6 bars (24h).
 Periods: 2021-23 and 2024-26 halves. Metrics: total return, mean return per taken trade, worst calendar month, max drawdown, return / max DD.
 PASS (candidate for the book's next registered version; this book is paper only and its v1 run is not changed): return / max DD higher AND
   worst month no worse in BOTH halves, and total return over the whole period not lower by more than a quarter."""
import sys, glob, os
sys.path.insert(0, "/home/claude/qlab/src")
import numpy as np, pandas as pd
import paperbook4 as P
DATA = "/home/claude/qlab/data_1h_coinbase"
SLOTS, LEV = 20, 3.0
def load():
    out = {}
    for f in sorted(glob.glob(f"{DATA}/*.csv.gz")):
        s = os.path.basename(f)[:-7]
        d = pd.read_csv(f, index_col=0); d.index = pd.to_datetime(d.index, utc=True)
        d4 = d.resample("4h", label="left", closed="left").agg({"open": "first", "high": "max", "low": "min", "close": "last", "volume": "sum"}).dropna()
        if len(d4) < 80: continue
        C, H, L, a, sig = P.indicators(d4); out[s] = (C, H, L, a, sig, d4.index)
    return out
def run(data, cap=20, cluster=None):
    ev = []   # (time, sym, i) signal events
    for s, (C, H, L, a, sig, idx) in data.items():
        for i in np.flatnonzero(sig): ev.append((idx[i], s, i))
    ev.sort()
    allt = sorted(set(t for s in data for t in data[s][5]))
    pos = {}; eq = 1.0; curve = []; trades = []; opened_at = []; ei = 0
    tix = {s: {t: k for k, t in enumerate(data[s][5])} for s in data}
    for t in allt:
        # 1. manage open positions on this bar
        for s in list(pos):
            k = tix[s].get(t)
            if k is None or k <= pos[s]["i0"]: continue
            C, H, L, a, sig, idx = data[s]
            row = P.manage(pos[s], H, L, C, k, idx)
            if row:
                pnl = pos[s]["notional"] * row[3]; eq += pnl; trades.append((t, s, row[3], pnl)); del pos[s]
        # 2. entries at the close of this bar
        while ei < len(ev) and ev[ei][0] <= t:
            tt, s, i = ev[ei]; ei += 1
            if tt != t or s in pos: continue
            if len(pos) >= cap: continue
            if cluster is not None and sum(1 for x in opened_at if t - pd.Timedelta(hours=24) < x < t) >= cluster: continue
            C, H, L, a, sig, idx = data[s]
            pos[s] = {"sym": s, "entry": float(C[i]), "best": float(C[i]), "atr": float(a[i]), "bars": 0, "opened": str(t), "shadow": 0, "i0": i,
                      "notional": eq / SLOTS * LEV}
            opened_at.append(t)
        curve.append((t, eq + 0.0))
    cv = pd.Series(dict(curve)); tr = pd.DataFrame(trades, columns=["t", "sym", "ret", "pnl"])
    return cv, tr
def stats(cv, tr, a, b):
    c = cv[(cv.index >= a) & (cv.index < b)]
    if len(c) < 2: return None
    c = c / c.iloc[0]; dd = (c / c.cummax() - 1).min(); mon = c.resample("ME").last().pct_change().fillna(c.resample("ME").last().iloc[0] - 1)
    x = tr[(tr.t >= a) & (tr.t < b)]
    tot = c.iloc[-1] - 1
    return dict(n=len(x), tot=tot, per=x.ret.mean(), worst=mon.min(), dd=dd, rdd=tot / -dd if dd < 0 else np.nan)
if __name__ == "__main__":
    data = load(); print("coins", len(data), {s: str(v[5][0].date()) for s, v in data.items()})
    PER = {"2021-23": ("2021", "2024"), "2024-26": ("2024", "2027"), "all": ("2021", "2027")}
    res = {}; lines = []
    cv, tr = run(data, cap=10**6)   # CALIBRATION: every signal taken; finding 148 / doc 80 reported +1.09% an episode, t 5.3 (27 coins, 4h bars)
    lines.append(f"CALIBRATION every signal: n {len(tr)} mean {tr.ret.mean():+.2%} an episode, t {tr.ret.mean()/tr.ret.std()*len(tr)**.5:.1f}")
    for lab, kw in (("CAP 20 (registered)", dict(cap=20)), ("CAP 10", dict(cap=10)), ("CAP 5", dict(cap=5)), ("CLUSTER 3 in 24h", dict(cap=20, cluster=3))):
        cv, tr = run(data, **kw); res[lab] = {p: stats(cv, tr, *ab) for p, ab in PER.items()}
        lines.append(lab + "  " + " | ".join(f"{p}: n {r['n']} tot {r['tot']:+.1%} per {r['per']:+.2%} worst mo {r['worst']:+.1%} maxDD {r['dd']:+.1%} ret/DD {r['rdd']:.2f}" for p, r in res[lab].items()))
    b = res["CAP 20 (registered)"]
    for lab, r in res.items():
        if lab.startswith("CAP 20"): continue
        ok = all(r[p]["rdd"] > b[p]["rdd"] and r[p]["worst"] >= b[p]["worst"] for p in ("2021-23", "2024-26")) and r["all"]["tot"] >= 0.75 * b["all"]["tot"]
        lines.append(f"{lab}: {'PASS' if ok else 'no'}")
    txt = __doc__ + "\n\n" + "\n".join(lines) + "\n"; open("/home/claude/qlab/runs/research/pb4_position_cap.txt", "w").write(txt); print("\n".join(lines))
