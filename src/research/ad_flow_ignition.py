"""Doc 351 - "flow ignition": the entry read off AuclairsDad's own live fills, with his published exit stack. DK 5 Dec 08:38: "Crack on".

WHERE THE RULE COMES FROM. src/research/ad_fill_locator.py placed his posted fills on our true-flow 5-minute NQ bars. Five entries sit within
1.5 points of the open of the bar after one kind of bar (13 Oct x3, 1 Oct x2): a wide bar that closes at its extreme with aggressive volume
on the same side. His own definition (posts of 19-21 Jul): delta ratio = ask volume / bid volume, signals on bar close only.

RULE, FIXED BEFORE THE RUN (5-minute bars, all sessions):
  LONG signal on a closed bar when  true range >= 1.3 x ATR14 of the bar before  AND  close in the top 20% of the bar  AND  ask vol / bid vol >= 1.3.
  SHORT is the mirror (close in the bottom 20%, bid vol / ask vol >= 1.3). Enter at the next bar's open. One position.
  EXITS (his published stack, memory blueprint; stop set to the 50 points seen on 13 Oct): hard stop 50 pts; once +15 pts in favour the stop moves
  to entry; then it trails 1 ATR (at entry) behind the best price; target 9 ATR; out after 36 bars (3 hours). Flat 15:55 NY, no entries 15:55-18:05 NY
  or Fri 15:55-Sun 18:05. Governors: 8 trades a trading day (day starts 18:00 NY), 3-bar cooloff after an exit, stop for the day at -200 pts.
  Inside a 5-minute bar the adverse extreme is taken first (stop before target, and the trail is only raised on the bar's close).
VARIANTS SHOWN, none picked from: A = rule as above; B = price only (no volume condition) - answers "can this run on IG without order flow";
  C = volume condition only inverted check (flow against the bar) as a control.
COSTS: none; futures 0.5 pt; IG 1.2 pts in NY cash hours, 2.2 outside.
DATA: true CME aggressor-side volume, 1 Apr-20 Nov 2026 (data_nq_cache/nq_true_delta_5m.csv.gz). The thresholds were rounded from five of his fills
  inside this window, so the fill-match count is IN-SAMPLE for those five; the P&L over 8 months and the match to his posted DAY results are not fitted.
CHECKS AGAINST HIM: (1) which of his dated entry fills the rule takes (same side, entry within 3 pts); (2) our points on each day he posted a
  result, beside his figure; (3) the profile: his 3.5-5 trades a day, 56-62% won, winner ~+41, loser ~-46, +5 to +8 pts a trade.
PASS MARK for carrying it forward to a demo build: A makes money after IG cost over the 8 months AND takes at least 4 of his 5 ignition fills.
Money first in the report. Not final until an independent checker has rebuilt it."""
import sys, numpy as np, pandas as pd
TZ = "America/New_York"
P = dict(rng=1.3, cp=0.8, ratio=1.3, stop=50., be=15., trail=1.0, tgt=9.0, tbars=36, maxd=8, cool=3, daycap=-200.)
def load():
    d = pd.read_csv("data_nq_cache/nq_true_delta_5m.csv.gz"); d["ts"] = pd.to_datetime(d.ts_recv, utc=True); return d.set_index("ts")[["open", "high", "low", "close", "vol", "buy", "sell"]].astype(float)
def signals(d, mode="A"):
    o, h, l, c = (d[k].values for k in ("open", "high", "low", "close")); pc = np.r_[c[0], c[:-1]]
    tr = np.maximum(h - l, np.maximum(abs(h - pc), abs(l - pc))); atr = pd.Series(tr).ewm(alpha=1 / 14, adjust=False).mean().values; pa = np.r_[np.nan, atr[:-1]]
    cp = np.where(h > l, (c - l) / np.where(h > l, h - l, 1), .5); b, s = d.buy.values, d.sell.values
    up = (tr >= P["rng"] * pa) & (cp >= P["cp"]); dn = (tr >= P["rng"] * pa) & (cp <= 1 - P["cp"])
    fu = b >= P["ratio"] * np.maximum(s, 1); fd = s >= P["ratio"] * np.maximum(b, 1)
    if mode == "A": L, S = up & fu, dn & fd
    elif mode == "B": L, S = up, dn
    else: L, S = up & fd, dn & fu
    sig = np.where(L, 1, np.where(S, -1, 0)); sig[:60] = 0; return sig, atr
def simulate(d, sig, atr):
    o, h, l, c = (d[k].values for k in ("open", "high", "low", "close")); ny = d.index.tz_convert(TZ); mins = np.asarray(ny.hour * 60 + ny.minute); dow = np.asarray(ny.dayofweek)
    closed = ((mins >= 955) & (mins < 1085)) | (dow == 5) | ((dow == 6) & (mins < 1085)) | ((dow == 4) & (mins >= 955))
    tday = np.asarray((ny + pd.Timedelta(hours=6)).date); gap = np.r_[False, np.diff(d.index.values).astype("timedelta64[m]").astype(int) > 5]
    T = []; i = 0; n = len(d); free = 0; cnt = {}; dpl = {}
    while i < n - 1:
        sd = sig[i]; j = i + 1
        if sd == 0 or i < free or closed[j] or gap[j] or cnt.get(tday[j], 0) >= P["maxd"] or dpl.get(tday[j], 0) <= P["daycap"]: i += 1; continue
        e = o[j]; a = atr[i]; stop = e - sd * P["stop"]; tgt = e + sd * P["tgt"] * a; best = e; be = False; k = j; why = None
        while True:
            lo, hi = l[k], h[k]
            if (sd > 0 and lo <= stop) or (sd < 0 and hi >= stop): x = stop; why = "trail" if be else "stop"; break
            if (sd > 0 and hi >= tgt) or (sd < 0 and lo <= tgt): x = tgt; why = "target"; break
            best = max(best, hi) if sd > 0 else min(best, lo)
            if not be and sd * (best - e) >= P["be"]: be = True; stop = e
            if be: stop = max(stop, best - P["trail"] * a) if sd > 0 else min(stop, best + P["trail"] * a)
            if k - j + 1 >= P["tbars"]: x = c[k]; why = "time"; break
            if k + 1 >= n or closed[k + 1] or gap[k + 1]: x = c[k]; why = "flat"; break
            k += 1
        pts = sd * (x - e); cash = 570 <= mins[j] < 960 and dow[j] < 5
        T.append(dict(sig=d.index[i], t=d.index[j], day=tday[j], side=sd, entry=e, exit=x, tx=d.index[k], pts=pts, why=why, ig=1.2 if cash else 2.2, bars=k - j + 1))
        cnt[tday[j]] = cnt.get(tday[j], 0) + 1; dpl[tday[j]] = dpl.get(tday[j], 0) + pts; free = k + P["cool"]; i = max(i + 1, k)
    return pd.DataFrame(T)
def rep(T, lab, days):
    if not len(T): print(lab, "no trades"); return
    w = T[T.pts > 0]; lo = T[T.pts <= 0]; g = T.pts.sum(); eq = T.pts.cumsum(); dd = (eq - eq.cummax()).min()
    print(f"{lab}: {len(T)} trades ({len(T)/days:.1f}/day), {len(w)/len(T):.0%} won, winner {w.pts.mean():+.1f}, loser {lo.pts.mean():+.1f}, "
          f"{T.pts.mean():+.2f}/trade | total gross {g:+.0f}, futures {g-0.5*len(T):+.0f}, IG {g-T.ig.sum():+.0f} pts | worst stretch {dd:.0f} | PF {w.pts.sum()/max(-lo.pts.sum(),1e-9):.2f}")
HIS_FILLS = [("2026-10-13 22:25", 1, 30801.00), ("2026-10-14 00:10", 1, 30786.75), ("2026-10-14 01:25", 1, 30816.75), ("2026-10-01 06:40", -1, 31056.00), ("2026-10-01 08:10", -1, 30827.25),
             ("2026-11-05 03:55", -1, 28314.25), ("2026-08-26 02:25", 1, 29163.75), ("2026-10-16 04:40", -1, 30183.75), ("2026-10-12 19:25", 1, 30869.50)]
HIS_DAYS = {"2026-07-31": 224.75, "2026-08-18": 243.25, "2026-08-26": 248.0, "2026-09-21": 184.5, "2026-09-23": 108.5, "2026-09-25": 183.75, "2026-10-05": 282.75, "2026-10-07": 106.0,
            "2026-10-08": 212.75, "2026-10-12": 142.25, "2026-10-13": 224.25, "2026-10-15": 192.25, "2026-10-16": 172.75, "2026-10-19": 51.75, "2026-11-05": 476.5}
if __name__ == "__main__":
    d = load(); days = len(set((d.index.tz_convert(TZ) + pd.Timedelta(hours=6)).date))
    R = {}
    for m, lab in (("A", "A rule with flow"), ("B", "B price only"), ("C", "C flow against (control)")):
        sig, atr = signals(d, m); R[m] = simulate(d, sig, atr); rep(R[m], lab, days)
    T = R["A"]; T["m"] = T.t.dt.strftime("%Y-%m"); print("\nA by month (gross / after IG):"); print((T.groupby("m").apply(lambda x: pd.Series(dict(n=len(x), gross=round(x.pts.sum()), ig=round(x.pts.sum() - x.ig.sum()), won=round((x.pts > 0).mean(), 2))))).to_string())
    print("\nA by exit:", T.groupby("why").pts.agg(["count", "mean", "sum"]).round(1).to_string()); print("A longs/shorts:", T.groupby("side").pts.agg(["count", "mean", "sum"]).round(1).to_string())
    for h0, h1, nm in ((570, 960, "NY cash"), (0, 570, "overnight+pre"), (960, 1440, "evening")):
        mm = T.t.dt.tz_convert(TZ); mn = mm.dt.hour * 60 + mm.dt.minute; x = T[(mn >= h0) & (mn < h1)]; print(f"  {nm}: {len(x)} trades, gross {x.pts.sum():+.0f}, IG {x.pts.sum()-x.ig.sum():+.0f}")
    print("\nHIS FILLS taken by A / B:")
    for ts, sd, px in HIS_FILLS:
        out = []
        for m in ("A", "B"):
            x = R[m][(R[m].t == pd.Timestamp(ts, tz="UTC")) & (R[m].side == sd)]; out.append(f"{m}: " + (f"YES entry {x.entry.iloc[0]:.2f} -> {x['exit'].iloc[0]:.2f} ({x.pts.iloc[0]:+.1f}, {x.why.iloc[0]})" if len(x) else "no"))
        print(f"  {ts} {'L' if sd>0 else 'S'} @ {px}: " + " | ".join(out))
    print("\nHIS POSTED DAYS (his points / ours A, trading day ending that date and the day before):")
    by = T.groupby("day").pts.sum(); su = 0; sh = 0
    for k, v in HIS_DAYS.items():
        dd = pd.Timestamp(k).date(); a = by.get(dd, 0.0); p = by.get((pd.Timestamp(k) - pd.Timedelta(days=1)).date(), 0.0); su += a; sh += v; print(f"  {k}: his {v:+.1f} | ours {a:+.1f} (prev day {p:+.1f})")
    print(f"  sum his {sh:+.0f} | ours {su:+.0f}; our average day over all {days} days {T.pts.sum()/days:+.1f}")
    T.to_csv("runs/research/ad_flow_ignition_trades.csv", index=False)
