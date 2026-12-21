"""Doc 394 part 3 - the 4-hour cross-pair range trade (quiet_cross.py, rules unchanged) re-costed on IG's MEASURED spreads. Registered before the run.
MEASURED (runs/ig_scan/quotes_2026-12-21.csv, IG demo, 00:23-05:49 UTC Mon 21 Dec, 32 readings each, markets open): AUD/CAD 1.5 pips, NZD/CAD 3.5, AUD/NZD 2.5,
EUR/CHF 2.0, EUR/GBP 0.9 - flat through the Asian session (first hour after the open a little wider: AUD/CAD 2.8, EUR/CHF 2.5, EUR/GBP 1.2). The model used in
quiet_cross.py (2 x Dukascopy, with floors) charged about 4, 4+, 4, 3+, 1.6: too much on four of five. One night's readings; the scan keeps running.
NOT YET MEASURED: IG's spread in the 17:00 New York rollover (the scheduled scan started three hours late and missed it). So the rollover is run three ways
and NO final verdict is given until it is measured: R1 = no widening (best case), R3 = 3 x the normal spread, R10 = 10 x. Window 16:55-18:05 New York as before.
Everything else as registered in quiet_cross.py: same entries, exits, stops, 1% a year financing per night, periods P0 2012-19, P1 2020-22, P2 2023-26.
PASS MARKS unchanged (pooled five pairs: positive in all three periods, 3 of 5 pairs positive, monthly t above 2, positive at cost x 1.5), to be read on the
rollover setting closest to what IG is measured to quote. Per-pair results are shown because the minimum stake differs by pair (EUR/GBP 0.04 a point; the
other four 1.0 a point on the demo account, which the pot cannot carry at 2% risk) - a pair-level pass is weaker evidence than a pooled one and is said so."""
import sys, glob, numpy as np, pandas as pd
sys.path.insert(0, "src/research"); import quiet_cross as Q
SP = {"AUDCAD": 1.5, "NZDCAD": 3.5, "AUDNZD": 2.5, "EURCHF": 2.0, "EURGBP": 0.9}
def load(p, rollmult, mult=1.0):
    ref, _ = Q.PAIRS[p]; pip = 0.0001
    b = pd.concat([pd.read_csv(f) for f in sorted(glob.glob(f"data_dukas/{p}_20??_1m.csv.gz"))]); a = pd.concat([pd.read_csv(f) for f in sorted(glob.glob(f"data_dukas_ask/{p}_20??_1m.csv.gz"))])
    m = b.merge(a, on="ts", suffixes=("_b", "_a")); del a, b; m["ts"] = pd.to_datetime(m.ts, utc=True); m = m.drop_duplicates("ts").sort_values("ts").set_index("ts")
    sc = 100.0 if m.close_b.median() / ref > 10 else 1.0
    ny = m.index.tz_convert("America/New_York"); mins = ny.hour * 60 + ny.minute; roll = (mins >= 16 * 60 + 55) & (mins < 18 * 60 + 5)
    half = mult * SP[p] * pip * np.where(roll, rollmult, 1.0) / 2
    d = pd.DataFrame(index=m.index)
    for f in ("open", "high", "low", "close"):
        mid = (m[f + "_a"].values + m[f + "_b"].values) / 2 / sc; d["m" + f[0]] = mid; d["b" + f[0]] = mid - half; d["a" + f[0]] = mid + half
    sh = ny - pd.Timedelta(hours=18); d["blk"] = (sh.floor("D") + pd.to_timedelta((sh.hour // 4) * 4, unit="h")).tz_localize(None); d["off"] = (sh.hour % 4) * 60 + sh.minute; d["nyday"] = sh.floor("D").tz_localize(None)
    return d
if __name__ == "__main__":
    for rollmult, mult in ((1, 1.0), (3, 1.0), (10, 1.0), (3, 1.5)):
        Q.FINM = Q.FIN * mult; rows = []
        for p in SP:
            q = Q.bars(load(p, rollmult, mult))
            for name, f in (("D1", False), ("D1F", True)): rows += [(name, p, t, r, w, nn) for t, r, w, nn in Q.sim(q, f)]
        T = pd.DataFrame(rows, columns=["test", "pair", "t", "r", "why", "nights"]); T["per"] = T.t.map(Q.per); T.to_csv(f"runs/research/quiet_cross_recost_R{rollmult}_x{mult}.csv", index=False)
        print(f"\n=== rollover x {rollmult}, cost x {mult} ===", flush=True)
        for name in ("D1", "D1F"):
            U = T[T.test == name]; mo = U.groupby(U.t.dt.to_period("M")).r.sum(); ts = mo.mean() / mo.std() * np.sqrt(len(mo)); eq = U.sort_values("t").r.cumsum(); dd = (eq - eq.cummax()).min(); s = U.groupby("per").r.sum()
            print(f"{name}: n {len(U)} total {100*U.r.sum():+.1f}% mean {1e4*U.r.mean():+.1f}bp won {(U.r>0).mean():.0%} | " + " ".join(f"{k} {100*v:+.1f}%" for k, v in s.items()) + f" | monthly t {ts:+.2f} worst stretch {100*dd:+.1f}% | pairs positive {sum(U[U.pair==k].r.sum()>0 for k in SP)}/5")
            for k in SP:
                x = U[U.pair == k]; xm = x.groupby(x.t.dt.to_period("M")).r.sum(); xe = x.sort_values("t").r.cumsum()
                print(f"   {k} n {len(x):4d} total {100*x.r.sum():+6.1f}% mean {1e4*x.r.mean():+5.1f}bp " + " ".join(f"{a} {100*v:+.1f}%" for a, v in x.groupby('per').r.sum().items()) + f" | t {xm.mean()/xm.std()*np.sqrt(len(xm)):+.2f} worst stretch {100*(xe-xe.cummax()).min():+.1f}% | years + {int((x.groupby(x.t.dt.year).r.sum()>0).sum())}/{x.t.dt.year.nunique()}")
