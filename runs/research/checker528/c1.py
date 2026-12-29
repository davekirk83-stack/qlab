"""Check 1: fill audit reproduced from the live trade files."""
import pandas as pd, numpy as np, glob
R = "/home/claude/qlab/runs/"
s = pd.read_csv(R + "ig_live/score_trades.csv"); c = pd.read_csv(R + "ig_live/coil_trades.csv"); n = pd.read_csv(R + "ig_live/noise_trades.csv"); d = pd.read_csv(R + "ig_demo/score_trades.csv")
def summ(x, lab):
    x = x.copy(); x["slip"] = x.side * (x.entry - x.signal_close) if "signal_close" in x else np.nan
    w = x.pts > 0
    print(f"{lab}: n {len(x)} pts {x.pts.sum():+.1f} gbp {x.gbp.sum():+.2f} (pts*size {(x.pts*x['size']).sum():+.3f}) win {w.mean():.1%} avg win {x.pts[w].mean():+.1f} avg loss {x.pts[~w].mean():+.1f} "
          f"| entry slip mean {x.slip.mean():+.2f} median {x.slip.median():+.2f} sd {x.slip.std():.2f} t {x.slip.mean()/x.slip.std()*np.sqrt(len(x)):+.2f} adverse {int((x.slip>0).sum())}/{len(x)} | logged slip col mean {x.entry_slip.astype(float).mean() if 'entry_slip' in x else float('nan'):+.2f} | spread {x.spread.mean() if 'spread' in x else float('nan'):.2f}")
    return x
s = summ(s, "SCORE live"); c = summ(c, "COIL live"); d = summ(d, "SCORE demo (all)"); 
print("noise live: n", len(n), "pts", n.pts.sum().round(1), "gbp", n.gbp.sum().round(2))
print("\nCOIL stop fills: exit_vs_ig_stop by 'how'")
c["evs"] = pd.to_numeric(c.exit_vs_ig_stop, errors="coerce")
print(c.groupby("how").agg(n=("pts", "size"), pts=("pts", "sum"), evs_mean=("evs", "mean"), evs_min=("evs", "min"), evs_max=("evs", "max")).round(2))
c["exslip"] = -c.evs   # sign in file: check: exit - ig_stop times side?
chk = c.side * (c.exit - c.ig_stop); print("file exit_vs_ig_stop == side*(exit-ig_stop):", np.allclose(chk.dropna(), c.evs[chk.notna()], atol=0.11), " mean side*(exit-ig_stop)", chk.mean().round(2), "(negative = filled beyond the stop, worse)")
print("coil slippage cost in points: entry", (c.slip.sum()).round(1), "stop fills", (-chk.sum()).round(1), "-> pounds", ((c.slip.sum() - chk.sum()) * 0.01).round(2))
print("score entry slippage cost in points:", s.slip.sum().round(1), "-> pounds", (s.slip.sum() * 0.01).round(2))
for lab, x in (("SCORE", s), ("COIL", c)):
    x["day"] = x.opened.str[:10]
    g = x.groupby("day").agg(n=("pts", "size"), pts=("pts", "sum"), gbp=("gbp", "sum"), win=("pts", lambda v: (v > 0).mean()), slip=("slip", "mean")).round(2)
    print("\n" + lab + " by day\n", g.to_string()); print("days up", int((g.pts > 0).sum()), "of", len(g), "| trades/day max", g.n.max(), "| worst day pts", g.pts.min(), "best", g.pts.max())
s.to_csv("score_live_enriched.csv", index=False)
