"""Placebo: block every 6h UTC window (24 starts) in the real simulator; decompose the 07-13 block into removed / displaced / new trades."""
import sys, numpy as np, pandas as pd
sys.path.insert(0, "runs/research/checker420"); import resim as R
G = R.G; M1 = R.NC.minutes(); G.M1 = M1; R.P["maxd"] = 5
PER = {"2024": (G.prep("2023-12-15", None), "2024-01-01", "2027-01-01"), "2020": (G.prep("2019-12-15", "2024-01-05"), "2020-01-01", "2024-01-01")}
def run(pn, blk):
    (F, s), a, b = PER[pn]; T = R.simulate(F, s, M1, blk); return T[(T.t >= a) & (T.t < b)].reset_index(drop=True)
C = {pn: run(pn, None) for pn in PER}
print("start | 2024-26: removal effect, true (re-sim) effect, n | 2020-23: removal, true, n | years improved of 7")
for s0 in range(24):
    hs = set((s0 + k) % 24 for k in range(6)); row = f"{s0:02d}-{(s0+6)%24:02d}"; yimp = 0
    for pn in PER:
        T = run(pn, lambda t: t.hour in hs); c = C[pn]; rem = -c[c.t.dt.hour.isin(hs)].ig.sum(); tru = T.ig.sum() - c.ig.sum()
        dy = T.ig.groupby(T.t.dt.year).sum() - c.ig.groupby(c.t.dt.year).sum(); yimp += int((dy > 0).sum()); row += f" | {rem:+7.0f} {tru:+7.0f} n {len(T):4d}"
    print(row, "|", yimp, flush=True)
print("\ndecomposition of 07-13 UTC block")
for pn in PER:
    c = C[pn]; T = run(pn, R.utc(7, 13)); ck = set(c.t); tk = set(T.t); new = T[~T.t.isin(ck)]; gone = c[~c.t.isin(tk)]; ge = gone[(gone.t.dt.hour >= 7) & (gone.t.dt.hour < 13)]; go = gone[~gone.index.isin(ge.index)]
    print(pn, f"control {c.ig.sum():+.0f} -> blocked {T.ig.sum():+.0f} (diff {T.ig.sum()-c.ig.sum():+.0f}); removed window trades n {len(ge)} sum {ge.ig.sum():+.0f}; other control trades lost n {len(go)} sum {go.ig.sum():+.0f}; new trades n {len(new)} sum {new.ig.sum():+.0f} mean {new.ig.mean():+.2f}")
    print("   new trades by UTC hour:", new.groupby(new.t.dt.hour).ig.agg(["count", "sum"]).round(0).astype(int).T.to_dict("list") if False else "")
    print(new.groupby(new.t.dt.hour).ig.agg(["count", "sum", "mean"]).round(1).T.to_string())
    print("   new by year:", new.ig.groupby(new.t.dt.year).agg(["count", "sum"]).round(0).to_dict("index"))
    # day-clustered t of daily difference
    d = (T.groupby("day").ig.sum().reindex(sorted(set(c.day) | set(T.day)), fill_value=0) - c.groupby("day").ig.sum().reindex(sorted(set(c.day) | set(T.day)), fill_value=0)); dd = d[d != 0]
    print(f"   daily difference: mean {d.mean():+.2f} over {len(d)} days, t {d.mean()/d.std()*np.sqrt(len(d)):+.2f}; days changed {len(dd)}; half-year diffs:", (T.ig.groupby(T.t.dt.year.astype(str)+'H'+((T.t.dt.month>6)+1).astype(str)).sum() - c.ig.groupby(c.t.dt.year.astype(str)+'H'+((c.t.dt.month>6)+1).astype(str)).sum()).round(0).astype(int).to_dict())
