"""Checker 460, part D: how is the long file assembled, and what changed against the monthly files / refreshed file?  cwd = repo root."""
import pandas as pd, numpy as np, glob
ld = lambda f: pd.read_csv(f, index_col=0, parse_dates=True)
L = ld("/home/claude/longnq/data_nq_cache/nq_5m.csv"); L.index = pd.to_datetime(L.index, utc=True)
R = ld("data_nq_cache/nq_5m.csv"); R.index = pd.to_datetime(R.index, utc=True)
M = pd.concat([ld(f) for f in sorted(glob.glob("data_nq_cache/nq_5m_20??_??.csv.gz"))]); M.index = pd.to_datetime(M.index, utc=True); M = M[~M.index.duplicated()].sort_index()
print("long", L.index[0], L.index[-1], len(L), "dups", L.index.duplicated().sum()); print("refreshed", R.index[0], R.index[-1], len(R)); print("monthly", M.index[0], M.index[-1], len(M))
def cmp(a, b, lab):
    ix = a.index.intersection(b.index); d = (a.loc[ix, ["open","high","low","close"]] - b.loc[ix, ["open","high","low","close"]]).abs().max(axis=1); ds = (a.loc[ix, "spread"] - b.loc[ix, "spread"]).abs()
    print(f"{lab}: common {len(ix)}, only-a {len(a.index.difference(b.index))}, only-b {len(b.index.difference(a.index))}, OHLC differ>0.01: {(d>0.01).sum()}, spread differ>0.001: {(ds>0.001).sum()}")
for y0, y1 in (("2020","2025-10-15"), ("2025-10-15","2026"), ("2026","2027")):
    l = L[(L.index >= y0) & (L.index < y1)]; mm = M[(M.index >= y0) & (M.index < y1)]; r = R[(R.index >= y0) & (R.index < y1)]
    print("--", y0, y1, "long", len(l), "monthly", len(mm), "refreshed", len(r))
    if len(mm): cmp(l, mm, "  long v monthly")
    if len(r): cmp(l, r, "  long v refreshed")
    if len(mm) and len(r): cmp(mm, r, "  monthly v refreshed")
# by month in the overlap: bars in each source
for src, nm in ((L, "long"), (M, "monthly"), (R, "refreshed")):
    x = src[(src.index >= "2025-09") & (src.index < "2026-02")]; print(nm, x.groupby(x.index.strftime("%Y-%m")).size().to_dict())
