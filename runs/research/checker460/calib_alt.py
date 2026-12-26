"""Checker 460, part D: rebuild the long file the OTHER way (monthly files to 2025-10-14, refreshed file from 2025-10-15) in a scratch folder and
re-run Score V0, to see whether the seam explains +0.30 (19 Dec) v +0.27 (26 Dec).  cwd = repo root.  Writes only under /tmp."""
import pandas as pd, numpy as np, glob, os, subprocess, pickle, sys
ld = lambda f: pd.read_csv(f, index_col=0)
R = ld("data_nq_cache/nq_5m.csv"); M = pd.concat([ld(f) for f in sorted(glob.glob("data_nq_cache/nq_5m_20??_??.csv.gz"))])
R.index = pd.to_datetime(R.index, utc=True); M.index = pd.to_datetime(M.index, utc=True)
for nm, cut_end in (("alt_seam_oct15", None), ("alt_seam_oct15_to_dec18", "2026-12-19")):
    A = pd.concat([M[M.index < "2025-10-15"], R]); A = A[~A.index.duplicated()].sort_index()
    if cut_end: A = A[A.index < cut_end]
    d = f"/tmp/c460_{nm}"; os.makedirs(d + "/data_nq_cache", exist_ok=True); A.index.name = "ts"; A.to_csv(d + "/data_nq_cache/nq_5m.csv")
    if not os.path.exists(d + "/src"): os.symlink("/home/claude/qlab/src", d + "/src")
    subprocess.run([sys.executable, "/home/claude/qlab/runs/research/checker460/score_sim.py", f"/tmp/c460_{nm}.pkl"], cwd=d, stdout=subprocess.DEVNULL)
for nm in ("score", "alt_seam_oct15", "alt_seam_oct15_to_dec18"):
    t = pickle.load(open(f"/tmp/c460_{nm}.pkl", "rb"))["trades"]["S0"]; I = t[t.t < "2026"]; h1 = I[I.t < "2023"]; h2 = I[I.t >= "2023"]; ho = t[t.t >= "2026-08-01"]
    q = I[I.t >= "2025-10-15"]; p = I[I.t < "2025-10-15"]
    print(f"{nm:26s} V0 2020-25 n {len(I)} mean {I.pts.mean():+.3f} t {I.pts.mean()/I.pts.std()*np.sqrt(len(I)):.2f} h1 {h1.pts.mean():+.3f} h2 {h2.pts.mean():+.3f} hold n {len(ho)} {ho.pts.mean():+.2f}"
          f" | before 15 Oct 2025: n {len(p)} total {p.pts.sum():+.0f} | 15 Oct-31 Dec 2025: n {len(q)} total {q.pts.sum():+.0f}")
