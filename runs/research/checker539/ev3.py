import sys; sys.dont_write_bytecode = True
from lib import *
pd.set_option("display.width", 280); pd.set_option("display.max_rows", 300)
EV = pd.read_csv(ROOT + "runs/research/geo_first_hours/event_times.csv", parse_dates=["first_headline_utc"])
PR = pd.read_csv(ROOT + "runs/research/geo_playbook/events.csv", parse_dates=["date"]); AD = pd.read_csv(ROOT + "runs/research/checker532/additions.csv", parse_dates=["date"])
def match(T):
    d = T.normalize()
    for src, X in (("proposer", PR), ("additions", AD)):
        m = X[(X.date >= d) & (X.date <= d + pd.Timedelta(days=1))]
        if len(m): r = m.iloc[0]; return src, int(r.supply), r.region, r.kind, int(r.announced)
    return "none", -1, "?", "?", -1
EV[["src", "supply", "region", "kind", "announced"]] = [match(T) for T in EV.first_headline_utc]
D = {n: load(n) for n in ("US crude", "Brent", "Gold")}
def ret(name, Ta, Tb, stale=900):
    t, o, h, l, c = D[name]; pa, ja = px_at(t, c, Ta, stale); pb, jb = px_at(t, c, Tb, stale)
    return (pb / pa - 1) * 1e4 if (ja >= 0 and jb > ja) else np.nan
def trade(name, T, lag=15, exit_=240, stop=None, fixed_hold=False):
    """buy at T+lag (close of last bar <= that minute), sell at T+exit_ (or lag+exit_-15 if fixed_hold). returns gross bp, mae bp (lowest low vs entry), stopped"""
    t, o, h, l, c = D[name]; Ta = T + lag * 60; Tb = T + (exit_ if not fixed_hold else lag + exit_ - 15) * 60
    pa, ja = px_at(t, c, Ta); pb, jb = px_at(t, c, Tb)
    if ja < 0 or jb <= ja: return np.nan, np.nan, False
    lows = l[ja + 1:jb + 1]; mae = (lows.min() / pa - 1) * 1e4
    if stop is not None:
        lvl = pa * (1 - stop / 1e4); hit = np.where(lows <= lvl)[0]
        if len(hit): k = ja + 1 + hit[0]; fill = min(lvl, o[k]); return (fill / pa - 1) * 1e4, mae, True
    return (pb / pa - 1) * 1e4, mae, False
def S(x):
    x = np.asarray(x, float); x = x[~np.isnan(x)]
    return f"{x.mean():+7.1f} (median {np.median(x):+6.1f}, won {(x>0).mean():.0%}, n {len(x):2d}, t {tstat(x):+.1f})" if len(x) > 1 else (f"{x.mean():+7.1f} (n 1)" if len(x) else "n 0")
for name in ("US crude", "Brent"):
    EV[name] = [trade(name, ep(T))[0] for T in EV.first_headline_utc]; EV[name + "_mae"] = [trade(name, ep(T))[1] for T in EV.first_headline_utc]
print("4. SELECTION AND SPLITS - buy at +15, sell at +240, before cost (all tradeable events, incl. those with no price just before the headline)")
print(EV[["first_headline_utc", "confidence", "event", "src", "supply", "region", "kind", "US crude", "US crude_mae", "Brent"]].round(0).to_string(index=False))
for name in ("US crude", "Brent"):
    print(f" {name}")
    print("   all                    ", S(EV[name]))
    for lab, m in (("proposer's own events", EV.src == "proposer"), ("checker-532 additions", EV.src == "additions"), ("supply at risk = 1", EV.supply == 1), ("supply at risk = 0", EV.supply == 0), ("Middle East", EV.region == "mideast"), ("elsewhere", EV.region != "mideast"),
                   ("Mideast & supply", (EV.region == "mideast") & (EV.supply == 1)), ("Mideast, no supply", (EV.region == "mideast") & (EV.supply == 0)), ("elsewhere & supply", (EV.region != "mideast") & (EV.supply == 1)), ("elsewhere, no supply", (EV.region != "mideast") & (EV.supply == 0)),
                   ("additions & supply", (EV.src == "additions") & (EV.supply == 1)), ("additions, no supply", (EV.src == "additions") & (EV.supply == 0)), ("proposer & supply", (EV.src == "proposer") & (EV.supply == 1)),
                   ("high/medium", EV.confidence != "low"), ("low", EV.confidence == "low"), ("kind strike", EV.kind == "strike"), ("kind war", EV.kind == "war"), ("kind crisis/terror", EV.kind.isin(["crisis", "terror"]))):
        print(f"   {lab:23s}", S(EV.loc[m, name]))
    x = np.sort(EV[name].dropna().values); print(f"   without top 1 {x[:-1].mean():+.1f}; top 2 {x[:-2].mean():+.1f} (t {tstat(x[:-2]):+.1f}); top 3 {x[:-3].mean():+.1f} (t {tstat(x[:-3]):+.1f}); top 5 {x[:-5].mean():+.1f}; sum of top 3 = {x[-3:].sum()/x.sum():.0%} of total")
    print("   by year: " + " | ".join(f"{y}: {g[name].mean():+.0f} (n {g[name].notna().sum()})" for y, g in EV.groupby(EV.first_headline_utc.dt.year)))
    print("   2020-22 " + S(EV.loc[EV.first_headline_utc < "2023", name]) + " | 2023-25 " + S(EV.loc[EV.first_headline_utc >= "2023", name]))
# ---------- 5 risk
print("\n5. RISK - US crude, buy +15, exit +240")
Ts = [ep(T) for T in EV.first_headline_utc]
for name in ("US crude", "Brent"):
    mae = EV[name + "_mae"].dropna().values
    print(f" {name}: worst adverse move inside the hold (lowest low v entry): median {np.median(mae):+.0f}bp, 80th pct {np.percentile(mae,20):+.0f}bp, 90th {np.percentile(mae,10):+.0f}, worst {mae.min():+.0f}bp; events dipping below entry by 50bp+ {(mae<=-50).mean():.0%}, 100bp+ {(mae<=-100).mean():.0%}")
    for st in (None, 50, 100, 150):
        r = np.array([trade(name, T, stop=st) for T in Ts], float); g = r[:, 0]; g = g[~np.isnan(g)]
        print(f"   stop {str(st):>4s}: gross {S(g)} | net of 2bp a side {g.mean()-4:+.1f} | stopped {np.nanmean(r[:,2][~np.isnan(r[:,0])]):.0%} | worst {g.min():+.0f}")
    print("   entry lag (exit fixed at T+240 | fixed 225-min hold), net of 4bp:")
    for lag in (5, 15, 30, 45, 60, 90, 120, 180):
        a = np.array([trade(name, T, lag=lag)[0] for T in Ts]); b = np.array([trade(name, T, lag=lag, fixed_hold=True)[0] for T in Ts]) if lag < 240 else a
        hm = (EV.confidence != "low").values
        print(f"     +{lag:3d} min: exit T+240 {S(a-4)} ; h/m only {np.nanmean(a[hm])-4:+.1f} | fixed hold {S(b-4)} ; h/m only {np.nanmean(b[hm])-4:+.1f}")
    # average over uniform detection lag 0-60 plus 5 min to act
    lagavg = np.nanmean([[trade(name, T, lag=lag, fixed_hold=True)[0] for T in Ts] for lag in range(5, 70, 5)], axis=0)
    print(f"     hourly watch (lag uniform 5..65 min, fixed 225-min hold), net: {S(lagavg-4)}")
    print("   longer holds from +15 (gross):")
    def dclose(T, k):   # k-th 20:55 UTC close after T on a weekday
        d = pd.Timestamp(T, unit="s"); c0 = d.normalize() + pd.Timedelta(hours=20, minutes=55)
        if c0 <= d + pd.Timedelta(minutes=30): c0 += pd.Timedelta(days=1)
        n = 0
        while True:
            if c0.dayofweek < 5:
                if n == k: return ep(c0)
                n += 1
            c0 += pd.Timedelta(days=1)
    for lab, f in (("+240 min", lambda T: T + 240 * 60), ("+8 h", lambda T: T + 8 * 3600), ("+12 h", lambda T: T + 12 * 3600), ("+24 h", lambda T: T + 24 * 3600), ("first close (20:55 UTC)", lambda T: dclose(T, 0)), ("second day's close", lambda T: dclose(T, 1)), ("third day's close", lambda T: dclose(T, 2)), ("sixth day's close", lambda T: dclose(T, 5))):
        x = np.array([ret(name, T + 900, f(T), 3 * 86400) if not np.isnan(ret(name, T + 900, T + 1800, 900)) else np.nan for T in Ts])
        y = np.array([ret(name, T + 240 * 60, f(T), 3 * 86400) if f(T) > T + 240 * 60 + 60 else np.nan for T in Ts])
        print(f"     to {lab:24s}: {S(x)} ; w/o top 2 {np.sort(x[~np.isnan(x)])[:-2].mean():+.1f} | from +240 min to there: {S(y) if np.isfinite(y).sum() else ''}")
# ---------- my missing events
print("\nMY OWN MISSING EVENTS (times from memory, written before pricing; I knew roughly how several of these days ended)")
ME = pd.read_csv(HERE + "my_missing_events.csv", parse_dates=["first_headline_utc"])
for name in ("US crude", "Brent"):
    for lag, ex in ((15, 240), (60, 240), (60, 285)):
        ME[f"{name[:5]}_{lag}_{ex}"] = [trade(name, ep(T), lag=lag, exit_=ex)[0] for T in ME.first_headline_utc]
ME["crude_m15"] = [ret("US crude", ep(T) - 60, ep(T) + 900, 1800) for T in ME.first_headline_utc]; ME["crude_m240"] = [ret("US crude", ep(T) - 60, ep(T) + 240 * 60, 1800) for T in ME.first_headline_utc]
ME["mae"] = [trade("US crude", ep(T))[1] for T in ME.first_headline_utc]
print(ME.drop(columns=["note"]).round(0).to_string(index=False))
for col in ("US cr_15_240", "US cr_60_240", "Brent_15_240", "Brent_60_240"):
    x = ME[col]; print(f" {col}: {S(x)} | supply=1 {S(x[ME.supply==1])} | mideast {S(x[ME.region=='mideast'])} | medium {S(x[ME.confidence=='medium'])}")
both = np.concatenate([EV["US crude"].dropna().values, ME["US cr_15_240"].dropna().values]); print(f" proposer's 27 + my 17, US crude +15->240: {S(both)}; w/o top 2 {np.sort(both)[:-2].mean():+.1f}; w/o top 3 {np.sort(both)[:-3].mean():+.1f}")
sup = np.concatenate([EV.loc[EV.supply == 1, "US crude"].dropna().values, ME.loc[ME.supply == 1, "US cr_15_240"].dropna().values]); print(f" supply-at-risk only, both lists: {S(sup)}; w/o top 2 {np.sort(sup)[:-2].mean():+.1f}")
ms = np.concatenate([EV.loc[(EV.supply == 1) & (EV.region == 'mideast'), "US crude"].dropna().values, ME.loc[(ME.supply == 1) & (ME.region == 'mideast'), "US cr_15_240"].dropna().values]); print(f" Middle East & supply, both lists: {S(ms)}; w/o top 2 {np.sort(ms)[:-2].mean():+.1f}")
EV.to_csv(HERE + "events_split.csv", index=False); ME.to_csv(HERE + "my_missing_events_result.csv", index=False)
