"""Doc 353 - the one stretch the his-panel CoilIgnition book (no order flow) has never been run on: 1 Dec 2025 - 19 Mar 2026.
Docs 352/352a covered 2020-Nov 2025 and 20 Mar-20 Nov 2026. The 5-minute CFD bars in data_nq_cache/nq_5m.csv run 15 Oct 2025 - 3 Dec 2026 and the
1-minute path to 26 Nov 2026, so 1 Dec 2025 - 19 Mar 2026 is untouched. FIXED BEFORE THE RUN: the book exactly as in coil_ignition_his_panel_noflow.py
(nothing changed), indicators warmed up on Nov 2025, trades counted 1 Dec 2025 - 19 Mar 2026. IG cost 1.2 cash hours / 2.2 outside.
PASS = money after IG cost over the stretch. Reported with it: by month, win rate, winner/loser, worst stretch, and the result on the checker's
worst-case within-minute ordering is NOT computed here (the demo book answers that). Money first."""
import sys, glob, numpy as np, pandas as pd
sys.path.insert(0, "src/research"); import coil_ignition_his_panel_noflow as NF
if __name__ == "__main__":
    fs = sorted(set(glob.glob("data_dukas/USATECHIDXUSD_*1m.csv.gz")) | set(glob.glob("data_dukas/USATECHIDXUSD_1m.csv.gz")))
    m1 = pd.concat([pd.read_csv(f, usecols=["ts", "open", "high", "low", "close"], parse_dates=["ts"]) for f in fs]).drop_duplicates("ts").set_index("ts").sort_index(); m1.index = pd.to_datetime(m1.index, utc=True)
    near = pd.read_csv("data_nq_cache/nq_5m.csv", index_col=0, parse_dates=True); near.index = pd.to_datetime(near.index, utc=True)
    x = near[(near.index >= "2025-11-01") & (near.index < "2026-03-20")]; T = NF.run(x, m1, "warm-up incl. (Nov 2025-19 Mar 2026)"); T = T[T.t >= "2025-12-01"]
    ig = T.pts - np.where(T.cash, 1.2, 2.2); eq = ig.cumsum(); w = T.pts[T.pts > 0]; l = T.pts[T.pts <= 0]
    print(f"HOLDOUT 1 Dec 2025-19 Mar 2026: {len(T)} trades, {(T.pts > 0).mean():.0%} won, winner {w.mean():+.1f}, loser {l.mean():+.1f}, gross {T.pts.sum():+.0f}, after IG {ig.sum():+.0f}, worst stretch {(eq - eq.cummax()).min():.0f}")
    print("  by month after IG:", ig.groupby(T.t.dt.strftime("%Y-%m")).sum().round(0).astype(int).to_dict(), "| exits", T.how.value_counts().to_dict(), "| longs", round(ig[T.side == 1].sum()), "shorts", round(ig[T.side == -1].sum()))
    T.to_csv("runs/research/coil_his_panel_noflow_holdout.csv", index=False)
