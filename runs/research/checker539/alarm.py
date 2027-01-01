import sys; sys.dont_write_bytecode = True
from lib import *
pd.set_option("display.width", 280); pd.set_option("display.max_rows", 500)
HS = (15, 60, 240, 480); rows = []; R5 = {}
for name in SYM:
    t, o, h, l, v = load(name); n = len(v); cost = COST[name]
    j5 = np.searchsorted(t, t - 300); j5c = np.minimum(j5, n - 1); ok = t[j5c] == t - 300; r5 = np.where(ok, v / v[j5c] - 1, np.nan)
    a = pd.Series(np.abs(r5))
    scale = a.rolling(7200, min_periods=3000).mean().shift(5).values           # proposer's scale
    ts = pd.to_datetime(t, unit="s"); ny = ts.tz_localize("UTC").tz_convert("America/New_York"); mins = np.asarray(ny.hour * 60 + ny.minute); dow = np.asarray(ny.dayofweek)
    sched = np.zeros(n, bool)
    for hh, mm in ((8, 30), (10, 0), (14, 0), (14, 30)): sched |= (mins >= hh * 60 + mm) & (mins <= hh * 60 + mm + 6)
    if name in ("Brent", "US crude"): sched |= (dow == 2) & (mins >= 630) & (mins <= 636)
    # wider exclusion of my own: also 08:15, 09:30 open, 09:45, 10:30 any day for oil, 13:00, 16:30 Tue API for oil, 07:45 ECB, 02:00/03:00 NY (UK/EU data 7:00/8:00 London)
    sched2 = sched.copy()
    for hh, mm in ((7, 45), (8, 15), (9, 30), (9, 45), (13, 0), (2, 0), (3, 0), (4, 0), (5, 0)): sched2 |= (mins >= hh * 60 + mm) & (mins <= hh * 60 + mm + 6)
    if name in ("Brent", "US crude"): sched2 |= ((mins >= 630) & (mins <= 636)) | ((mins >= 990) & (mins <= 996)) | ((mins >= 660) & (mins <= 666))
    # time-of-day scale: median |r5| for this UTC hour over previous ~20 days (own alternative)
    hr = np.asarray(ts.hour); 
    ratio = np.abs(r5) / scale
    for K in (6, 8, 10):
        idx = np.where(ratio >= K)[0]; last = -10 ** 12; last2 = -10 ** 12
        for i in idx:
            if t[i] - last < 4 * 3600: continue
            last = t[i]; s = int(np.sign(r5[i])); ie = i + 1
            if ie >= n or t[ie] - t[i] > 180: continue
            e = v[ie]; stop = v[j5[i]]
            if (s == 1 and e <= stop) or (s == -1 and e >= stop): continue
            d = dict(market=name, K=K, ts=ts[i], side=s, sched=bool(sched[i]), sched2=bool(sched2[i]), move_bp=abs(r5[i]) * 1e4, ratio=ratio[i], hour=int(hr[i]), exp_dir=(s == EXP[name]), late_bp=s * (e / v[i] - 1) * 1e4)
            for H in HS:
                je = np.searchsorted(t, t[ie] + H * 60, side="right") - 1
                d[f"g{H}"] = s * (v[je] / e - 1) * 1e4 if je > ie else 0.0         # gross, no stop
                if H in (60, 240):
                    seg = v[ie + 1:je + 1]; hit = np.where(seg <= stop)[0] if s == 1 else np.where(seg >= stop)[0]
                    px = seg[hit[0]] if len(hit) else (v[je] if je > ie else e); d[f"r{H}"] = s * (px / e - 1) * 1e4 - 2 * cost; d[f"st{H}"] = bool(len(hit))
            # entry at the alarm bar's own close (no extra minute) for comparison
            je = np.searchsorted(t, t[i] + 3600, side="right") - 1; d["g60_at_alarm"] = s * (v[je] / v[i] - 1) * 1e4 if je > i else 0.0
            rows.append(d)
    print(name, "done", flush=True)
A = pd.DataFrame(rows); A["cost"] = A.market.map(COST); A["date"] = A.ts.dt.date; A["half"] = np.where(A.ts < "2023", 1, 2)
A["sess"] = np.where((A.hour >= 22) | (A.hour < 7), "Asia", np.where(A.hour < 13, "Europe", "US"))
A.to_pickle(HERE + "cache/alarms.pkl")
def tday(g, col): return tstat(g.groupby("date")[col].mean().values)
print("\n6a. REPRODUCTION of the proposer's alarm table (follow, stop at pre-move price, net) - unscheduled")
P = pd.read_csv(ROOT + "runs/research/geo_first_hours/alarms.csv"); print(f" proposer alarms {len(P)}, mine {len(A)}; proposer mean r60 {P.r60.mean():+.3f}, mine {A.r60.mean():+.3f}; r240 {P.r240.mean():+.3f} v {A.r240.mean():+.3f}")
for K in (6, 8, 10):
    for name in SYM:
        g = A[(A.market == name) & (A.K == K) & ~A.sched]
        print(f"  K{K:2d} {name:12s} n {len(g):4d} jump {g.move_bp.median():5.1f} | 60m {g.r60.mean():+5.1f} (t {tday(g,'r60'):+4.1f}; {g[g.half==1].r60.mean():+5.1f}/{g[g.half==2].r60.mean():+5.1f}; stopped {g.st60.mean():.0%}) | 240m {g.r240.mean():+5.1f} (t {tday(g,'r240'):+4.1f}) | avg adverse slip from alarm close to entry {g.late_bp.mean():+.1f}bp")
print("\n6b. FULL GRID: unscheduled alarms; FOLLOW and FADE, no stop, cost taken properly (2 sides each). Cells positive in both halves with day-t >= 2:")
found = []; ncell = 0; allcells = []
for name in SYM:
    for K in (6, 8, 10):
        for filt, m in (("all", slice(None)), ("up-jumps", "up"), ("down-jumps", "dn"), ("Asia", "Asia"), ("Europe", "Europe"), ("US", "US")):
            g = A[(A.market == name) & (A.K == K) & ~A.sched]
            if m == "up": g = g[g.side == 1]
            elif m == "dn": g = g[g.side == -1]
            elif isinstance(m, str): g = g[g.sess == m]
            if len(g) < 40: continue
            for H in HS:
                for mode, sign in (("follow", 1), ("fade", -1)):
                    x = g.assign(pnl=sign * g[f"g{H}"] - 2 * g.cost); ncell += 1
                    h1, h2 = x[x.half == 1].pnl.mean(), x[x.half == 2].pnl.mean(); tt = tday(x, "pnl")
                    allcells.append((name, K, filt, H, mode, len(x), x.pnl.mean(), tt, h1, h2))
                    if h1 > 0 and h2 > 0 and tt >= 2: found.append(allcells[-1])
            for H in (60, 240):  # proposer's stop version
                x = g; ncell += 1; h1, h2 = x[x.half == 1][f"r{H}"].mean(), x[x.half == 2][f"r{H}"].mean(); tt = tday(x, f"r{H}")
                allcells.append((name, K, filt, H, "follow+stop", len(x), x[f"r{H}"].mean(), tt, h1, h2))
                if h1 > 0 and h2 > 0 and tt >= 2: found.append(allcells[-1])
C = pd.DataFrame(allcells, columns=["market", "K", "filter", "H", "mode", "n", "net_bp", "t_day", "h1", "h2"]); C.to_csv(HERE + "alarm_grid.csv", index=False)
print(f" cells tested {ncell}; passing {len(found)}; cells with t>=2 (any halves) {(C.t_day>=2).sum()}, t<=-2 {(C.t_day<=-2).sum()}")
print(pd.DataFrame(found, columns=C.columns).round(2).to_string(index=False) if found else " none")
print("\n best 12 cells by t:"); print(C.sort_values("t_day", ascending=False).head(12).round(2).to_string(index=False))
print("\n6c. Gold and oil, unscheduled, K 8, by session (UTC: Asia 22-07, Europe 07-13, US 13-22): net bp follow no-stop / fade, day-t of follow")
for name in ("Gold", "US crude", "Brent"):
    for K in (6, 8):
        for se in ("Asia", "Europe", "US"):
            g = A[(A.market == name) & (A.K == K) & ~A.sched & (A.sess == se)]
            if len(g) < 10: print(f"  {name:9s} K{K} {se:6s} n {len(g)}"); continue
            print(f"  {name:9s} K{K} {se:6s} n {len(g):4d} jump {g.move_bp.median():5.1f} | " + " | ".join(f"{H}m follow {g[f'g{H}'].mean()-2*COST[name]:+6.1f} (t {tday(g.assign(p=g[f'g{H}']-2*COST[name]),'p'):+4.1f}; halves {g[g.half==1][f'g{H}'].mean()-2*COST[name]:+5.1f}/{g[g.half==2][f'g{H}'].mean()-2*COST[name]:+5.1f}) fade {-g[f'g{H}'].mean()-2*COST[name]:+6.1f}" for H in (60, 240)) + f" | with stop 60m {g.r60.mean():+5.1f}")
print("\n6d. effect of pieces of the rule (unscheduled K 8, 60 min, gross bp follow no stop): entry at the alarm bar's close v one minute later; wider 'scheduled' exclusion")
for name in SYM:
    g = A[(A.market == name) & (A.K == 8) & ~A.sched]; g2 = A[(A.market == name) & (A.K == 8) & ~A.sched2]
    print(f"  {name:12s} at alarm close {g.g60_at_alarm.mean():+5.1f} | one minute later {g.g60.mean():+5.1f} | with stop, gross {g.r60.mean()+2*COST[name]:+5.1f} | wider exclusion n {len(g2)} follow gross {g2.g60.mean():+5.1f} (t {tday(g2,'g60'):+.1f}) 240m {g2.g240.mean():+5.1f} (t {tday(g2,'g240'):+.1f})")
print("\n6e. 'looks geopolitical': US crude up-alarm (K 6, unscheduled-wide) with gold up over the same 5 minutes and after")
W = A[(A.market == "US crude") & (A.K == 6) & ~A.sched2 & (A.side == 1)].copy(); tg, _, _, _, cg = load("Gold"); ts5, _, _, _, c5 = load("US 500")
def chg(tt, cc, T, back=300):
    a, ja = px_at(tt, cc, T - back, 600); b, jb = px_at(tt, cc, T + 60, 600); return (b / a - 1) * 1e4 if ja >= 0 and jb > ja else np.nan
W["gold5"] = [chg(tg, cg, ep(x)) for x in W.ts]; W["spx5"] = [chg(ts5, c5, ep(x)) for x in W.ts]
for lab, g in (("all oil up-alarms", W), ("gold also up 5bp+", W[W.gold5 >= 5]), ("gold up 10bp+", W[W.gold5 >= 10]), ("gold up 5bp+ and US 500 down 5bp+", W[(W.gold5 >= 5) & (W.spx5 <= -5)]), ("gold flat or down", W[W.gold5 < 2])):
    if len(g) < 5: print(f"  {lab}: n {len(g)}"); continue
    print(f"  {lab:34s} n {len(g):4d} ({len(g)/7:.1f}/yr) | net follow 60m {g.g60.mean()-4:+6.1f} (t {tday(g,'g60'):+.1f}) 240m {g.g240.mean()-4:+6.1f} (t {tday(g,'g240'):+.1f}; median {g.g240.median()-4:+.1f}; won {(g.g240>4).mean():.0%}; halves {g[g.half==1].g240.mean()-4:+.1f}/{g[g.half==2].g240.mean()-4:+.1f}) 480m {g.g480.mean()-4:+6.1f}")
G = W[(W.gold5 >= 5) & (W.spx5 <= -5)].sort_values("g240", ascending=False); print(G[["ts", "move_bp", "gold5", "spx5", "g60", "g240"]].round(0).head(12).to_string(index=False)); print(G[["ts", "move_bp", "gold5", "spx5", "g60", "g240"]].round(0).tail(6).to_string(index=False))
