# runs the repo's own classes (no writes into the repo) and saves trades + daily returns
import sys, os, math, numpy as np, pandas as pd, warnings, pickle; warnings.filterwarnings("ignore")
root = "/home/claude/qlab-git"; os.chdir(root)
sys.path[:0] = [os.path.join(root, "src", "engine"), os.path.join(root, "src", "engine", "strategies"), os.path.join(root, "src", "research")]
from core import Engine, Instrument
from noise_momo import precompute
import retest_intraday as RI, nm_exit_fixes as NX, nq_complete
import nm_exit_ad_shape as AD
OUT = "/tmp/claude-0/-home-claude/6103913e-5d93-5930-ba67-b97312457994/scratchpad/checker362/"
nb = nq_complete.bars5(None, "2023-12-15", "2026-11-20 22:00"); h, l, cc = nb.high.values, nb.low.values, nb.close.values; pc = np.r_[cc[0], cc[:-1]]
tr = np.maximum(h - l, np.maximum(abs(h - pc), abs(l - pc))); a = pd.Series(tr).ewm(alpha=1 / 20, adjust=False).mean().values[nb.index >= "2024-01-01"]; R = 50.0 / float(np.median(a))
print("R exact", R, "median atr", np.median(a), "n bars", len(nb), flush=True)
x = pd.read_csv("data_alpaca/QQQ_1m.csv.gz", index_col=0); x.index = pd.to_datetime(x.index, utc=True, format="ISO8601"); P = precompute(x)
pickle.dump(P, open(OUT + "P.pkl", "wb"))
x5 = x.resample("5min", label="left", closed="left").agg({"open": "first", "high": "max", "low": "min", "close": "last"}).dropna().assign(vol=1.0)
H, L, C = x5.high.values, x5.low.values, x5.close.values; PC = np.r_[C[0], C[:-1]]; atr = pd.Series(pd.Series(np.maximum(H - L, np.maximum(abs(H - PC), abs(L - PC)))).ewm(alpha=1 / 20, adjust=False).mean().values, index=x5.index).shift(1)
atr.to_pickle(OUT + "repo_atr.pkl")
inst = Instrument("QQQ", "XNYS", spread_bp=0.87)
for lab, mk in (("B0", lambda: NX.NMExit(P, mode="live")), ("A1", lambda: AD.NMAD(P, atr, R, False))):
    Rr = Engine(x5, inst, mk(), 100000, 4.0).run(); r = RI.daily_ret(Rr); T = Rr["trades"].copy(); T["ret"] = T.pnl / (T.entry * T["size"])
    T.to_pickle(OUT + f"repo_T_{lab}.pkl"); r.to_pickle(OUT + f"repo_r_{lab}.pkl")
    e = (1 + r).cumprod(); mo = r.groupby(r.index.to_period("M")).sum()
    print(lab, len(T), round((T.ret > 0).mean(), 3), round(T.ret.mean() * 1e4, 2), round(r.mean() * 252, 4), round(r.mean() / r.std() * math.sqrt(252), 2), round(mo.min(), 4), round((e / e.cummax() - 1).min(), 4), T.why.value_counts().to_dict(), flush=True)
