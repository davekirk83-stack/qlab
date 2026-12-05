"""Doc 351 part 2 - his exit numbers read off the 13 Oct 2026 fills, then the entry tested on price alone back to 2020.

WHAT THE FIRST RUN SHOWED (ad_flow_ignition.py, committed before it ran): the entry takes 5 of his 5 ignition fills; with the blueprint exits it made
+2,500 pts gross / +202 after IG cost in Apr-Nov 2026; the PRICE-ONLY form (no order flow) made more (+4,821 / +1,910). But our exits did not match
his: on 13 Oct he took a full -50.5 stop after being +26.5 up, then exits of +35.25 and +20.25.
HIS EXIT, READ OFF THOSE THREE TRADES (all three fit to the tick): hard stop 50 pts (200 ticks); NO break-even step; once the trade is 30 pts
  (120 ticks) in favour a stop trails 10 pts (40 ticks) behind the best price, updated in real time. (Trade 1: best +26.5, never armed, stopped -50.5.
  Trade 2: armed, best +45.5 in that bar, out +35.25. Trade 3: touched +30, stop +20, out +20.25.) His CoilIgnition source has the same shape
  (stop 80 ticks, trail arms at 200, trails 40) - "steal my trail activation and offset part".
RULE FIXED BEFORE THIS RUN. Entry as before: 5-minute bar with true range >= 1.3 x ATR14(prev), close in the top/bottom 20%; form A adds ask/bid
  volume >= 1.3 on the bar's side, form B is price only. Enter next 1-minute open. Exit: stop 50, trail arms at +30, trails 10 behind, real time on the
  1-minute path (adverse extreme first inside a minute); no target, no time stop; flat 15:55 NY; no entries 15:55-18:05 NY / Fri 15:55-Sun 18:05.
  Governors: 8 trades a trading day, 3-bar cooloff, stop for the day at -200 pts. One position.
  SCALING for other years: 50/30/10 are for NQ near 30,800 (Oct 2026). Primary = the same fractions of price (0.1623% / 0.0974% / 0.0325% of the entry
  price); fixed points shown beside it. Decided now, not after seeing both.
DATA: (1) true flow Apr-20 Nov 2026 for A and B; (2) price-only B on 2020-Nov 2025 5-minute bars (data_nq_cache/nq_5m_20*.csv.gz) - years with no
  flow data needed, including 2022-23 which he will not test. 1-minute path: Dukascopy US Tech 100.
  The three exit numbers are IN-SAMPLE for three trades on one evening; everything else is unfitted. 2020-25 is wholly unseen by this rule.
COSTS: none; futures 0.5; IG 1.2 cash hours / 2.2 outside.
PASS MARK to build a demo book: B (price only, scaled) makes money after IG cost in 2020-25 as a whole AND in at least 4 of the 6 years AND in Apr-Nov 2026.
Money first. Not final until an independent checker has rebuilt it."""
import glob, numpy as np, pandas as pd
TZ = "America/New_York"; REF = 30800.0
P = dict(rng=1.3, cp=0.8, ratio=1.3, stop=50., act=30., off=10., maxd=8, cool=3, daycap=-200.)
def sigs(d, flow):
    o, h, l, c = (d[k].values.astype(float) for k in ("open", "high", "low", "close")); pc = np.r_[c[0], c[:-1]]
    tr = np.maximum(h - l, np.maximum(abs(h - pc), abs(l - pc))); atr = pd.Series(tr).ewm(alpha=1 / 14, adjust=False).mean().values; pa = np.r_[np.nan, atr[:-1]]
    cp = np.where(h > l, (c - l) / np.where(h > l, h - l, 1), .5); up = (tr >= P["rng"] * pa) & (cp >= P["cp"]); dn = (tr >= P["rng"] * pa) & (cp <= 1 - P["cp"])
    if flow: b, s = d.buy.values.astype(float), d.sell.values.astype(float); up &= b >= P["ratio"] * np.maximum(s, 1); dn &= s >= P["ratio"] * np.maximum(b, 1)
    sg = np.where(up, 1, np.where(dn, -1, 0)); sg[:60] = 0; return sg
def simulate(d, sg, m1, scaled=True):
    ti = m1.index.values.astype("datetime64[ns]").astype("int64"); O, H, L = (m1[k].values for k in ("open", "high", "low"))
    nym = m1.index.tz_convert(TZ); mm = np.asarray(nym.hour * 60 + nym.minute)
    ny = d.index.tz_convert(TZ); mins = np.asarray(ny.hour * 60 + ny.minute); dow = np.asarray(ny.dayofweek)
    closed = ((mins >= 950) & (mins < 1085)) | (dow == 5) | ((dow == 6) & (mins < 1085)) | ((dow == 4) & (mins >= 950))
    tday = np.asarray((ny + pd.Timedelta(hours=6)).date); bt = d.index.values.astype("datetime64[ns]").astype("int64"); FIVE = 5 * 60 * 10**9
    T = []; busy = -1; lastx = -10**9; cnt = {}; dpl = {}
    for i in np.where(sg != 0)[0]:
        td = tday[i]
        if bt[i] + FIVE <= busy or closed[i] or i - lastx < P["cool"] or cnt.get(td, 0) >= P["maxd"] or dpl.get(td, 0) <= P["daycap"]: continue
        sd = int(sg[i]); k = np.searchsorted(ti, bt[i] + FIVE)
        if k >= len(ti) or ti[k] - (bt[i] + FIVE) > 10 * 60 * 10**9: continue
        e = O[k]; f = e / REF if scaled else 1.0; stop = e - sd * P["stop"] * f; best = e; how = None; j = k; armed = False
        while j < len(ti):
            if j > k and 955 <= mm[j] < 1085: x = O[j]; how = "day end"; break
            if j > k and ti[j] - ti[j - 1] > 90 * 60 * 10**9: x = O[j]; how = "gap"; break
            lo, hi = L[j], H[j]
            if sd == 1:
                if lo <= stop: x = O[j] if O[j] < stop else stop; how = "trail" if armed else "stop"; break
                if hi > best:
                    best = hi
                    if best - e >= P["act"] * f: armed = True; stop = max(stop, best - P["off"] * f)
            else:
                if hi >= stop: x = O[j] if O[j] > stop else stop; how = "trail" if armed else "stop"; break
                if lo < best:
                    best = lo
                    if e - best >= P["act"] * f: armed = True; stop = min(stop, best + P["off"] * f)
            j += 1
        if how is None: break
        pts = (x - e) * sd; cash = 570 <= mm[k] < 960
        T.append(dict(t=pd.Timestamp(ti[k], tz="UTC"), day=td, side=sd, entry=e, exit=x, pts=pts, how=how, ig=1.2 if cash else 2.2, mins=(ti[j] - ti[k]) / 6e10))
        busy = ti[j]; lastx = int(np.searchsorted(bt, ti[j])); cnt[td] = cnt.get(td, 0) + 1; dpl[td] = dpl.get(td, 0) + pts
    return pd.DataFrame(T)
def rep(T, lab):
    days = T.day.nunique(); w = T[T.pts > 0]; lo = T[T.pts <= 0]; g = T.pts.sum(); ig = T.pts - T.ig; eq = ig.cumsum(); dd = (eq - eq.cummax()).min()
    print(f"{lab}: {len(T)} trades ({len(T)/max(days,1):.1f}/active day), {len(w)/len(T):.0%} won, winner {w.pts.mean():+.1f}, loser {lo.pts.mean():+.1f}, {T.pts.mean():+.2f}/trade, hold {T.mins.mean():.0f} min"
          f" | gross {g:+.0f}, futures {g-0.5*len(T):+.0f}, IG {ig.sum():+.0f} pts | worst stretch after IG {dd:.0f} | PF gross {w.pts.sum()/max(-lo.pts.sum(),1e-9):.2f} | exits {T.how.value_counts().to_dict()}")
if __name__ == "__main__":
    fs = sorted(set(glob.glob("data_dukas/USATECHIDXUSD_*1m.csv.gz")) | set(glob.glob("data_dukas/USATECHIDXUSD_1m.csv.gz")))
    m1 = pd.concat([pd.read_csv(f, usecols=["ts", "open", "high", "low", "close"], parse_dates=["ts"]) for f in fs]).drop_duplicates("ts").set_index("ts").sort_index(); m1.index = pd.to_datetime(m1.index, utc=True)
    t = pd.read_csv("data_nq_cache/nq_true_delta_5m.csv.gz"); t["ts"] = pd.to_datetime(t.ts_recv, utc=True); t = t.set_index("ts")
    print(f"1-minute path {m1.index[0]} to {m1.index[-1]}\n== TRUE-FLOW WINDOW Apr-20 Nov 2026 ==")
    R = {}
    for lab, fl, sc in (("A flow, scaled", True, True), ("B price only, scaled", False, True), ("B price only, fixed 50/30/10", False, False)):
        R[lab] = simulate(t, sigs(t, fl), m1, sc); rep(R[lab], lab)
    for lab in ("A flow, scaled", "B price only, scaled"):
        T = R[lab]; print(f"  {lab} by month after IG:", (T.pts - T.ig).groupby(T.t.dt.strftime("%Y-%m")).sum().round(0).astype(int).to_dict())
        nyt = T.t.dt.tz_convert(TZ); mn = nyt.dt.hour * 60 + nyt.dt.minute
        print("   by session after IG:", {nm: (len(T[(mn >= a) & (mn < b)]), int((T.pts - T.ig)[(mn >= a) & (mn < b)].sum())) for a, b, nm in ((1085, 1440, "evening 18:05-24"), (0, 570, "overnight 0-9:30"), (570, 960, "cash 9:30-16"))},
              "| longs", int((T.pts - T.ig)[T.side == 1].sum()), "shorts", int((T.pts - T.ig)[T.side == -1].sum()))
    A = R["A flow, scaled"]; print("  his 13 Oct trades in A:"); print(A[(A.t >= "2026-10-13 22:00") & (A.t <= "2026-10-14 02:00")][["t", "side", "entry", "exit", "pts", "how"]].round(2).to_string(index=False))
    HIS = {"2026-07-31": 224.75, "2026-08-18": 243.25, "2026-08-26": 248.0, "2026-09-21": 184.5, "2026-09-23": 108.5, "2026-09-25": 183.75, "2026-10-05": 282.75, "2026-10-07": 106.0, "2026-10-08": 212.75,
           "2026-10-12": 142.25, "2026-10-13": 224.25, "2026-10-15": 192.25, "2026-10-16": 172.75, "2026-10-19": 51.75, "2026-11-05": 476.5}
    for lab in ("A flow, scaled", "B price only, scaled"):
        by = R[lab].groupby("day").pts.sum(); ours = [by.get(pd.Timestamp(k).date(), 0.0) for k in HIS]; allm = by.mean()
        print(f"  {lab}: on his {len(HIS)} posted days ours sum {sum(ours):+.0f} (his {sum(HIS.values()):+.0f}), positive on {sum(o > 0 for o in ours)}; our average day {allm:+.1f}, on his days {np.mean(ours):+.1f}")
    print("\n== PRICE ONLY, 2020-Nov 2025 (unseen) ==")
    hist = pd.concat([pd.read_csv(f, index_col=0, parse_dates=True) for f in sorted(glob.glob("data_nq_cache/nq_5m_20*.csv.gz"))]); hist.index = pd.to_datetime(hist.index, utc=True); hist = hist[~hist.index.duplicated()].sort_index(); hist = hist[hist.index < "2025-12-01"]
    for lab, sc in (("B price only, scaled", True), ("B price only, fixed 50/30/10", False)):
        T = simulate(hist, sigs(hist, False), m1, sc); rep(T, lab); y = T.t.dt.year
        print("   by year: " + " | ".join(f"{yy}: n {int((y == yy).sum())} gross {T.pts[y == yy].sum():+.0f} IG {(T.pts - T.ig)[y == yy].sum():+.0f} won {(T.pts[y == yy] > 0).mean():.0%}" for yy in sorted(y.unique())))
        if sc: T.to_csv("runs/research/ad_flow_ignition_v2_hist.csv", index=False)
    R["A flow, scaled"].to_csv("runs/research/ad_flow_ignition_v2_true_A.csv", index=False); R["B price only, scaled"].to_csv("runs/research/ad_flow_ignition_v2_true_B.csv", index=False)
