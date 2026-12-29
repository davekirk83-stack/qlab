import sys; sys.path.insert(0, "/home/claude/qlab/runs/research/checker523"); sys.dont_write_bytecode = True
from eng import *
D = {c: to15(load5(c).loc["2024":"2026"]) for c in COINS}; PP = {c: prep(D[c]) for c in COINS}
def allc(**kw): return pd.concat([run(PP[c], PP[c]["g"] >= 0.02, **kw).assign(coin=c) for c in COINS], ignore_index=True)
J = allc(); tot = 0.0; n = 0
for c in COINS:
    P = PP[c]
    for r_ in J[(J.coin == c) & (J.why == "vwap")].itertuples():
        k = r_.i + 1 + r_.bars
        if P["O"][k] > P["vw"][k - 1]: n += 1; tot += (P["O"][k] / P["vw"][k - 1] - 1) * 100 + 0.14
print(f"exits credited with an open above the resting sell: {n}; if instead filled at the VWAP level and charged taker: total changes by -{tot:.1f}% (of +181%)")
dd = J.groupby(J.t.dt.normalize()).r.agg(["sum", "size"]); 
for lo, hi in ((1, 1), (2, 2), (3, 4), (5, 99)):
    g = dd[(dd["size"] >= lo) & (dd["size"] <= hi)]; print(f"days with {lo}-{hi} trades: {len(g)} days, {g['size'].sum()} trades, total {g['sum'].sum():+.0f}%, mean a trade {g['sum'].sum() / g['size'].sum():+.3f}%")
for hs in (6, 8):
    T = allc(hard=hs); d2 = T.groupby(T.t.dt.normalize()).r.agg(["sum", "size"]).sort_values("sum").head(3); print(f"hard stop {hs}A worst days:\n", d2.to_string()); print("  LTC 10 Oct 2025 under this stop:", T[(T.coin == "LTC") & (T.t.dt.strftime("%Y-%m-%d") == "2025-10-10")][["t", "r", "why", "bars"]].to_string(index=False)); print("  pot worst fall:", round(((T.groupby(T.t.dt.normalize()).r.sum() / 10).cumsum() - (T.groupby(T.t.dt.normalize()).r.sum() / 10).cumsum().cummax()).min(), 1))
# by year for fills in first 5 minutes v later (from 5m file)
F = pd.read_csv("judged_5m.csv", parse_dates=["t"]); print("5m engine by fill sub-bar and year:\n", F.groupby([F.t.dt.year, "sub"]).r.agg(["size", "mean"]).round(3).to_string())
# build-period day clustering for comparison
