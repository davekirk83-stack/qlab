import pickle, numpy as np, pandas as pd, time
from sim import *
# verify own bands vs repo precompute
P = pickle.load(open(OUT + "P.pkl", "rb")); sg = PREP["sig"]
a = P["sig"].reindex(sg.index).values; b = sg.values; both = ~np.isnan(a) & ~np.isnan(b)
print("sigma: max abs diff", np.nanmax(np.abs(a - b)[both]), "nan mismatch", int((np.isnan(a) != np.isnan(b)).sum()), "of", a.size)
print("prev_close max diff", float((P["prev_close"].reindex(sg.index) - PREP["prevc"]).abs().max()), "brake mismatch", int((P["big_move_yday"].reindex(sg.index).astype(bool) != PREP["big"]).sum()))
ra = pickle.load(open(OUT + "repo_atr.pkl", "rb")); mine = PREP["a5"]; z = (ra.shift(-1).reindex(mine.index) - mine).abs(); print("ATR max abs diff vs repo", float(z.max()))
t = time.time(); T, r = sim("live"); print("secs", round(time.time() - t, 1)); show("B0 own 1m", T, r); T.to_pickle(OUT + "own_T_B0.pkl"); r.to_pickle(OUT + "own_r_B0.pkl")
T, r = sim("ad", path="5m", engine_lag=True); show("A1 own, engine emulation (5m, lagged)", T, r); print(T.why.value_counts().to_dict()); T.to_pickle(OUT + "own_T_A1_5m.pkl"); r.to_pickle(OUT + "own_r_A1_5m.pkl")
for od in ("adv", "fav", "olhc"):
    T, r = sim("ad", path="1m", order=od); show(f"A1 own 1m real-time, order={od}", T, r); print(T.why.value_counts().to_dict()); T.to_pickle(OUT + f"own_T_A1_{od}.pkl"); r.to_pickle(OUT + f"own_r_A1_{od}.pkl")
T, r = sim("ad", path="5m", order="adv"); show("A1 own 5m real-time adv-first", T, r)
T, r = sim("ad", path="1m", engine_lag=True); show("A1 own 1m lagged (set at minute end)", T, r)
# compare with repo
for lab, f in (("B0", "own_T_B0"), ("A1", "own_T_A1_5m")):
    rr = pickle.load(open(OUT + f"repo_r_{lab}.pkl", "rb")); mr = pickle.load(open(OUT + f.replace("_T_", "_r_") + ".pkl", "rb"))
    j = pd.concat([rr, mr], axis=1).dropna(); print(lab, "daily ret vs repo: corr", round(j.corr().iloc[0, 1], 6), "max abs diff", float((j.iloc[:, 0] - j.iloc[:, 1]).abs().max()), "days differing >1e-6:", int(((j.iloc[:, 0] - j.iloc[:, 1]).abs() > 1e-6).sum()), "n", len(j), len(rr), len(mr))
