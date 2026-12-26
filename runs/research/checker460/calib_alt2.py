"""Checker 460, part D (2): try other ways the 19 Dec long file could have been joined.  cwd = repo root.  Writes only under /tmp."""
import pandas as pd, numpy as np, glob, os, subprocess, pickle, sys
ld = lambda f: pd.read_csv(f, index_col=0)
R = ld("data_nq_cache/nq_5m.csv"); M = pd.concat([ld(f) for f in sorted(glob.glob("data_nq_cache/nq_5m_20??_??.csv.gz"))])
R.index = pd.to_datetime(R.index, utc=True); M.index = pd.to_datetime(M.index, utc=True)
def cat(a, b): x = pd.concat([a, b]); return x[~x.index.duplicated(keep="first")].sort_index()
ALT = {"seam_nov1": cat(M[M.index < "2025-11-01"], R[R.index >= "2025-11-01"]), "seam_dec1": cat(M[M.index < "2025-12-01"], R[R.index >= "2025-12-01"]),
       "union_monthly_first": cat(M, R), "union_refreshed_first": cat(R, M)}
for nm, A in ALT.items():
    d = f"/tmp/c460_{nm}"; os.makedirs(d + "/data_nq_cache", exist_ok=True); A.index.name = "ts"; A[A.index < "2026-12-19"].to_csv(d + "/data_nq_cache/nq_5m.csv")
    if not os.path.exists(d + "/src"): os.symlink("/home/claude/qlab/src", d + "/src")
    subprocess.run([sys.executable, "/home/claude/qlab/runs/research/checker460/score_sim.py", f"/tmp/c460_{nm}.pkl"], cwd=d, stdout=subprocess.DEVNULL)
    t = pickle.load(open(f"/tmp/c460_{nm}.pkl", "rb"))["trades"]["S0"]; I = t[t.t < "2026"]; h2 = I[I.t >= "2023"]; ho = t[t.t >= "2026-08-01"]
    print(f"{nm:24s} V0 2020-25 n {len(I)} mean {I.pts.mean():+.3f} t {I.pts.mean()/I.pts.std()*np.sqrt(len(I)):.2f} h2 {h2.pts.mean():+.3f} hold n {len(ho)} {ho.pts.mean():+.2f}")
print("19 Dec table:            V0 2020-25 n 6393 mean +0.30 t 0.52 h2 +0.02 hold n 513 +1.40")
