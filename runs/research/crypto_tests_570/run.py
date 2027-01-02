import numpy as np, pandas as pd
src = open("src/research/battery_improve2.py").read(); exec(src[:src.index("SPEC = [")])
CTRL = (0.35, 0.27, 0.11, -0.08)
def split(nm, fn):
    rows = []
    for c in MAIN + UNSEEN:
        x = D[c].get(nm); b = D[c].get("04 prior-day high")
        if x is None: continue
        ok = x["base"].copy()
        if fn is not None: ok &= fn(x["F"], x["SD"])
        kp = greedy(x["K"], x["KX"], ok); K = x["K"][kp]; R = x["R"][kp]; t = x["t"][kp]
        bk = greedy(b["K"], b["KX"], b["base"]); a, z = b["K"][bk], b["KX"][bk]
        inside = np.array([bool(((a <= k) & (k <= z)).any()) for k in K])
        for k, r, tt_, i in zip(K, R, t, inside): rows.append((c, pd.Timestamp(tt_), r, i, c in MAIN))
    return pd.DataFrame(rows, columns=["coin", "t", "R", "inside", "main"])
f = lambda v: f"{len(v):4d} {v.mean():+.2f}R" if len(v) else "   0   n/a"
for nm, fn, lab in (("02 round number", lambda F, s: F["new24"], "Round number at a new 24-hour high"), ("12 bull flag", None, "Bull flag")):
    T = split(nm, fn); late = T.t >= pd.Timestamp("2024-01-01"); S4 = [T.main & ~late, T.main & late, ~T.main, ~T.main & late]
    print(f"\n== {lab}: {len(T)} trades, {T.inside.mean():.0%} inside an open breakout-book trade")
    for tag, m in (("ALL   ", np.ones(len(T), bool)), ("INSIDE", T.inside.values), ("NEW   ", ~T.inside.values)):
        print(f"  {tag} " + " | ".join(f(T.R[s & m]) for s in S4) + f" | total {T.R[m].sum():+.0f}R")
    N = T[~T.inside]; ok = all(len(N.R[s[~T.inside]]) >= 30 and N.R[s[~T.inside]].mean() > 0 for s in S4); beat = sum(N.R[s[~T.inside]].mean() > c for s, c in zip(S4, CTRL))
    print(f"  NEW trades: positive with 30+ in all four: {ok}; above the random-buy control in {beat} of 4 -> {'PASS' if ok and beat >= 3 else 'FAIL'}")
    print("  NEW by year (sum R):", N.groupby(N.t.dt.year).R.sum().round(0).astype(int).to_dict(), "| winners", f"{(N.R > 0).mean():.0%}", "| total without the 10 best trades:", round(N.R.sort_values().iloc[:-10].sum()), "R | a year:", round(len(N) / 6.9))
    N.to_csv(f"runs/research/crypto_tests_570/new_{nm[:2]}.csv", index=False)
