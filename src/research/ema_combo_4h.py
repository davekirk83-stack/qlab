"""Doc 403 part 2 - the same seven pairings (src/research/ema_combo.py, rules unchanged, bar counts unchanged) on 4-HOUR bars. Registered before the run.
WHY: on 1-hour bars every pairing lost after costs, but the trend/breakout pairings earned +0.06 to +0.22 ATR a trade BEFORE costs in 2020-Oct 2025 and the
spread took 0.10-0.14 ATR. A 4-hour ATR is about twice the 1-hour one, so the same spread costs about half as much per ATR (the lesson of docs 394/399).
Same markets, costs, periods and pass mark as part 1. This is a second look at the same idea, so a pass here is weaker still and is said so."""
import sys, pandas as pd, numpy as np
sys.path.insert(0, "src/research"); import ema_combo as E; from emac_long_history import load, MK
if __name__ == "__main__":
    rows = []
    for k, (sym, cost) in MK.items():
        d = load(sym).resample("4h", label="left", closed="left").agg({"open": "first", "high": "max", "low": "min", "close": "last"}).dropna(); x = E.ind(d)
        for nm, L in E.lines(x).items(): rows += [(nm,) + r for r in E.sim(d, x, L, cost, k)]
    T = pd.DataFrame(rows, columns=["line", "t", "mkt", "side", "R", "G", "pts"]); T["per"] = T.t.map(E.per); T.to_csv("runs/research/ema_combo_4h.csv.gz", index=False)
    for nm, B in T.groupby("line", sort=False):
        s = B.groupby("per").R.sum(); mk = B.groupby("mkt").R.sum()
        print(f"\n{nm}: {len(B)} trades, won {(B.R>0).mean():.0%}, after costs {B.R.mean():+.3f} ATR a trade (before costs {B.G.mean():+.3f})")
        print("   " + " | ".join(f"{p}: n {int((B.per==p).sum())} {B[B.per==p].R.mean():+.3f}/trade sum {s.get(p,0):+.1f} (before costs {B[B.per==p].G.mean():+.3f})" for p in ("U1", "U2", "LY")))
        print("   by market " + ", ".join(f"{k} {v:+.1f}" for k, v in mk.items()) + " | by year " + str(B.R.groupby(B.t.dt.year).sum().round(1).to_dict()) + f" | all three periods positive: {all(s.get(p,0)>0 for p in ('U1','U2','LY'))} | markets positive {int((mk>0).sum())}/4")
