import sys; sys.path.insert(0, "/home/claude/qlab/runs/research/checker_1219")
from faithful import simf, SIG_LIVE, SIG_RES, summ, V, m, np, pd, IDX, ny
C = {"C0": SIG_LIVE, "C1 <=14:55": np.where(m <= 895, SIG_LIVE, 0), "C2 <=13:55": np.where(m <= 835, SIG_LIVE, 0), "C3 skip 12:00-13:55": np.where((m >= 720) & (m <= 835), 0, SIG_LIVE)}
rows = []
for lab, kw in (("bookfill-barcap", dict(reject=False, gap=False, wall=False)), ("faithful", {})):
    for k, sg in C.items():
        t = simf(sg, *V["V0"], **kw); s_ = summ(t.assign(gap=False, mfe=0)); oo = t[t.t < "2026"]
        hh = oo.t.dt.tz_convert("America/New_York"); late = oo[(hh.dt.hour * 60 + hh.dt.minute) > 895]
        rows.append(dict(cfg=lab, var=k, **{x: s_[x] for x in ("n", "pts", "t", "h1", "h2", "hold_n", "hold", "worst")}, late_n=len(late), late_mean=round(late.pts.mean(), 2), late_sum=round(late.pts.sum())))
        print(rows[-1], flush=True)
R = pd.DataFrame(rows); R.to_csv("/home/claude/qlab/runs/research/checker_1219/cutoff.csv", index=False); print(R.to_string())
# data completeness by month (cash bars per weekday) in the hold-out
import pandas as pd
c = (m >= 570) & (m < 960) & (ny.weekday < 5); s = pd.Series(1, index=IDX[c]).groupby(ny[c].date).size(); s.index = pd.to_datetime(s.index)
print((s[s.index >= "2026-01-01"] < 78).groupby(s[s.index >= "2026-01-01"].index.strftime("%Y-%m")).mean().round(2).to_dict())
print("2020-25 share of incomplete cash days", round((s[s.index < "2026"] < 78).mean(), 3))
