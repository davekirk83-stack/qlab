"""Doc 326 - how eToro's profitable index traders trade (public closed positions since 1 Dec 2025, data_etoro/). Same account type as IG (index CFDs, leverage).
Per closed position: move in the trade's direction in bp = side * (close/open - 1) (unlevered, comparable with our books), hold, leverage, close reason.
EPISODES = positions in one instrument and direction that overlap in time (a built position): number of clips, how long the build took, whether later clips were
at better or worse prices, how the exit was spread. Output data_etoro/positions.csv.gz, episodes.csv.gz, trader_summary.csv."""
import glob, numpy as np, pandas as pd
I = pd.read_csv("data_etoro/instruments.csv").set_index("InstrumentID"); S = pd.read_csv("data_etoro/selected.csv").set_index("CustomerId"); P = []
for f in glob.glob("data_etoro/hist_*.csv.gz"):
    try: d = pd.read_csv(f)
    except Exception: continue
    if len(d) < 30: continue
    P.append(d)
P = pd.concat(P); P = P[P.MirrorID == 0].copy(); P["t0"] = pd.to_datetime(P.OpenDateTime, utc=True, format="ISO8601"); P["t1"] = pd.to_datetime(P.CloseDateTime, utc=True, format="ISO8601")
P["side"] = np.where(P.IsBuy, 1, -1); P["bp"] = P.side * (P.CloseRate / P.OpenRate - 1) * 1e4; P["hold_h"] = (P.t1 - P.t0).dt.total_seconds() / 3600
P["sym"] = P.InstrumentID.map(I.SymbolFull); P["typ"] = P.InstrumentID.map(I.InstrumentTypeID); P["user"] = P.CID.map(S.UserName)
P.to_csv("data_etoro/positions.csv.gz", index=False); print("traders", P.CID.nunique(), "positions", len(P), "| by type", P.typ.value_counts().to_dict())
print("top instruments:", P.sym.value_counts().head(12).to_dict()); print("close reasons:", P.CloseReason.value_counts().to_dict())
E = []
for (cid, ins, side), g in P.sort_values("t0").groupby(["CID", "InstrumentID", "side"]):
    cur = []; end = None
    for r in g.itertuples():
        if cur and r.t0 > end: E.append(cur); cur = []; end = None
        cur.append(r); end = r.t1 if end is None else max(end, r.t1)
    if cur: E.append(cur)
rows = []
for ep in E:
    o = np.array([x.OpenRate for x in ep]); s = ep[0].side; t0 = min(x.t0 for x in ep); t1 = max(x.t1 for x in ep); rel = s * (o / o[0] - 1) * 1e4
    rows.append(dict(CID=ep[0].CID, user=ep[0].user, sym=ep[0].sym, typ=ep[0].typ, side=s, t0=t0, clips=len(ep), hold_h=(t1 - t0).total_seconds() / 3600,
        build_h=(max(x.t0 for x in ep) - t0).total_seconds() / 3600, bp=np.mean([x.bp for x in ep]), first_bp=ep[0].bp, lev=np.median([x.Leverage for x in ep]),
        adds_against=np.mean(rel[1:] < 0) * 100 if len(ep) > 1 else np.nan, span_bp=(rel.min() if len(ep) > 1 and abs(rel.min()) > abs(rel.max()) else rel.max()) if len(ep) > 1 else 0.0,
        exit_times=len({x.t1.floor("min") for x in ep}), exit_h=(t1 - min(x.t1 for x in ep)).total_seconds() / 3600, worst_clip=min(x.bp for x in ep), best_clip=max(x.bp for x in ep), hour=t0.hour))
X = pd.DataFrame(rows); X.to_csv("data_etoro/episodes.csv.gz", index=False); pd.set_option("display.width", 260)
def summ(g):
    w = g[g.bp > 0]; l = g[g.bp <= 0]; m = g[g.clips > 1]
    return pd.Series(dict(episodes=len(g), win=len(w) / len(g) * 100, avg_win_bp=w.bp.mean(), avg_loss_bp=l.bp.mean(), exp_bp=g.bp.mean(), med_hold_h=g.hold_h.median(), hold_win_h=w.hold_h.median(), hold_loss_h=l.hold_h.median(),
        long_pct=(g.side > 0).mean() * 100, lev=g.lev.median(), multi_clip_pct=len(m) / len(g) * 100, clips_when_multi=m.clips.median() if len(m) else np.nan, adds_against=m.adds_against.median() if len(m) else np.nan,
        span_bp=m.span_bp.median() if len(m) else np.nan, build_h=m.build_h.median() if len(m) else np.nan, staggered_exit_pct=(m.exit_times > 1).mean() * 100 if len(m) else np.nan, top=g.sym.value_counts().index[0], top_share=g.sym.value_counts(normalize=True).iloc[0] * 100))
T = X.groupby("user").apply(summ); T["gain_1y"] = S.set_index("UserName").Gain.reindex(T.index); T["ddown"] = S.set_index("UserName").PeakToValley.reindex(T.index); T.to_csv("data_etoro/trader_summary.csv")
print("\nepisodes", len(X), "traders", len(T)); print(T.sort_values("gain_1y", ascending=False).round(1).head(40).to_string())
print("\nMEDIAN TRADER:"); print(T.drop(columns=["top"]).median().round(1).to_string())
ix = X[X.typ == 4]; print("\nINDEX episodes", len(ix), "| single-clip", (ix.clips == 1).sum(), "multi", (ix.clips > 1).sum())
for lab, g in (("single clip", ix[ix.clips == 1]), ("2-4 clips", ix[(ix.clips > 1) & (ix.clips <= 4)]), ("5+ clips", ix[ix.clips >= 5])):
    print(f"  {lab}: n {len(g)} win {np.mean(g.bp > 0) * 100:.0f}% mean {g.bp.mean():+.1f}bp median {g.bp.median():+.1f} hold {g.hold_h.median():.1f}h adds against {g.adds_against.median():.0f}% span {g.span_bp.median():+.0f}bp build {g.build_h.median():.1f}h worst clip {g.worst_clip.median():+.0f}")
for sym in ("NSDQ100", "SPX500", "GER40", "DJ30", "UK100"):
    g = X[X.sym == sym]
    if len(g): w = g[g.bp > 0]; l = g[g.bp <= 0]; print(f"  {sym}: episodes {len(g)} traders {g.user.nunique()} win {len(w) / len(g) * 100:.0f}% avg win {w.bp.mean():+.0f}bp avg loss {l.bp.mean():+.0f}bp mean {g.bp.mean():+.1f}bp hold win/loss {w.hold_h.median():.1f}/{l.hold_h.median():.1f}h long {np.mean(g.side > 0) * 100:.0f}% lev {g.lev.median():.0f}")
print("index entry hour UTC:", ix.hour.value_counts().sort_index().to_dict())
