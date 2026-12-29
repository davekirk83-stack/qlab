import numpy as np, pandas as pd, warnings; warnings.filterwarnings("ignore")
from common import *
EARLY = pd.to_datetime(["2016-11-25","2017-07-03","2017-11-24","2018-07-03","2018-11-23","2018-12-24","2019-07-03","2019-11-29","2019-12-24","2020-11-27","2020-12-24",
 "2021-11-26","2022-11-25","2023-07-03","2023-11-24","2024-07-03","2024-11-29","2024-12-24","2025-07-03","2025-11-28","2025-12-24","2026-11-27"])
print("=== supplement: gross (no cost) taken-minus-skipped, to strip the cost-in-R mechanics ===")
SPEC = [("QQQ", "a", "America/New_York", (9, 30), 390, EARLY), ("SPY", "a", "America/New_York", (9, 30), 390, EARLY), ("IWM", "a", "America/New_York", (9, 30), 390, EARLY),
        ("USA500IDXUSD", "d", "America/New_York", (9, 30), 390, EARLY), ("USA30IDXUSD", "d", "America/New_York", (9, 30), 390, EARLY), ("USSC2000IDXUSD", "d", "America/New_York", (9, 30), 390, EARLY),
        ("DEUIDXEUR", "d", "Europe/Berlin", (9, 0), 510, None), ("GBRIDXGBP", "d", "Europe/London", (8, 0), 510, None)]
rng = np.random.default_rng(11); allr = []
for sym, src, tz, op, n, early in SPEC:
    M = matrices(load_alpaca(sym) if src == "a" else load_dukas(sym), tz, op, n=n, early=early); T = cost_bp(trade(M), 0.0); N = T[T.body >= .05]
    a = N[N.body >= .3]; b = N[N.body < .3]; db, tb = welch(a.bp, b.bp); dR, tR = welch(a.R, b.R)
    print(f"  {sym:15s} gross: taken {a.bp.mean():+6.2f}bp {a.R.mean():+.3f}R | skipped {b.bp.mean():+6.2f}bp {b.R.mean():+.3f}R | diff {db:+6.2f}bp (t {tb:+.2f}) {dR:+.3f}R (t {tR:+.2f})")
    if sym != "QQQ": N2 = N.copy(); N2["m"] = sym; allr.append(N2)
P = pd.concat(allr); a = P[P.body >= .3]; b = P[P.body < .3]
print(f"  seven markets other than the Nasdaq, simple average of market diffs: bp {np.mean([x[x.body >= .3].bp.mean() - x[x.body < .3].bp.mean() for x in allr]):+.2f}, R {np.mean([x[x.body >= .3].R.mean() - x[x.body < .3].R.mean() for x in allr]):+.3f}; markets with skipped worse than taken: bp {sum(x[x.body >= .3].bp.mean() > x[x.body < .3].bp.mean() for x in allr)}/7, R {sum(x[x.body >= .3].R.mean() > x[x.body < .3].R.mean() for x in allr)}/7")
print(f"  2023-26 only: bp {np.mean([x[(x.body >= .3) & (x.index >= '2023')].bp.mean() - x[(x.body < .3) & (x.index >= '2023')].bp.mean() for x in allr]):+.2f}; markets positive {sum(x[(x.body >= .3) & (x.index >= '2023')].bp.mean() > x[(x.body < .3) & (x.index >= '2023')].bp.mean() for x in allr)}/7")
print(f"  body over 85% v the rest, markets other than Nasdaq: bp diff by market " + ", ".join(f"{x.m.iloc[0][:6]} {x[x.body > .85].bp.mean() - x[x.body <= .85].bp.mean():+.1f}" for x in allr))
