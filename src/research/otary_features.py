"""Doc 328 - OTARY123 (eToro, Nasdaq specialist; years 2021-26: +21, -4, +39, +18, +33, +23%): the market state at each of his visible NSDQ100 positions
(data_etoro/full_OTARY123.csv.gz, Sept 2025-Dec 2026) against Dukascopy US Tech 100 1-minute data. Same measures as doc 327, plus how he builds and exits."""
import glob, numpy as np, pandas as pd
fs = sorted(set(glob.glob("data_dukas/USATECHIDXUSD_*1m.csv.gz")))
d = pd.concat([pd.read_csv(f, usecols=["ts", "open", "high", "low", "close"], parse_dates=["ts"]) for f in fs]).drop_duplicates("ts").set_index("ts").sort_index(); d.index = pd.to_datetime(d.index, utc=True); d = d[d.index >= "2025-08-01"]
dc = d.close.resample("1D").last().dropna(); ma = {n: dc.rolling(n).mean() for n in (5, 20, 50)}
P = pd.read_csv("data_etoro/full_OTARY123.csv.gz"); P = P[P.InstrumentID == 28].copy(); P["t0"] = pd.to_datetime(P.OpenDateTime, utc=True, format="ISO8601"); P["t1"] = pd.to_datetime(P.CloseDateTime, utc=True, format="ISO8601")
P["side"] = np.where(P.IsBuy, 1, -1); P["bp"] = P.side * (P.CloseRate / P.OpenRate - 1) * 1e4; P["hold_h"] = (P.t1 - P.t0).dt.total_seconds() / 3600; P = P.sort_values("t0")
print("NSDQ100 positions", len(P), P.t0.min().date(), "->", P.t0.max().date(), "| long", (P.side > 0).sum(), "| leverage", P.Leverage.value_counts().to_dict(), "| close reasons", P.CloseReason.value_counts().to_dict())
rows = []
for r in P.itertuples():
    pre = d[(d.index < r.t0.floor("min")) & (d.index >= r.t0 - pd.Timedelta(days=8))]
    if len(pre) < 3000 or (r.t0 - pre.index[-1]) > pd.Timedelta(minutes=10): continue
    px = pre.close.iloc[-1]; s = r.side
    mv = lambda mins: s * (px / pre[pre.index >= r.t0 - pd.Timedelta(minutes=mins)].open.iloc[0] - 1) * 1e4
    d1 = pre[pre.index >= r.t0 - pd.Timedelta(hours=24)]; d5 = pre[pre.index >= r.t0 - pd.Timedelta(days=5)]; dur = d[(d.index >= r.t0.floor("min")) & (d.index <= r.t1)]; ny = r.t0.tz_convert("America/New_York")
    day = r.t0.normalize() - pd.Timedelta(days=1)
    rows.append(dict(t0=r.t0, t1=r.t1, side=s, ny_hour=ny.hour + ny.minute / 60, dow=ny.dayofweek, bp=r.bp, hold_h=r.hold_h, reason=r.CloseReason, lev=r.Leverage, open=r.OpenRate, k=r.OpenRate / px,
        mv15=mv(15), mv60=mv(60), mv4h=mv(240), mv24h=mv(1440), mv5d=s * (px / d5.open.iloc[0] - 1) * 1e4, pos24=(px - d1.low.min()) / (d1.high.max() - d1.low.min()), pos5d=(px - d5.low.min()) / (d5.high.max() - d5.low.min()),
        from_low24=(px / d1.low.min() - 1) * 1e4, vs_ma20=(px / ma[20].asof(day) - 1) * 1e4, vs_ma50=(px / ma[50].asof(day) - 1) * 1e4,
        mae=(dur.low.min() / px - 1) * 1e4 if len(dur) else np.nan, mfe=(dur.high.max() / px - 1) * 1e4 if len(dur) else np.nan))
F = pd.DataFrame(rows); F.to_csv("data_etoro/otary_features.csv", index=False); L = F[F.side > 0]; q = lambda s, p=(.1, .25, .5, .75, .9): s.quantile(list(p)).round(0).tolist()
print("matched", len(F), "level ratio", round(F.k.median(), 4), "| win", round((F.bp > 0).mean() * 100), "% mean", round(F.bp.mean(), 1), "bp median", round(F.bp.median(), 1))
print("result bp q", q(F.bp, (.05, .1, .25, .5, .75, .9, .95)), "| wins median", round(F[F.bp > 0].bp.median()), "mean", round(F[F.bp > 0].bp.mean()), "| losses", sorted(F[F.bp <= 0].bp.round(0).tolist())[:12])
print("hold h q", F.hold_h.quantile([.1, .25, .5, .75, .9]).round(1).tolist(), "| NY hour q", L.ny_hour.quantile([.1, .25, .5, .75, .9]).round(1).tolist(), "| weekdays", L.dow.value_counts().sort_index().to_dict())
print("prior move bp: 15m", q(L.mv15), "1h", q(L.mv60), "4h", q(L.mv4h), "24h", q(L.mv24h), "5d", q(L.mv5d))
print("place in 24h range q", L.pos24.quantile([.1, .25, .5, .75, .9]).round(2).tolist(), "5d", L.pos5d.quantile([.1, .25, .5, .75, .9]).round(2).tolist(), "| above 24h low bp", q(L.from_low24), "| vs 20d avg bp", q(L.vs_ma20), "vs 50d", q(L.vs_ma50))
print("after a fall: 1h<0 %.0f%% 4h<0 %.0f%% 24h<0 %.0f%% | bottom third of 24h range %.0f%% | within 20bp of 24h low %.0f%% | below 20d avg %.0f%% | below 50d avg %.0f%%" % tuple(100 * x for x in ((L.mv60 < 0).mean(), (L.mv4h < 0).mean(), (L.mv24h < 0).mean(), (L.pos24 < 1 / 3).mean(), (L.from_low24 < 20).mean(), (L.vs_ma20 < 0).mean(), (L.vs_ma50 < 0).mean())))
print("during trade: MAE q", q(F.mae, (.05, .1, .25, .5)), "MFE q", q(F.mfe, (.25, .5, .75, .9)), "| exits: hand %.0f%% tp %.0f%% stop %.0f%%" % tuple(100 * (F.reason == k).mean() for k in (0, 5, 1)), "| tp results", F[F.reason == 5].bp.round(-1).value_counts().head(6).to_dict(), "| stop results", F[F.reason == 1].bp.round(-1).value_counts().head(4).to_dict())
for lab, m in (("fell >2% in 24h", L.mv24h < -200), ("fell 1-2%", (L.mv24h >= -200) & (L.mv24h < -100)), ("fell 0-1%", (L.mv24h >= -100) & (L.mv24h < 0)), ("rose", L.mv24h >= 0)):
    x = L[m]; print(f"  longs when market {lab}: n {len(x)} win {(x.bp > 0).mean() * 100:.0f}% mean {x.bp.mean():+.1f}bp hold {x.hold_h.median():.1f}h")
# clips: positions open at the same time
t1max = pd.Timestamp("1900-01-01", tz="UTC"); ep = []; cur = []
for r in F.sort_values("t0").itertuples():
    if cur and r.t0 > t1max: ep.append(cur); cur = []; t1max = pd.Timestamp("1900-01-01", tz="UTC")
    cur.append(r); t1max = max(t1max, r.t1)
if cur: ep.append(cur)
n = np.array([len(e) for e in ep]); print("\nbuilt positions (overlapping clips):", len(ep), "| clips per position q", np.percentile(n, [25, 50, 75, 90, 100]).tolist(), "| single-clip", (n == 1).sum())
multi = [e for e in ep if len(e) > 1]; steps = np.concatenate([np.diff([x.open for x in e]) / e[0].open * 1e4 for e in multi]); gaps = np.concatenate([np.diff([x.t0.value for x in e]) / 3.6e12 for e in multi])
print("multi-clip: step between clips bp q", np.percentile(steps, [10, 25, 50, 75, 90]).round(0).tolist(), "| share of adds at lower prices %.0f%%" % (100 * np.mean(steps < 0)), "| hours between clips q", np.percentile(gaps, [25, 50, 75, 90]).round(1).tolist(), "| distinct exit times per position median", np.median([len({x.t1.floor('min') for x in e}) for e in multi]))
print("position result (mean bp of its clips): win %.0f%% mean %+.1f" % (100 * np.mean([np.mean([x.bp for x in e]) > 0 for e in ep]), np.mean([np.mean([x.bp for x in e]) for e in ep])), "| by month clips/mean bp", F.groupby(F.t0.dt.strftime("%Y-%m")).bp.agg(["size", "mean"]).round(0).to_dict("index"))
