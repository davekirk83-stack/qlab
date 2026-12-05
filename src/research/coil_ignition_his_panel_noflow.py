"""Doc 352 part 4 - his-panel CoilIgnition WITHOUT the order-flow condition, so it can run on IG, and on years it has never seen.
Part 3 (coil_ignition_his_panel.py, committed before it ran): with the inputs he actually used, the study made +3,012 pts gross / +1,597 after IG cost
on true order flow, Apr-Nov 2026 - 697 trades, 3.5 a day, 56% won, +46.7 / -49.8 (his January sheet: 4.5 a day, 55% won, +50 / -44). PASSED its mark.
IG gives no buy/sell volume. So, FIXED BEFORE THIS RUN: the same settings with the delta-share condition removed (everything else identical: ATR 20,
5-bar coil <= 4 ATR, expansion >= 1.25, close in the right half, break of the 5-bar range, trend gate EMA 36/72 on, range-expansion 1.3 on,
stop 50, trail arms +47, trails 27.5, no target, no time stop, 5 a day, 5-bar cooloff, flat 15:55 NY). Fixed points, as he tests it.
PERIODS: (a) Apr-Nov 2026 on the same bars as part 3, to measure what dropping flow costs; (b) 2024-Nov 2025, the years he tests, unseen by this
rule; (c) 2020-23 for the record (NQ at 9,000-16,000, so 50 fixed points is a much wider stop there - labelled, not judged).
PASS to build a demo book: money after IG cost in (a) AND in (b), and in each of 2024 and 2025. Money first. Not final until independently rebuilt."""
import glob, sys, numpy as np, pandas as pd
sys.path.insert(0, "src/research"); import coil_ignition_his_panel as HP
CE = HP.CE
def run(d, m1, lab, split=None):
    F = CE.features(d, -1.0); K = F[F.core != 0]; mask = (K.pHTF & K.pR).values; s = np.zeros(len(F), int); s[F.index.get_indexer(K.index[mask])] = K.core[mask].values
    T = CE.simulate(F, s, m1); days = len(set(F.index.tz_convert(CE.TZ).date[F.index.dayofweek < 5])); CE.rep(T, lab, days)
    ig = T.pts - np.where(T.cash, 1.2, 2.2); eq = ig.cumsum(); print(f"     worst stretch after IG {(eq - eq.cummax()).min():.0f} pts; by year after IG {ig.groupby(T.t.dt.year).sum().round(0).astype(int).to_dict()}; gross by year {T.pts.groupby(T.t.dt.year).sum().round(0).astype(int).to_dict()}")
    return T
if __name__ == "__main__":
    fs = sorted(set(glob.glob("data_dukas/USATECHIDXUSD_*1m.csv.gz")) | set(glob.glob("data_dukas/USATECHIDXUSD_1m.csv.gz")))
    m1 = pd.concat([pd.read_csv(f, usecols=["ts", "open", "high", "low", "close"], parse_dates=["ts"]) for f in fs]).drop_duplicates("ts").set_index("ts").sort_index(); m1.index = pd.to_datetime(m1.index, utc=True)
    t = pd.read_csv("data_nq_cache/nq_true_delta_5m.csv.gz", index_col=0, parse_dates=True); t.index = pd.to_datetime(t.index, utc=True); t["delta"] = t.buy - t.sell
    Ta = run(t, m1, "(a) Apr-Nov 2026, no flow"); Ta.to_csv("runs/research/coil_his_panel_noflow_2026.csv", index=False)
    hist = pd.concat([pd.read_csv(f, index_col=0, parse_dates=True) for f in sorted(glob.glob("data_nq_cache/nq_5m_20*.csv.gz"))]); hist.index = pd.to_datetime(hist.index, utc=True); hist = hist[~hist.index.duplicated()].sort_index(); hist = hist[hist.index < "2025-12-01"]
    Tb = run(hist[hist.index >= "2023-12-20"], m1, "(b) 2024-Nov 2025, no flow (unseen)"); Tb.to_csv("runs/research/coil_his_panel_noflow_2024_25.csv", index=False)
    run(hist[hist.index < "2024-01-01"], m1, "(c) 2020-23, no flow, fixed points (for the record)")
