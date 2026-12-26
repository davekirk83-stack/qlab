"""Checker 460, part D (3): the join that reproduces 19 Dec exactly = monthly files PLUS every bar of the refreshed file (union, to 24 Dec).
Build it under /tmp and re-run all Score variants so claim A can be read on both data assemblies.  cwd = repo root."""
import pandas as pd, glob, os, subprocess, sys
ld = lambda f: pd.read_csv(f, index_col=0)
R = ld("data_nq_cache/nq_5m.csv"); M = pd.concat([ld(f) for f in sorted(glob.glob("data_nq_cache/nq_5m_20??_??.csv.gz"))])
R.index = pd.to_datetime(R.index, utc=True); M.index = pd.to_datetime(M.index, utc=True)
A = pd.concat([M, R]); A = A[~A.index.duplicated(keep="first")].sort_index(); A.index.name = "ts"
d = "/tmp/c460_union_full"; os.makedirs(d + "/data_nq_cache", exist_ok=True); A.to_csv(d + "/data_nq_cache/nq_5m.csv")
if not os.path.exists(d + "/src"): os.symlink("/home/claude/qlab/src", d + "/src")
subprocess.run([sys.executable, "/home/claude/qlab/runs/research/checker460/score_sim.py", "/tmp/c460_union_full.pkl"], cwd=d, stdout=subprocess.DEVNULL)
x = A[(A.index >= "2025-10-15") & (A.index < "2026")]; ny = x.index.tz_convert("America/New_York"); mm = ny.hour * 60 + ny.minute
print("union file: bars", len(A), "| 15 Oct-31 Dec 2025 bars", len(x), "of which cash-hours", int(((mm >= 570) & (mm < 960)).sum()))
L = ld("/home/claude/longnq/data_nq_cache/nq_5m.csv"); L.index = pd.to_datetime(L.index, utc=True); miss = x.index.difference(L.index); ny = miss.tz_convert("America/New_York"); mm = ny.hour * 60 + ny.minute
print("bars in the union but not in today's long file:", len(miss), "| in cash hours:", int(((mm >= 570) & (mm < 960)).sum()), "| by month", pd.Series(1, index=miss.strftime("%Y-%m")).groupby(level=0).sum().to_dict())
