"""Doc 473 (26 Dec 2026) - Coil: which TRUE order-flow readings separate its winners from its losers?  (AuclairsDad standing task; DK 26 Dec:
"I still think we need a daily earner like Auclair's dad does. We must crack it.")
What is already known (docs 352, 360): his delta-share condition (>= 0.05 on the bar's side) on true CME flow lifts the price-only book from
+1.3 to +2.3 points a trade after IG cost (Apr-20 Nov 2026), 55% -> 56% won. His sheets show +7 to +8. So delta share alone is not the gap.
THIS RUN (his own method: interrogate the fill log): take every trade of the PRICE-ONLY live rule (coil_ignition_his_panel_noflow: both gates on,
stop 50 / arm 47 / trail 27.5, 5 a day) on the true-flow window and tag it with flow readings known at the signal bar's close:
  ds     delta share of the signal bar on the trade's side                       (his min 0.05)
  ratio  aggressor ratio on the trade's side: buy/sell for a long, sell/buy for a short   (his raw conviction 1.19)
  cd5    net delta over the 5 coil bars before the signal, on the trade's side, as a share of their volume  (flow while it coiled)
  cd20   the same over 20 bars                                                    (the wider flow trend)
  vsurge signal-bar volume / average of the previous 20                           (his activity surge)
  eff    his efficiency reading (price move per unit of abnormal delta)
  absorb previous 5 bars: |net delta| share high while price range small = absorption against the trade (delta on the trade's side but price did not go)
FIXED BEFORE THE RUN. Periods: H1 = 1 Apr-31 Jul 2026, H2 = 1 Aug-20 Nov 2026; March 2026 (79 trades) shown beside as a small unseen extra.
For each reading: trades cut into thirds on the WHOLE window's cut points; points a trade after IG cost (1.2 cash hours / 2.2 otherwise) and % won per third.
LEAD = top third minus bottom third has the same sign in H1, H2 and March, and dropping the worse outer third raises points a trade in H1 and in H2.
A lead changes nothing on IG (IG has no order flow, doc 360): it is the number behind the question of a live CME feed. Not final until independently rebuilt."""
import glob, sys, numpy as np, pandas as pd
sys.path.insert(0, "src/research"); import coil_ignition_his_panel as HP
CE = HP.CE; out = []
def P(*a):
    s = " ".join(str(x) for x in a); print(s); out.append(s)
def load(f):
    t = pd.read_csv(f, index_col=0, parse_dates=True); t.index = pd.to_datetime(t.index, utc=True); t["delta"] = t.buy.astype("int64") - t.sell.astype("int64"); return t
def trades(t, m1):
    F = CE.features(t, -1.0); K = F[F.core != 0]; mask = (K.pHTF & K.pR).values; s = np.zeros(len(F), int); s[F.index.get_indexer(K.index[mask])] = K.core[mask].values
    T = CE.simulate(F, s, m1); S = pd.Series
    buy, sell, vol, dl = (t[k].astype(float) for k in ("buy", "sell", "vol", "delta")); rng = (t.high - t.low).astype(float)
    X = pd.DataFrame(index=t.index)
    X["dsr"] = (dl / vol.where(vol > 0)).fillna(0); X["lr"] = np.log((buy + 1) / (sell + 1))
    X["cd5"] = (dl.rolling(5).sum() / vol.rolling(5).sum()).shift(1); X["cd20"] = (dl.rolling(20).sum() / vol.rolling(20).sum()).shift(1)
    X["vsurge"] = vol / vol.rolling(20).mean().shift(1); X["eff"] = F.eff
    X["rng5"] = ((t.high.rolling(5).max() - t.low.rolling(5).min()) / F.atr).shift(1)
    sb = (T.t - pd.Timedelta(minutes=5)).dt.floor("5min"); x = X.reindex(pd.DatetimeIndex(sb)); x.index = T.index   # plumbing fix after the first run printed all-NaN (tz dropped by .values); no rule changed
    T["ds"] = x.dsr * T.side; T["ratio"] = np.exp(x.lr * T.side); T["cd5"] = x.cd5 * T.side; T["cd20"] = x.cd20 * T.side; T["vsurge"] = x.vsurge; T["eff"] = x.eff
    T["absorb"] = T.cd5 / x.rng5      # flow on the trade's side per unit of range already travelled: high = pressure that has not moved price yet
    T["ig"] = T.pts - np.where(T.cash, 1.2, 2.2); return T
if __name__ == "__main__":
    fs = sorted(set(glob.glob("data_dukas/USATECHIDXUSD_*1m.csv.gz")) | set(glob.glob("data_dukas/USATECHIDXUSD_1m.csv.gz")))
    m1 = pd.concat([pd.read_csv(f, usecols=["ts", "open", "high", "low", "close"], parse_dates=["ts"]) for f in fs]).drop_duplicates("ts").set_index("ts").sort_index(); m1.index = pd.to_datetime(m1.index, utc=True)
    T = trades(load("data_nq_cache/nq_true_delta_5m.csv.gz"), m1); M = trades(load("data_nq_cache/nq_true_delta_5m_2026q1.csv.gz"), m1)
    T.to_csv("runs/research/coil_flow_log_trades.csv", index=False)
    h1 = T.t < "2026-08-01"; st = lambda g: f"{g.ig.mean():+5.1f} ({100 * (g.pts > 0).mean():.0f}%, n {len(g)})"
    P(f"Price-only live rule on the true-flow window: all {st(T)} | H1 {st(T[h1])} | H2 {st(T[~h1])} | March {st(M)}")
    FE = ["ds", "ratio", "cd5", "cd20", "vsurge", "eff", "absorb"]; leads = []
    P("\nreading  third      whole window         H1 Apr-Jul           H2 Aug-Nov           March")
    for f in FE:
        q1, q2 = T[f].quantile([1 / 3, 2 / 3]); cut = lambda D: np.where(D[f] <= q1, 0, np.where(D[f] <= q2, 1, 2))
        T["_b"] = cut(T); M["_b"] = cut(M)
        for b, nm in enumerate(("low", "mid", "high")):
            P(f"{f:7s}  {nm:4s}  " + "   ".join(f"{st(D[D._b == b]):20s}" for D in (T, T[h1], T[~h1], M)) + (f"   cuts {q1:.3f} / {q2:.3f}" if b == 0 else ""))
        gap = [D[D._b == 2].ig.mean() - D[D._b == 0].ig.mean() for D in (T[h1], T[~h1], M)]
        same = all(g > 0 for g in gap) or all(g < 0 for g in gap); drop = 0 if gap[0] > 0 else 2
        keep = [D[D._b != drop].ig.mean() - D.ig.mean() for D in (T[h1], T[~h1], M)]; ok = same and keep[0] > 0 and keep[1] > 0
        P(f"         high-low gap H1 {gap[0]:+.1f}, H2 {gap[1]:+.1f}, March {gap[2]:+.1f} | dropping the {'low' if drop == 0 else 'high'} third changes points a trade by H1 {keep[0]:+.1f}, H2 {keep[1]:+.1f}, March {keep[2]:+.1f} -> {'LEAD' if ok else 'no'}")
        if ok: leads.append((f, drop, q1, q2))
    P("\nHis literal gates on these trades (true flow):")
    for nm, m_, mm in (("delta share >= 0.05", T.ds >= 0.05, M.ds >= 0.05), ("ratio >= 1.19", T.ratio >= 1.19, M.ratio >= 1.19), ("both", (T.ds >= 0.05) & (T.ratio >= 1.19), (M.ds >= 0.05) & (M.ratio >= 1.19))):
        P(f"  {nm:20s} pass: all {st(T[m_])} H1 {st(T[h1 & m_])} H2 {st(T[~h1 & m_])} March {st(M[mm])} | fail: all {st(T[~m_])} H1 {st(T[h1 & ~m_])} H2 {st(T[~h1 & ~m_])} March {st(M[~mm])}")
    if leads:
        P("\nAll leads applied together (trade kept only if it is outside every dropped third):")
        k = np.ones(len(T), bool); km = np.ones(len(M), bool)
        for f, drop, q1, q2 in leads:
            k &= (T[f] > q1) if drop == 0 else (T[f] <= q2); km &= (M[f] > q1) if drop == 0 else (M[f] <= q2)
        P(f"  kept: all {st(T[k])} H1 {st(T[h1 & k])} H2 {st(T[~h1 & k])} March {st(M[km])} | dropped: all {st(T[~k])} March {st(M[~km])}")
        P("  (the skipped trades are not replaced by later ones here - a quick read; a full re-simulation is the next step if this holds)")
    else: P("\nNo reading met the LEAD mark.")
    open("runs/research/coil_flow_log.txt", "w").write("\n".join(out) + "\n")
