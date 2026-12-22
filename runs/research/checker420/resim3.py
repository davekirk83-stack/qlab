"""Narrower exclusions in the real simulator (post hoc - chosen after seeing both periods, no holdout left)."""
import sys, numpy as np, pandas as pd
sys.path.insert(0, "runs/research/checker420"); import resim as R
G = R.G; M1 = R.NC.minutes(); G.M1 = M1; R.P["maxd"] = 5
PER = {"2024": (G.prep("2023-12-15", None), "2024-01-01", "2027-01-01"), "2020": (G.prep("2019-12-15", "2024-01-05"), "2020-01-01", "2024-01-01")}
L = lambda t: t.tz_convert("Europe/London").hour
V = {"control": None, "utc 10-13": R.utc(10, 13), "utc 11-13": R.utc(11, 13), "utc 07-09": R.utc(7, 9), "lon 07-08": lambda t: L(t) == 7, "lon 07-08 + 12-13": lambda t: L(t) in (7, 12), "lon 07-10": R.lon(7, 10), "utc 07-09 + 11-13": lambda t: t.hour in (7, 8, 11, 12)}
base = {}
for v, blk in V.items():
    row = f"{v:18s}"
    for pn, ((F, s), a, b) in PER.items():
        T = R.simulate(F, s, M1, blk); T = T[(T.t >= a) & (T.t < b)]; eq = T.ig.cumsum(); base.setdefault(pn, T.ig.sum())
        row += f" | {pn}: n {len(T):4d} ig {T.ig.sum():+7.0f} (vs control {T.ig.sum()-base[pn]:+6.0f}) dd {(eq - eq.cummax()).min():+6.0f} {T.ig.groupby(T.t.dt.year).sum().round(0).astype(int).to_dict()}"
    print(row, flush=True)
