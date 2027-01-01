"""Doc 539 - geopolitical events: the first hours, and a price alarm on every day. Rules: runs/research/geo_first_hours/RULES.md (committed first)."""
import numpy as np, pandas as pd, glob, warnings; warnings.filterwarnings("ignore")
OUT = "runs/research/geo_first_hours/"
MK = {"Gold": ("XAUUSD", 1, 1.0), "Brent": ("BRENTCMDUSD", 1, 2.0), "US crude": ("LIGHTCMDUSD", 1, 2.0), "US 500": ("USA500IDXUSD", -1, .87), "US Tech 100": ("USATECHIDXUSD", -1, .87),
      "Germany 40": ("DEUIDXEUR", -1, .87), "Dollar-yen": ("USDJPY", -1, .5), "Dollar-franc": ("USDCHF", -1, .5)}
EV = pd.read_csv(OUT + "event_times.csv", parse_dates=["first_headline_utc"]); KS = (6, 8, 10); HZ = (1, 5, 15, 60, 240)
def load(sym):
    x = pd.concat([pd.read_csv(f, usecols=["ts", "close"]) for f in sorted(glob.glob(f"data_dukas/{sym}_*1m.csv.gz"))]); x["ts"] = pd.to_datetime(x.ts); return x.drop_duplicates("ts").set_index("ts").sort_index().close.astype(float)
P1 = []; AL = []
for name, (sym, exp, cost) in MK.items():
    p = load(sym); t = p.index.values.astype("datetime64[s]").astype(np.int64); v = p.values; n = len(v)
    # ---- part 1: events
    for _, e in EV.iterrows():
        h = np.datetime64(e.first_headline_utc).astype("datetime64[s]").astype(np.int64); i0 = np.searchsorted(t, h) - 1
        if i0 < 0 or h - t[i0] > 1800: continue
        row = dict(market=name, event=e.event, conf=e.confidence, t0=e.first_headline_utc)
        for m in HZ:
            j = np.searchsorted(t, h + m * 60, side="right") - 1; row[f"m{m}"] = exp * (v[j] / v[i0] - 1) * 1e4 if j > i0 and (h + m * 60 - t[j]) <= 900 else np.nan
        P1.append(row)
    # ---- part 2: alarm
    j5 = np.searchsorted(t, t - 300); ok5 = (t[np.minimum(j5, n - 1)] == t - 300); r5 = np.where(ok5, v / v[np.minimum(j5, n - 1)] - 1, np.nan)
    scale = pd.Series(np.abs(r5)).rolling(7200, min_periods=3000).mean().shift(5).values
    ny = p.index.tz_localize("UTC").tz_convert("America/New_York"); mins = ny.hour * 60 + ny.minute; sched = np.zeros(n, bool)
    for hh, mm in ((8, 30), (10, 0), (14, 0), (14, 30)): sched |= (mins >= hh * 60 + mm) & (mins <= hh * 60 + mm + 6)
    if name in ("Brent", "US crude"): sched |= (ny.dayofweek == 2) & (mins >= 630) & (mins <= 636)
    ratio = np.abs(r5) / scale
    for K in KS:
        idx = np.where(ratio >= K)[0]; last = -10 ** 12
        for i in idx:
            if t[i] - last < 4 * 3600: continue
            last = t[i]; s = int(np.sign(r5[i])); ie = i + 1
            if ie >= n or t[ie] - t[i] > 180: continue
            e = v[ie]; stop = v[j5[i]]; res = {}
            if (s == 1 and e <= stop) or (s == -1 and e >= stop): continue
            for H in (60, 240):
                je = np.searchsorted(t, t[ie] + H * 60, side="right") - 1; seg = v[ie + 1:je + 1]
                hit = np.where(seg <= stop)[0] if s == 1 else np.where(seg >= stop)[0]
                px = seg[hit[0]] if len(hit) else (v[je] if je > ie else e); res[H] = s * (px / e - 1) * 1e4 - 2 * cost; res[f"s{H}"] = bool(len(hit))
            AL.append(dict(market=name, K=K, ts=p.index[i], side=s, sched=bool(sched[i]), move_bp=abs(r5[i]) * 1e4, risk_bp=abs(e / stop - 1) * 1e4, r60=res[60], r240=res[240], stop60=res["s60"], exp_dir=(s == exp)))
    print(name, n, p.index[0], p.index[-1], flush=True); del p
P = pd.DataFrame(P1); A = pd.DataFrame(AL); P.to_csv(OUT + "event_moves.csv", index=False); A.to_csv(OUT + "alarms.csv", index=False)
def ts(x): x = x.dropna(); return x.mean() / (x.std() / len(x) ** .5) if len(x) > 3 and x.std() > 0 else np.nan
print("\nPART 1 - move in the expected direction from the last price before the headline, bp (mean | median | share the expected way)")
for lab, X in (("all 27 timed events", P), ("high / medium confidence", P[P.conf != "low"])):
    print(f" {lab}")
    for name in MK:
        g = X[X.market == name]; print(f"  {name:12s} n {len(g):2d} | " + " | ".join(f"+{m}m {g[f'm{m}'].mean():+6.1f} / {g[f'm{m}'].median():+5.1f} / {(g[f'm{m}']>0).mean():.0%}" for m in HZ))
print("\nPART 2 - the alarm on every day: follow the move, stop at the pre-move price, after cost (bp a trade)")
months = (A.ts.max() - A.ts.min()).days / 30.4
for K in KS:
    print(f" K = {K}")
    for name in MK:
        for lab, g in (("unscheduled", A[(A.market == name) & (A.K == K) & ~A.sched]), ("scheduled", A[(A.market == name) & (A.K == K) & A.sched])):
            if len(g) < 20: continue
            d60 = g.groupby(g.ts.dt.date).r60.mean(); d240 = g.groupby(g.ts.dt.date).r240.mean(); a, b = g[g.ts < "2023"], g[g.ts >= "2023"]
            print(f"  {name:12s} {lab:11s} n {len(g):4d} ({len(g)/months:4.1f}/month) jump {g.move_bp.median():5.1f}bp | 60 min {g.r60.mean():+6.1f} (t {ts(d60):+4.1f}; {a.r60.mean():+6.1f} / {b.r60.mean():+6.1f}; stopped {g.stop60.mean():.0%}; won {(g.r60>0).mean():.0%}) | 240 min {g.r240.mean():+6.1f} (t {ts(d240):+4.1f}; {a.r240.mean():+6.1f} / {b.r240.mean():+6.1f})")
print("\nTHE 27 EVENTS AGAINST THE ALARM (K = 8, any market, within 4 hours of the headline; earliest alarm)")
rows = []
for _, e in EV.iterrows():
    w = A[(A.K == 8) & (A.ts >= e.first_headline_utc - pd.Timedelta(minutes=30)) & (A.ts <= e.first_headline_utc + pd.Timedelta(hours=4))].sort_values("ts")
    if not len(w): rows.append(dict(event=e.event, conf=e.confidence, fired="no")); continue
    f = w.iloc[0]; rows.append(dict(event=e.event, conf=e.confidence, fired=f.market, lag_min=round((f.ts - e.first_headline_utc).total_seconds() / 60), markets=",".join(sorted(set(w.market))), dir_as_expected=bool(f.exp_dir), jump_bp=round(f.move_bp), r60=round(f.r60, 1), r240=round(f.r240, 1)))
E_ = pd.DataFrame(rows); E_.to_csv(OUT + "events_vs_alarm.csv", index=False); pd.set_option("display.width", 250); print(E_.to_string(index=False))
f_ = E_[E_.fired != "no"]; print(f"\nfired on {len(f_)} of {len(E_)}; in the expected direction {f_.dir_as_expected.mean():.0%}; median lag {f_.lag_min.median():.0f} min; alarm trades on these: 60 min {f_.r60.mean():+.1f}bp (won {(f_.r60>0).mean():.0%}), 240 min {f_.r240.mean():+.1f}bp (won {(f_.r240>0).mean():.0%})")
