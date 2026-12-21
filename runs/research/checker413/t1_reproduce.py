import sys; sys.path.insert(0, "/home/claude/qlab/runs/research/checker413")
from lib import *
P = load_panels()
orig = pd.read_csv(ROOT+"runs/predict/build3_scorecard.csv").set_index(["cls","signal"])
for cls in ["indices","shares","commodities","crypto"]:
    c = P[cls]; print(f"\n== {cls}: {c.shape[1]} markets, {c.index[0].date()} to {c.index[-1].date()}")
    sg = signals(c); F = fwd(c, 5, 1); L5 = str(c.index[-1] - pd.DateOffset(years=5))[:10]
    for k, s in sg.items():
        r = score(s, F); r5 = score(s, F, start=L5); o = orig.loc[(cls, k)]
        print(f"{k:9s} MINE {fmt(r)} | last5 tim={r5.get('tim',np.nan):.3f} edge={r5.get('edge',np.nan):.3f}")
        print(f"{'':9s} ORIG n={o.n} after={o.after:.3f} alld={o.alldays:.3f} tim={o.timing_edge:.3f} tim_t={o.timing_t:.2f} tim_yrs={o.timing_yrs} edge={o.edge:.3f} edge_t={o.t:.2f} edge_yrs={o.yrs} | last5 tim={o.timing_last5:.3f} edge={o.last5:.3f}")
