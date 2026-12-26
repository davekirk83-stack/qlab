"""Checker 26 Dec: coil sub-windows (not pre-registered, diagnostic only) and a removal-only counterfactual. cwd = repo."""
import sys, numpy as np, pandas as pd
sys.path.insert(0, "src/research"); import coil_vol_stop as CV
CE = CV.CE; NC = CV.NC
m1 = NC.minutes(); b = NC.bars5(m1, "2023-12-15"); F = CE.features(b, -1.0); K = F[F.core != 0]; s = np.zeros(len(F), int); mk = (K.pHTF & K.pR).values
s[F.index.get_indexer(K.index[mk])] = K.core[mk].values
fny = (F.index + pd.Timedelta(minutes=5)).tz_convert("America/New_York"); fill = fny.hour * 60 + fny.minute
def run(sg):
    T = CV.simulate(F, sg, m1, lambda a: 50.0, lambda a: 47.0, lambda a: 27.5); T = T[T.t >= "2024-01-01"].reset_index(drop=True); T["ig"] = T.pts - np.where(T.cash, 1.2, 2.2); return T
def rep(lab, T):
    tr = T[T.t < "2025-12-01"]; mon = tr.groupby(tr.t.dt.strftime("%Y-%m")).ig.sum()
    print(f"{lab:34s} TRAIN n {len(tr)} mean {tr.ig.mean():+.2f} tot {tr.ig.sum():+.0f} | 2024 {T[T.t < '2025'].ig.mean():+.2f} | 2025-01..11 {tr[tr.t >= '2025'].ig.mean():+.2f} | TEST n {(T.t >= '2025-12-01').sum()} {T[T.t >= '2025-12-01'].ig.mean():+.2f} | worst m {mon.min():.0f}", flush=True)
blk = lambda lo, hi: np.where((fill >= lo) & (fill < hi), 0, s)
K0 = run(s); rep("K0 live", K0)
for lab, lo, hi in (("K2a 08:30-09:29 only", 510, 570), ("K2 08:30-09:59 (rerun)", 510, 600), ("K2-15 08:15-09:59", 495, 600), ("K2+15 08:45-09:59", 525, 600), ("K2x 08:30-10:14", 510, 615)):
    rep(lab, run(blk(lo, hi)))
ny = K0.t.dt.tz_convert("America/New_York"); nm = ny.dt.hour * 60 + ny.dt.minute
rep("removal only (K0 minus 08:30-09:59)", K0[~((nm >= 510) & (nm < 600))])
# demo already runs IG_COIL_SKIP_UTC=7-13 (fill hour UTC 7..12): does K2 still help on top of it?
fu = (F.index + pd.Timedelta(minutes=5)).hour; sk = (fu >= 7) & (fu < 13)
rep("demo SKIPH 07-13 UTC only", run(np.where(sk, 0, s)))
rep("demo SKIPH + K2", run(np.where(sk | ((fill >= 510) & (fill < 600)), 0, s)))
