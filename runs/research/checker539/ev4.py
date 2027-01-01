import sys; sys.dont_write_bytecode = True
from lib import *
EV = pd.read_csv(HERE + "events_split.csv", parse_dates=["first_headline_utc"]); ME = pd.read_csv(HERE + "my_missing_events.csv", parse_dates=["first_headline_utc"])
D = {n: load(n) for n in ("US crude", "Gold")}
def trade(name, T, lag=15, hold=225, stop=None):
    t, o, h, l, c = D[name]; pa, ja = px_at(t, c, T + lag * 60); pb, jb = px_at(t, c, T + (lag + hold) * 60)
    if ja < 0: return np.nan
    if jb <= ja:   # exit time falls in a closed market: leave at the last price before the close if within the hold
        jb = np.searchsorted(t, T + (lag + hold) * 60, side="right") - 1
        if jb <= ja: return np.nan
        pb = c[jb]
    lows = l[ja + 1:jb + 1]
    if stop is not None:
        lvl = pa * (1 - stop / 1e4); hit = np.where(lows <= lvl)[0]
        if len(hit): k = ja + 1 + hit[0]; return (min(lvl, o[k]) / pa - 1) * 1e4 - 4
    return (pb / pa - 1) * 1e4 - 4
def S(x):
    x = np.asarray(x, float); x = x[~np.isnan(x)]; s = np.sort(x)
    return f"{x.mean():+6.1f} (median {np.median(x):+6.1f}, won {(x>0).mean():.0%}, n {len(x):2d}, t {tstat(x):+.1f}, worst {x.min():+.0f}, w/o top 2 {s[:-2].mean():+.1f})"
sets = {"proposer's own 10": EV[EV.src == "proposer"], "checker-532 additions 17": EV[EV.src == "additions"], "all 27": EV, "my 17 missing": ME, "27 + my 17": pd.concat([EV, ME]), "supply at risk, 27 + 17": pd.concat([EV[EV.supply == 1], ME[ME.supply == 1]]),
        "NOT chosen by proposer (additions + mine)": pd.concat([EV[EV.src == "additions"], ME]), "Mideast & supply, 27+17": pd.concat([EV[(EV.supply == 1) & (EV.region == "mideast")], ME[(ME.supply == 1) & (ME.region == "mideast")]])}
print("US crude, NET of 2bp a side, fixed 225-minute hold (exit at the last price if the market shuts first)")
for lab, X in sets.items():
    Ts = [ep(T) for T in X.first_headline_utc]; print(f" {lab}")
    for lag in (15, 30, 60, 90):
        for st in (None, 100):
            print(f"    entry +{lag:2d} min, stop {str(st):>4s}: {S([trade('US crude', T, lag, stop=st) for T in Ts])}")
    hw = np.nanmean([[trade('US crude', T, lag, stop=100) for T in Ts] for lag in range(5, 70, 5)], axis=0); print(f"    hourly watch (lag 5..65 averaged), stop 100: {S(hw)}")
    hw = np.nanmean([[trade('US crude', T, lag, stop=100) for T in Ts] for lag in range(5, 35, 5)], axis=0); print(f"    15-minute watch (lag 5..30 averaged), stop 100: {S(hw)}")
# calibration of the hindsight multiple
rng = np.random.default_rng(1); t, o, h, l, c = D["US crude"]; mult = []
for _ in range(400):
    T = int(rng.integers(ep("2020-02-01"), ep("2026-11-01"))); a = np.searchsorted(t, T - 3 * 3600); b = np.searchsorted(t, T + 3 * 3600)
    if b - a < 300: continue
    seg = c[a:b]; mx = np.max(np.abs(seg[15:] / seg[:-15] - 1)); a5 = np.searchsorted(t, T - 5 * 86400 - 3 * 3600); s5 = c[a5:a]
    if len(s5) < 500: continue
    mult.append(mx / np.median(np.abs(s5[15:] / s5[:-15] - 1)))
print(f"\ncalibration: on random 6-hour windows the largest 15-min oil move is {np.median(mult):.1f}x the usual (median), 75th pct {np.percentile(mult,75):.1f}x, 90th {np.percentile(mult,90):.1f}x, 95th {np.percentile(mult,95):.1f}x  (n {len(mult)})")
# gold Asia fade detail
A = pd.read_pickle(HERE + "cache/alarms.pkl")
print("\nGold, unscheduled alarms in Asian hours (22-07 UTC): FADE for 240 min, net of 2bp")
for K in (6, 8, 10):
    g = A[(A.market == "Gold") & (A.K == K) & ~A.sched & (A.sess == "Asia")]; p = -g.g240 - 2; d = p.groupby(g.date).mean(); s = np.sort(p.values)
    print(f"  K {K}: n {len(g)} ({len(g)/7:.0f}/yr) mean {p.mean():+.1f} median {p.median():+.1f} won {(p>0).mean():.0%} t(day) {tstat(d.values):+.1f} | 2020-22 {p[g.half==1].mean():+.1f} / 2023-26 {p[g.half==2].mean():+.1f} | w/o best 3 {s[:-3].mean():+.1f} | worst {s[0]:+.0f} | up-jumps faded {p[g.side==1].mean():+.1f} (n {(g.side==1).sum()}), down-jumps faded {p[g.side==-1].mean():+.1f} | by year " + " ".join(f"{y}:{v:+.0f}" for y, v in p.groupby(g.ts.dt.year).mean().items()))
    for hh in ((22, 24), (0, 2), (2, 5), (5, 7)):
        m = (g.hour >= hh[0]) & (g.hour < hh[1]); print(f"       hours {hh}: n {m.sum()} fade {p[m].mean():+.1f}", end="")
    print()
g = A[(A.market == "US crude") & (A.K == 10) & ~A.sched & (A.sess == "Asia")]; p = -g.g480 - 4; s = np.sort(p.values); print(f"  US crude K10 Asia fade 480m: n {len(g)} mean {p.mean():+.1f} median {p.median():+.1f} won {(p>0).mean():.0%} w/o best 3 {s[:-3].mean():+.1f}; by year " + " ".join(f"{y}:{v:+.0f}(n{n})" for (y, v), n in zip(p.groupby(g.ts.dt.year).mean().items(), p.groupby(g.ts.dt.year).size())))
