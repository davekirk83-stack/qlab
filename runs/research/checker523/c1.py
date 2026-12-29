import sys; sys.path.insert(0, "/home/claude/qlab/runs/research/checker523"); sys.dont_write_bytecode = True
from eng import *
D5 = {c: load5(c) for c in COINS}; D = {c: to15(D5[c]) for c in COINS}
print("data span:", {c: (str(D[c].index[0])[:10], str(D[c].index[-1])[:16], len(D[c])) for c in ("BTC", "LTC")})
for c in COINS:
    b = D5[c].loc["2021":]; gaps = (b.index.to_series().diff().dt.total_seconds() > 300).sum(); print(c, "5m rows", len(b), "gaps", gaps, "15m rows", len(D[c]), "expected", int((D[c].index[-1] - D[c].index[0]).total_seconds() / 900) + 1)
def allc(a, b, gain=0.02, notup=False, **kw):
    out = []
    for c in COINS:
        P = prep(D[c][a:b]); m = (P["g"] <= 0) if notup else (P["g"] >= gain); out.append(run(P, m, **kw).assign(coin=c))
    return pd.concat(out, ignore_index=True)
print("\nCHECK 1 - BUILD 2021-23 grid (own code)"); best = None
for gain in (0.01, 0.02):
    for depth in (1.0, 1.5, 2.5):
        for stopk in (0, 12):
            T = allc("2021", "2023", gain, depth=depth, stopk=stopk); t = mt(T); print(f"  up {gain:.0%} depth {depth} stop {stopk:2d}: {st(T)} | " + ", ".join(f"{k} {v}" for k, v in T.why.value_counts().items()) + f" | coins up {(T.groupby('coin').r.sum() > 0).sum()}/10", flush=True)
            if len(T) >= 300 and (best is None or t > best[0]): best = (t, gain, depth, stopk)
print("  best by monthly t (>=300 trades):", best)
T = allc("2021", "2023"); print("  frozen build by year: " + " | ".join(f"{y} {g.r.sum():+.0f}% ({len(g)})" for y, g in T.groupby(T.t.dt.year))); print("  build control not-up:", st(allc("2021", "2023", notup=True)))
J = allc("2024", "2026"); print("\nJUDGED 2024-26:", st(J)); print("  control not-up:", st(allc("2024", "2026", notup=True)))
print("  by coin: " + " | ".join(f"{c} {g.r.mean():+.3f}% ({len(g)})" for c, g in J.groupby("coin", sort=False))); print("  by year: " + " | ".join(f"{y} {g.r.sum():+.0f}% ({len(g)})" for y, g in J.groupby(J.t.dt.year))); print("  by exit: " + " | ".join(f"{k}: {len(g)} at {g.r.mean():+.2f}%" for k, g in J.groupby("why")))
O = pd.read_csv(ROOT + "runs/research/maps/vwap_dip_judged.csv"); O["t"] = pd.to_datetime(O.t)
M = J.merge(O, on=["coin", "t"], how="outer", suffixes=("", "_o"), indicator=True); print("  trade-by-trade v owner's csv:", M._merge.value_counts().to_dict(), "max |r diff|", float((M.r - M.r_o).abs().max()))
print("  worst:", J.sort_values("r").head(3)[["coin", "t", "r", "why", "bars"]].to_string(index=False))
J.to_csv("/home/claude/qlab/runs/research/checker523/judged_mine.csv", index=False)
# indicators on full history rather than sliced (A warm-up): effect
out = []
for c in COINS:
    P = prep(D[c]); m = (P["g"] >= 0.02) & (P["idx"] >= pd.Timestamp("2024-01-01", tz="UTC")); out.append(run(P, m).assign(coin=c))
print("  judged with indicators warmed on full history:", st(pd.concat(out)))
