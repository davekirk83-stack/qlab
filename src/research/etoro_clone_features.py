"""Doc 327 - cloning eToro's two Nasdaq traders with a real per-trade edge (doc 326): Tight-Stops and JayEagle. Step 1: the market state at every entry.
1-minute Dukascopy US Tech 100 / Wall Street (data_dukas), UTC. For each position: New York time, move over the prior 15 min / 1 h / 4 h / 24 h in the trade's
direction, place in the prior 24 h and 5-day range, distance from the prior 24 h low/high, then what happened: result, hold, worst and best open result (MAE / MFE)."""
import glob, numpy as np, pandas as pd
def load(pref):
    fs = sorted(glob.glob(f"data_dukas/{pref}_*1m.csv.gz")) + sorted(glob.glob(f"data_dukas/{pref}_1m.csv.gz"))
    d = pd.concat([pd.read_csv(f, usecols=["ts", "open", "high", "low", "close"], parse_dates=["ts"]) for f in fs]).drop_duplicates("ts").set_index("ts").sort_index(); d.index = pd.to_datetime(d.index, utc=True); return d[d.index >= "2025-11-01"]
M = {"NSDQ100": load("USATECHIDXUSD"), "DJ30": load("USA30IDXUSD")}
for k, d in M.items(): print(k, len(d), d.index[0], d.index[-1])
P = pd.read_csv("data_etoro/positions.csv.gz"); P["t0"] = pd.to_datetime(P.t0, utc=True, format="ISO8601"); P["t1"] = pd.to_datetime(P.t1, utc=True, format="ISO8601")
rows = []
for r in P[P.user.isin(["Tight-Stops", "JayEagle"]) & P.sym.isin(M)].itertuples():
    d = M[r.sym]; pre = d[(d.index < r.t0.floor("min")) & (d.index >= r.t0 - pd.Timedelta(days=8))]
    if len(pre) < 3000 or (r.t0 - pre.index[-1]) > pd.Timedelta(minutes=10): continue
    px = pre.close.iloc[-1]; s = r.side; k = r.OpenRate / px                                   # k: eToro level vs Dukascopy level (should be ~1)
    def mv(mins):
        w = pre[pre.index >= r.t0 - pd.Timedelta(minutes=mins)]; return s * (px / w.open.iloc[0] - 1) * 1e4 if len(w) else np.nan
    d1 = pre[pre.index >= r.t0 - pd.Timedelta(hours=24)]; d5 = pre[pre.index >= r.t0 - pd.Timedelta(days=5)]
    dur = d[(d.index >= r.t0.floor("min")) & (d.index <= r.t1)]; ny = r.t0.tz_convert("America/New_York")
    mae = (s * (dur.low.min() / px - 1) if s > 0 else s * (dur.high.max() / px - 1)) * 1e4 if len(dur) else np.nan; mfe = (s * (dur.high.max() / px - 1) if s > 0 else s * (dur.low.min() / px - 1)) * 1e4 if len(dur) else np.nan
    rows.append(dict(user=r.user, sym=r.sym, side=s, t0=r.t0, ny_hour=ny.hour + ny.minute / 60, dow=ny.dayofweek, bp=r.bp, hold_h=r.hold_h, reason=r.CloseReason, lev=r.Leverage, k=k,
        mv15=mv(15), mv60=mv(60), mv4h=mv(240), mv24h=mv(1440), pos24=(px - d1.low.min()) / (d1.high.max() - d1.low.min()), pos5d=(px - d5.low.min()) / (d5.high.max() - d5.low.min()),
        from_low24_bp=(px / d1.low.min() - 1) * 1e4, from_high24_bp=(px / d1.high.max() - 1) * 1e4, rng24_bp=(d1.high.max() / d1.low.min() - 1) * 1e4, mae=mae, mfe=mfe))
F = pd.DataFrame(rows); F.to_csv("data_etoro/clone_features.csv", index=False); pd.set_option("display.width", 250)
print("matched", len(F), "| price level ratio eToro/Dukascopy median", F.k.median().round(4))
for u in ("Tight-Stops", "JayEagle"):
    for sym in M:
        g = F[(F.user == u) & (F.sym == sym)]
        if len(g) < 15: continue
        L = g[g.side > 0]; print(f"\n=== {u} {sym}: n {len(g)} long {len(L)} | win {np.mean(g.bp > 0) * 100:.0f}% mean {g.bp.mean():+.1f}bp median {g.bp.median():+.1f} | hold median {g.hold_h.median():.1f}h (p25 {g.hold_h.quantile(.25):.1f}, p75 {g.hold_h.quantile(.75):.1f})")
        print(f"  entry NY hour quartiles {L.ny_hour.quantile([.1, .25, .5, .75, .9]).round(1).tolist()} | weekdays {L.dow.value_counts().sort_index().to_dict()}")
        print("  LONG entries, medians: prior 15m %+.0f  1h %+.0f  4h %+.0f  24h %+.0f bp | place in 24h range %.2f, 5d %.2f | above 24h low %+.0f bp, below 24h high %+.0f bp (24h range %.0f)" % (L.mv15.median(), L.mv60.median(), L.mv4h.median(), L.mv24h.median(), L.pos24.median(), L.pos5d.median(), L.from_low24_bp.median(), L.from_high24_bp.median(), L.rng24_bp.median()))
        print("  share of longs after a fall: 1h<0 %.0f%%  4h<0 %.0f%%  24h<0 %.0f%% | in bottom third of 24h range %.0f%% | within 20bp of the 24h low %.0f%%" % ((L.mv60 < 0).mean() * 100, (L.mv4h < 0).mean() * 100, (L.mv24h < 0).mean() * 100, (L.pos24 < 1 / 3).mean() * 100, (L.from_low24_bp < 20).mean() * 100))
        print(f"  during the trade: worst open result median {g.mae.median():+.0f}bp (p10 {g.mae.quantile(.1):+.0f}), best {g.mfe.median():+.0f}bp | exits: by hand {np.mean(g.reason == 0) * 100:.0f}% take-profit {np.mean(g.reason == 5) * 100:.0f}% stop {np.mean(g.reason == 1) * 100:.0f}% | take-profit results {g[g.reason == 5].bp.round(0).value_counts().head(5).to_dict()}")
        for lab, m in (("fell >1% in 24h", L.mv24h < -100), ("fell 0-1%", (L.mv24h >= -100) & (L.mv24h < 0)), ("rose in 24h", L.mv24h >= 0)):
            x = L[m]; print(f"    longs when market {lab}: n {len(x)} win {np.mean(x.bp > 0) * 100 if len(x) else 0:.0f}% mean {x.bp.mean() if len(x) else 0:+.1f}bp hold {x.hold_h.median() if len(x) else 0:.1f}h")
