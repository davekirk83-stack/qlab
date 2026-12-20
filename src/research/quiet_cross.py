"""Doc 394 part 2 - range buy/sell on the ranging cross pairs, 4-hour bars. Standing task (DK 20 Dec): a working range buy/sell for quiet periods.
WHY THIS NEXT: part 1 (quiet_fx.py) showed the 15-minute quiet-hours range trade earns about nothing before costs (+0.04 to +0.09bp a trade) against an
IG spread of 1.5-3bp: the moves are the size of the spread. A range trade can only work where the move is many times the spread, so the bar must be
bigger and the market one that ranges. SEARCHED FIRST (standing rule): the pairs named everywhere for this are the low-volatility crosses AUD/CAD,
NZD/CAD, AUD/NZD, EUR/CHF, EUR/GBP (forex.in.rs; MQL5 "Grid Bollinger Bands" 4-hour test 2020-2026 on 28 pairs, which reports those five profitable and
EUR/USD, USD/JPY not). The published entry is: a 4-hour candle closes back INSIDE the Bollinger band after the one before closed OUTSIDE it; exit toward
the middle band. The vendor's version is a grid that adds to losers with no stop - not copied: one position per pair, with a stop. Vendor numbers are
not evidence; this is the test.
DATA: Dukascopy 1-minute bid and ask, 2012 - Dec 2026 (files at 100x divided by 100, checked by median price). 4-hour bars on New York time starting
18:00 (18-22, 22-02, 02-06, 06-10, 10-14, 14-18), built on the mid.
RULE D1 (fixed before the run): Bollinger 20, 2 standard deviations on 4-hour mid closes. BUY when a bar closes above the lower band and the bar before
closed below it; SELL SHORT on the mirror. Fill 15 minutes into the next 4-hour bar (never inside the rollover): buys at the IG ask, sells at the IG bid.
Exit: resting order at the 20-bar average (value from the bar before; fills only when the closing side trades to it), or stop 3 x ATR14 (4-hour) from
entry, or after 30 bars (5 days) at the bar's close. Inside a bar the stop is taken before the target. One position per pair. No adding.
RULE D1F: D1, entries only when ADX14 on 4-hour bars is below 25 (the market is in a quiet, non-trending state).
COST: IG spread each minute = max(FLOOR, 2 x Dukascopy spread), 5 x from 16:55 to 18:05 New York (calibrated in part 1 on IG's logged spreads).
FLOOR pips: AUDCAD 2.5, NZDCAD 4.0, AUDNZD 4.0, EURCHF 3.0, EURGBP 1.5. Overnight financing: 1.0% a year of face value for every night held
(IG's 0.8% admin charge plus a margin; the interest-rate part nets out across buys and sells), charged per 17:00 New York crossed.
PERIODS: P0 2012-2019 (never used by us for anything), P1 2020-2022, P2 2023-2026.
RESULT UNIT: percent of face value per trade, summed, one unit per trade.
PASS (to independent rebuild, then IG DEMO; nothing live; DK decides): pooled over the five pairs after all costs, positive in P0 AND P1 AND P2; at least
3 of 5 pairs positive overall; t-statistic of pooled monthly results above 2; and still positive pooled with the spread and financing cost x 1.5.
Two lines tested (D1, D1F). EUR/CHF includes the January 2015 unpeg - left in. Money first. Not final until independently rebuilt."""
import sys, glob, numpy as np, pandas as pd
PAIRS = {"AUDCAD": (0.92, 2.5), "NZDCAD": (0.87, 4.0), "AUDNZD": (1.08, 4.0), "EURCHF": (1.08, 3.0), "EURGBP": (0.85, 1.5)}
FIN = 0.01 / 365
def load(p, mult=1.0):
    ref, floor = PAIRS[p]; pip = 0.0001
    b = pd.concat([pd.read_csv(f) for f in sorted(glob.glob(f"data_dukas/{p}_20??_1m.csv.gz"))]); a = pd.concat([pd.read_csv(f) for f in sorted(glob.glob(f"data_dukas_ask/{p}_20??_1m.csv.gz"))])
    m = b.merge(a, on="ts", suffixes=("_b", "_a")); del a, b; m["ts"] = pd.to_datetime(m.ts, utc=True); m = m.drop_duplicates("ts").sort_values("ts").set_index("ts")
    sc = 100.0 if m.close_b.median() / ref > 10 else 1.0
    ny = m.index.tz_convert("America/New_York"); mins = ny.hour * 60 + ny.minute; roll = (mins >= 16 * 60 + 55) & (mins < 18 * 60 + 5)
    dsp = ((m.close_a - m.close_b) / sc).clip(lower=0).values; half = mult * np.maximum(floor * pip, np.where(roll, 5, 2) * dsp) / 2
    d = pd.DataFrame(index=m.index)
    for f in ("open", "high", "low", "close"):
        mid = (m[f + "_a"].values + m[f + "_b"].values) / 2 / sc; d["m" + f[0]] = mid; d["b" + f[0]] = mid - half; d["a" + f[0]] = mid + half
    # bar key: 4-hour blocks on New York clock from 18:00; minute offset inside the block
    sh = ny - pd.Timedelta(hours=18); d["blk"] = (sh.floor("D") + pd.to_timedelta((sh.hour // 4) * 4, unit="h")).tz_localize(None); d["off"] = (sh.hour % 4) * 60 + sh.minute
    d["nyday"] = sh.floor("D").tz_localize(None)
    return d
def bars(d):
    g = d.groupby("blk"); q = pd.DataFrame({"mo": g.mo.first(), "mh": g.mh.max(), "ml": g.ml.min(), "mc": g.mc.last(), "n": g.mo.size(), "t": d.index.to_series().groupby(d.blk).first(), "day": g.nyday.first()})
    late = d[d.off >= 15]; gl = late.groupby("blk")   # from 15 minutes in: entry price and the tradable extremes
    q["eask"] = gl.ao.first(); q["ebid"] = gl.bo.first(); q["bh"] = gl.bh.max(); q["bl"] = gl.bl.min(); q["ah"] = gl.ah.max(); q["al"] = gl.al.min(); q["bc"] = gl.bc.last(); q["ac"] = gl.ac.last()
    return q[q.n >= 60].dropna()
def adx(q, n=14):
    h, l, c = q.mh.values, q.ml.values, q.mc.values; pc = np.r_[c[0], c[:-1]]; up = np.r_[0, h[1:] - h[:-1]]; dn = np.r_[0, l[:-1] - l[1:]]
    pdm = np.where((up > dn) & (up > 0), up, 0.0); ndm = np.where((dn > up) & (dn > 0), dn, 0.0); tr = np.maximum(h - l, np.maximum(abs(h - pc), abs(l - pc)))
    e = lambda x: pd.Series(x).ewm(alpha=1 / n, adjust=False).mean().values
    atr = e(tr); pdi = 100 * e(pdm) / atr; ndi = 100 * e(ndm) / atr; dx = 100 * abs(pdi - ndi) / np.where(pdi + ndi == 0, 1, pdi + ndi); return e(dx), atr
def sim(q, filt=False):
    c = q.mc.values; ma = pd.Series(c).rolling(20).mean().values; sd = pd.Series(c).rolling(20).std(ddof=0).values; lo = ma - 2 * sd; hi = ma + 2 * sd; ax, atr = adx(q)
    out = []; pos = 0; n = len(q); day = q.day.values; t = q.t.values
    for i in range(40, n - 1):
        if pos:
            k = i  # manage on bar i (position opened on an earlier bar)
            adv = q.bl.values[k] if pos > 0 else q.ah.values[k]; fav = q.bh.values[k] if pos > 0 else q.al.values[k]; opn = q.ebid.values[k] if pos > 0 else q.eask.values[k]
            px = None
            if pos * (adv - st) <= 0: px = min(st, opn) if pos > 0 else max(st, opn); why = "stop"
            elif pos * (fav - ma[k - 1]) >= 0: px = max(ma[k - 1], opn) if pos > 0 else min(ma[k - 1], opn); why = "mid"
            elif k - i0 >= 30: px = q.bc.values[k] if pos > 0 else q.ac.values[k]; why = "time"
            if px is not None:
                nights = int((day[k] - d0) / np.timedelta64(1, "D")); out.append((t0, pos * (px - ep) / ep - FINM * nights, why, nights)); pos = 0
        if pos == 0 and np.isfinite(sd[i - 1]) and (not filt or ax[i] < 25):
            sig = 1 if (c[i] > lo[i] and c[i - 1] < lo[i - 1]) else -1 if (c[i] < hi[i] and c[i - 1] > hi[i - 1]) else 0
            if sig:
                pos = sig; ep = q.eask.values[i + 1] if sig > 0 else q.ebid.values[i + 1]; st = ep - sig * 3 * atr[i]; i0 = i + 1; d0 = day[i + 1]; t0 = pd.Timestamp(t[i + 1])
                # the entry bar itself is managed from the next loop turn (k = i+1), using its extremes from 15 minutes in
    return out
def per(t): return "P0" if t.year <= 2019 else "P1" if t.year <= 2022 else "P2"
if __name__ == "__main__":
    for mult in (1.0, 1.5, 0.0):
        FINM = FIN * mult; rows = []
        for p in PAIRS:
            q = bars(load(p, mult))
            for name, f in (("D1", False), ("D1F", True)): rows += [(name, p, t, r, w, nn) for t, r, w, nn in sim(q, f)]
            if mult == 1.0: print(p, "bars", len(q), str(q.t.iloc[0])[:10], str(q.t.iloc[-1])[:10], flush=True)
        T = pd.DataFrame(rows, columns=["test", "pair", "t", "r", "why", "nights"]); T["per"] = T.t.map(per)
        if mult == 1.0: T.to_csv("runs/research/quiet_cross.csv", index=False)
        print(f"\n=== cost x {mult} ===")
        for name in ("D1", "D1F"):
            U = T[T.test == name]; mo = U.groupby(U.t.dt.to_period("M")).r.sum(); ts = mo.mean() / mo.std() * np.sqrt(len(mo)); eq = U.sort_values("t").r.cumsum(); dd = (eq - eq.cummax()).min(); s = U.groupby("per").r.sum()
            print(f"{name}: n {len(U)} total {100*U.r.sum():+.1f}% mean {1e4*U.r.mean():+.1f}bp won {(U.r>0).mean():.0%} avg nights {U.nights.mean():.1f} | " + " ".join(f"{k} {100*v:+.1f}%" for k, v in s.items()) + f" | monthly t {ts:+.2f} worst stretch {100*dd:+.1f}% | pairs positive {sum(U[U.pair==k].r.sum()>0 for k in PAIRS)}/5")
            for k in PAIRS:
                x = U[U.pair == k]; print(f"   {k} n {len(x):4d} total {100*x.r.sum():+6.1f}% " + " ".join(f"{a} {100*v:+.1f}%" for a, v in x.groupby('per').r.sum().items()) + " | exits " + str((100 * x.groupby('why').r.sum()).round(1).to_dict()) + " | worst trade %.1f%%" % (100 * x.r.min()))
            if mult == 1.0: print("   by year", (100 * U.groupby(U.t.dt.year).r.sum()).round(1).to_dict()); res = (all(s.get(k, 0) > 0 for k in ("P0", "P1", "P2")), sum(U[U.pair == k].r.sum() > 0 for k in PAIRS) >= 3, ts > 2); print("   pass parts (periods, pairs, t):", res)
            if mult == 1.5: print("   positive at cost x1.5:", U.r.sum() > 0)
