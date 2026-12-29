"""Doc 521 - DK v2 longs: no ladder after an unusually QUIET 24 hours. A lead from checker 520 (found after the fact there), given its own registered test.
DEFINITION (fixed before the run, no fitting): at the 15-minute bar where the ladder is placed, rv24 = standard deviation of the last 96 15-minute log
returns. QUIET = rv24 below the 15th percentile of the same coin's rv24 over the previous 90 days (8,640 bars), known at placement.
RULE: skip the ladder when QUIET. Applied INSIDE the simulation (a skipped ladder frees the slot), using the checker's simulator
(runs/research/checker520/lib.simulate, verified identical to the book's engine on all 3,474 campaigns). Weights 20/30/30/20.
PASS MARKS (both needed): (1) BTC + ETH together, the paper book's coins: total higher in BOTH halves (split at the base book's median campaign date) and
worst fall no deeper; (2) the other eight coins pooled: total higher in both halves. Shown too: other percentiles (10, 25) for information only.
Honest note: these years have been looked at by checker 520 with a similar measure (lowest 12.7% of rv24 over the whole sample), so a pass here is
"consistent on a usable definition", to be checked independently before any paper change."""
import sys, numpy as np, pandas as pd, warnings; warnings.filterwarnings("ignore")
sys.path.insert(0, "runs/research/checker520"); from lib import bars, simulate, dd, COINS
def run(c, pct):
    d = bars(c); U = d.index; lr = np.log(d.close).diff(); rv = lr.rolling(96).std(); thr = rv.rolling(8640, min_periods=2880).quantile(pct / 100).shift(1); q = (rv.shift(1) < thr).values
    base = simulate(d); base["texit"] = U[base.kx.values]
    if pct is None: return base, None
    m = simulate(d, skip=lambda j, lvl: bool(q[j])); m["texit"] = U[m.kx.values]; return base, m
def rep(x, hs): a = x[x.t < hs]; b = x[x.t >= hs]; return f"n {len(x):4d} total {x.r.sum():+7.1f} each {x.r.mean():+.3f} worst fall {dd(x.sort_values('texit').r.values):+6.1f} | first half {a.r.sum():+7.1f} | second half {b.r.sum():+7.1f}"
R = {}
for c in COINS:
    for p in (15, 10, 25):
        b, m = run(c, p); R[(c, 0)] = b; R[(c, p)] = m
    print(c, "done", flush=True)
def pool(coins, p): return pd.concat([R[(c, p)].assign(coin=c) for c in coins]).sort_values("texit")
res = {}
for lab, coins in (("BTC + ETH", ("BTC", "ETH")), ("OTHER EIGHT", tuple(c for c in COINS if c not in ("BTC", "ETH"))), ("BTC", ("BTC",)), ("ETH", ("ETH",)), ("ALL TEN", COINS)):
    b = pool(coins, 0); hs = b.t.median(); print(f"\n== {lab} (halves split {hs:%b %Y})\n  book as it is              {rep(b, hs)}")
    for p in (15, 10, 25):
        x = pool(coins, p); print(f"  skip quiet (below {p}th pct){' <- registered' if p == 15 else '              '} {rep(x, hs)}")
        if p == 15: res[lab] = (x[x.t < hs].r.sum() > b[b.t < hs].r.sum(), x[x.t >= hs].r.sum() > b[b.t >= hs].r.sum(), dd(x.r.values) >= dd(b.r.values))
print("\n== per coin, registered rule: total (worst fall), book -> with skip"); print("  " + " | ".join(f"{c} {R[(c, 0)].r.sum():+.0f}({dd(R[(c, 0)].sort_values('texit').r.values):+.0f}) -> {R[(c, 15)].r.sum():+.0f}({dd(R[(c, 15)].sort_values('texit').r.values):+.0f})" for c in COINS))
m1 = all(res["BTC + ETH"]); m2 = res["OTHER EIGHT"][0] and res["OTHER EIGHT"][1]; print(f"\nMARKS: (1) BTC+ETH higher in both halves and fall no deeper: {m1} {res['BTC + ETH']}  (2) other eight higher in both halves: {m2}\nPASS: {m1 and m2}")
b = pool(COINS, 0); x = pool(COINS, 15); sk = b[~b.t.isin(x.t) | True].merge(x[["coin", "t"]].assign(kept=1), on=["coin", "t"], how="left"); sk = sk[sk.kept.isna()].sort_values("r"); print(f"\nSkipped campaigns: {len(sk)}, each {sk.r.mean():+.3f}, total {sk.r.sum():+.1f}, won {(sk.r > 0).mean():.0%}. Worst three and best two:")
[print(f"    {r_.coin} {r_.t:%d %b %Y %H:%M} result {r_.r:+.2f}") for r_ in list(sk.head(3).itertuples()) + list(sk.tail(2).itertuples())]
