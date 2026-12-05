"""Doc 352 part 2 - the trend gate, confirmed on years its gate split has not been looked at.
Doc 352 part 1 (ad_gates_logger.py): by the fixed rule NO gate was adopted (the trend gate's gap was +0.64 in 2020-21 and +1.19 in 2022-23; the rule
needed +1.0 in both). But the trend gate is the only one with the same sign in every period seen (also +3.57 in Apr-Nov 2026); coil, breakout,
range expansion, evening and flow all flip sign between periods. 2024-Nov 2025 has NOT been split by gate. So, fixed now, one test only:
  BOOK = price-only ignition entry + trend gate (close beyond EMA36 and EMA72, EMA36 beyond EMA72, on the signal's side) + his exit (50 / +30 / 10,
  scaled to price), one position, 8 a day, 3-bar cooloff, -200 day stop.
  CONFIRMATION PERIOD = 1 Jan 2024 - 30 Nov 2025. PASS = money after IG cost (1.2 cash hours / 2.2 outside) over the period AND in each of 2024 and 2025.
  Apr-Nov 2026 and 2020-23 shown beside it, labelled as already seen. Money first. Not final until an independent checker has rebuilt it."""
import glob, sys, numpy as np, pandas as pd
sys.path.insert(0, "src/research"); import ad_flow_ignition_v2 as V, ad_gates_logger as G
if __name__ == "__main__":
    fs = sorted(set(glob.glob("data_dukas/USATECHIDXUSD_*1m.csv.gz")) | set(glob.glob("data_dukas/USATECHIDXUSD_1m.csv.gz")))
    m1 = pd.concat([pd.read_csv(f, usecols=["ts", "open", "high", "low", "close"], parse_dates=["ts"]) for f in fs]).drop_duplicates("ts").set_index("ts").sort_index(); m1.index = pd.to_datetime(m1.index, utc=True)
    hist = pd.concat([pd.read_csv(f, index_col=0, parse_dates=True) for f in sorted(glob.glob("data_nq_cache/nq_5m_20*.csv.gz"))]); hist.index = pd.to_datetime(hist.index, utc=True); hist = hist[~hist.index.duplicated()].sort_index(); hist = hist[hist.index < "2025-12-01"]
    t = pd.read_csv("data_nq_cache/nq_true_delta_5m.csv.gz"); t["ts"] = pd.to_datetime(t.ts_recv, utc=True); t = t.set_index("ts")
    def run(d):
        F = G.feats(d.drop(columns=[c for c in ("buy", "sell") if c in d.columns], errors="ignore")); sg = F.sg.values.copy(); sg[~F.htf.values.astype(bool)] = 0; return V.simulate(d, sg, m1, True)
    T = run(hist); y = T.t.dt.year; C = T[T.t >= "2024-01-01"]
    V.rep(C, "CONFIRMATION 2024-Nov 2025, trend-gated book"); print("   by year after IG:", {int(k): int((C.pts - C.ig)[C.t.dt.year == k].sum()) for k in (2024, 2025)}, "| by year gross:", {int(k): int(C.pts[C.t.dt.year == k].sum()) for k in (2024, 2025)})
    S = T[T.t < "2024-01-01"]; V.rep(S, "already seen 2020-23"); print("   by year after IG:", {int(k): int((S.pts - S.ig)[S.t.dt.year == k].sum()) for k in sorted(S.t.dt.year.unique())})
    T6 = run(t); V.rep(T6, "already seen Apr-Nov 2026"); print("   by month after IG:", (T6.pts - T6.ig).groupby(T6.t.dt.strftime("%Y-%m")).sum().round(0).astype(int).to_dict())
    HIS = ["2026-07-31", "2026-08-18", "2026-08-26", "2026-09-21", "2026-09-23", "2026-09-25", "2026-10-05", "2026-10-07", "2026-10-08", "2026-10-12", "2026-10-13", "2026-10-15", "2026-10-16", "2026-10-19", "2026-11-05"]
    by = T6.groupby("day").pts.sum(); ours = [by.get(pd.Timestamp(k).date(), 0.0) for k in HIS]; print(f"   his 15 posted days: ours {sum(ours):+.0f} (his +3054), positive on {sum(o > 0 for o in ours)}; our average active day {by.mean():+.1f}")
    T.to_csv("runs/research/ad_gates_htf_hist.csv", index=False); T6.to_csv("runs/research/ad_gates_htf_2026.csv", index=False)
