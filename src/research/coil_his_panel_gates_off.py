"""Doc 358 - the settings we could not see in his post, found by matching his January trade count; then tested on every period.
His sheet for the study, 1-27 Jan 2026: 85 trades (45 long, 40 short), 55.3% won, +709 pts. Our copy with the source defaults for the unseen inputs
(trend gate ON, range-expansion gate ON) took 63. A grid over the unseen inputs on those same dates (trend gate on/off, range-expansion on/off,
cap 5/8/none, cool-off 5/3/0), ranked ONLY by closeness of trade counts to his (not by profit), puts one setting first: BOTH GATES OFF, cap 5,
cool-off 5 -> 85 trades (42 long, 43 short), 54.1% won, winner +50.1 (his +50.3). His 19 Oct panel (memory blueprint) also shows the
range-expansion gate off. So the likeliest reading of what he ran is: no trend gate, no range-expansion gate.
FIXED BEFORE THIS RUN: config G0 = his-panel inputs, no order flow, both gates off, cap 5, cool-off 5, exits 50 / +47 / 27.5; machinery unchanged.
Run on 2024, Jan-Nov 2025, Dec 2025-19 Mar 2026, 20 Mar-20 Nov 2026 (CFD bars, no rolls), beside the gates-on book (G1) on identical data.
JUDGEMENT: G0 replaces G1 as the demo book only if it makes more after IG cost in total AND is positive in at least 3 of the 4 periods.
Otherwise the demo book stays as it is (its signal log already records every setup with both gates' pass/fail, so demo measures both).
Chosen on trade-count match in one month, so January 2026 is in-sample for the CHOICE; all profit figures elsewhere are unfitted. Money first."""
import sys, glob, numpy as np, pandas as pd
sys.path.insert(0, "src/research"); import coil_ignition_his_panel as HP
CE = HP.CE
def run(d, m1, gates):
    F = CE.features(d, -1.0); K = F[F.core != 0]; mask = (K.pHTF & K.pR).values if gates else np.ones(len(K), bool)
    s = np.zeros(len(F), int); s[F.index.get_indexer(K.index[mask])] = K.core[mask].values; return CE.simulate(F, s, m1)
if __name__ == "__main__":
    fs = sorted(set(glob.glob("data_dukas/USATECHIDXUSD_*1m.csv.gz")) | set(glob.glob("data_dukas/USATECHIDXUSD_1m.csv.gz")))
    m1 = pd.concat([pd.read_csv(f, usecols=["ts", "open", "high", "low", "close"], parse_dates=["ts"]) for f in fs]).drop_duplicates("ts").set_index("ts").sort_index(); m1.index = pd.to_datetime(m1.index, utc=True)
    hist = pd.concat([pd.read_csv(f, index_col=0, parse_dates=True) for f in sorted(glob.glob("data_nq_cache/nq_5m_20*.csv.gz"))]); hist.index = pd.to_datetime(hist.index, utc=True); hist = hist[~hist.index.duplicated()].sort_index()
    near = pd.read_csv("data_nq_cache/nq_5m.csv", index_col=0, parse_dates=True); near.index = pd.to_datetime(near.index, utc=True)
    full = pd.concat([hist[(hist.index >= "2023-12-15") & (hist.index < near.index[0])], near[near.index <= "2026-11-20 22:00"]]); full = full[~full.index.duplicated()].sort_index()
    PER = [("2024", "2024-01-01", "2025-01-01"), ("Jan-Nov 2025", "2025-01-01", "2025-12-01"), ("Dec 2025-19 Mar 2026", "2025-12-01", "2026-03-20"), ("20 Mar-20 Nov 2026", "2026-03-20", "2026-11-21")]
    out = {}
    for lab, g in (("G1 gates on (the demo book)", True), ("G0 gates off (his likely setting)", False)):
        T = run(full, m1, g); T = T[T.t >= "2024-01-01"]; ig = T.pts - np.where(T.cash, 1.2, 2.2); out[lab] = (T, ig); eq = ig.cumsum()
        print(f"\n{lab}: {len(T)} trades, {(T.pts > 0).mean():.1%} won, winner {T.pts[T.pts > 0].mean():+.1f}, loser {T.pts[T.pts <= 0].mean():+.1f}, gross {T.pts.sum():+.0f}, after IG {ig.sum():+.0f}, worst stretch {(eq - eq.cummax()).min():.0f}")
        for nm, a, b in PER:
            m = (T.t >= a) & (T.t < b); print(f"   {nm:22s} n {int(m.sum()):4d}  gross {T.pts[m].sum():+7.0f}  after IG {ig[m].sum():+7.0f}  won {(T.pts[m] > 0).mean():.0%}")
        T.to_csv(f"runs/research/coil_his_panel_{'G1' if g else 'G0'}_2024_26.csv", index=False)
