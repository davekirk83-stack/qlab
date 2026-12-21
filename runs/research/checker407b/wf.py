"""Walk-forward fits. Re-fit each 1 Jan on trailing W years, embargo so no training target ends inside the test year, predict the unseen year."""
import numpy as np, pandas as pd, sys, warnings
from sklearn.linear_model import Ridge
from sklearn.ensemble import HistGradientBoostingRegressor
warnings.filterwarnings("ignore")
SP = sys.argv[1]
P = pd.read_pickle(SP + "/panel.pkl"); OWN = [l.strip() for l in open(__file__.rsplit("/", 1)[0] + "/own_features.txt")]
CTX1 = [c for c in P.columns if c.endswith("_lag1")]; CTX0 = [c for c in P.columns if c.endswith("_lag0")]
SETS = {"own": OWN, "own+ctx_lag1": OWN + CTX1, "own+ctx_lag0(leak test)": OWN + CTX0}
P = P.dropna(subset=OWN + CTX1 + CTX0).reset_index(drop=True); P["yr"] = P.date.dt.year
def run(model, fset, W, embargo=True):
    cols = SETS[fset]; out = []
    for yr in range(2003, 2027):
        start = pd.Timestamp(f"{yr}-01-01"); lo = pd.Timestamp("1990-01-01") if W == "all" else pd.Timestamp(f"{yr-W}-01-01")
        tr = P[(P.date >= lo) & (P.date < start)].dropna(subset=["y5"])
        if embargo: tr = tr[tr.end5 < start - pd.Timedelta(days=7)]      # target finished at least a week before the test year
        te = P[P.yr == yr]
        if len(tr) < 1500 or not len(te): continue
        mu, sd = tr[cols].mean(), tr[cols].std().replace(0, 1); Xtr, Xte = (tr[cols] - mu) / sd, (te[cols] - mu) / sd
        if model == "ridge": m = Ridge(alpha=0.05 * len(tr))
        elif model == "ridge_light": m = Ridge(alpha=1.0)
        else: m = HistGradientBoostingRegressor(max_depth=3, learning_rate=0.03, max_iter=150, min_samples_leaf=300, l2_regularization=1.0, random_state=0)
        m.fit(Xtr, tr.y5); ptr = m.predict(Xtr)
        o = te[["date", "mkt", "us", "yr", "y5", "r5", "r5_nextopen", "r1"]].copy(); o["pred"] = m.predict(Xte)
        o["q_lo"], o["q_hi"] = np.quantile(ptr, 0.2), np.quantile(ptr, 0.8)      # ex-ante fifth boundaries (from the training fit)
        o["ntrain"] = len(tr); out.append(o)
    return pd.concat(out, ignore_index=True)
if __name__ == "__main__":
    jobs = [(m, "own", W, True) for m in ("ridge", "gbt") for W in (5, 10, 15, 20, "all")]
    jobs += [("ridge_light", "own", 20, True), ("ridge", "own", 20, False), ("ridge", "own", 5, False)]
    jobs += [(m, f, W, True) for m in ("ridge", "gbt") for f in ("own+ctx_lag1", "own+ctx_lag0(leak test)") for W in (5, 20)]
    res = {}
    for j in jobs:
        res[j] = run(*j); print(j, len(res[j]), flush=True)
    pd.to_pickle(res, SP + "/preds.pkl"); pd.to_pickle(P, SP + "/panel_clean.pkl")
