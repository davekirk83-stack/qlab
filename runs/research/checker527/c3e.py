import sys; sys.dont_write_bytecode = True; sys.path.insert(0, "runs/research/checker527"); import numpy as np, pandas as pd
PX, ACC, FL = 28100.0, 395.38, 102.55; rng = np.random.default_rng(5271)
nm = pd.read_csv("runs/research/checker527/days_twap_brake_stop1.5.csv", index_col=0, parse_dates=True).ret
L = pd.read_csv("runs/research/daily_books_ledger_livepot_2019_2026.csv", parse_dates=["closed"]); days = pd.bdate_range("2019-01-02", "2026-12-24"); db = L.groupby("closed").pnl_gbp.sum().reindex(days).fillna(0)
J = pd.DataFrame(dict(nm=nm, db=db)).dropna(); J = J[J.index >= "2019-01-02"]
def boot(v, drop, n=20000, hor=252, blk=20):
    N = len(v); nb = hor // blk + 1; st = rng.integers(0, N - blk, size=(n, nb)); idx = (st[:, :, None] + np.arange(blk)[None, None, :]).reshape(n, -1)[:, :hor]; c = v[idx].cumsum(axis=1); return (c.min(axis=1) <= -drop).mean(), np.quantile(c.min(axis=1), 0.01)
print("STRESS: probability of reaching the floor (-GBP 102.6) within 1 year / 2 years; 1st-percentile low in a year")
for lab, dbs, nms in (("both books with NO edge (means removed)", J.db - J.db.mean(), J.nm - J.nm.mean()), ("daily books at half their replayed profit, noise with no edge", J.db - 0.5 * J.db.mean(), J.nm - J.nm.mean()), ("daily books no edge, noise as backtest", J.db - J.db.mean(), J.nm)):
    for st in (0.01, 0.02, 0.03):
        t = (dbs + nms * st * PX).values; p1, q = boot(t, FL); p2, _ = boot(t, FL, hor=504); print(f"  {lab}: noise {st:.2f}/pt: 1yr {p1:5.1%}, 2yr {p2:5.1%}; 1st-pct low GBP {q:.0f}; noise daily sd GBP {np.std(nms * st * PX):.2f} vs daily books sd GBP {np.std(dbs):.2f}")
print("noise alone, annual sd in GBP at 0.01/0.02/0.03:", [round(float(np.std(J.nm) * s * PX * np.sqrt(252)), 1) for s in (0.01, 0.02, 0.03)])
