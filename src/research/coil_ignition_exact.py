"""Doc 350 - AuclairsDad's own Sierra Chart study "CoilIgnition", coded EXACTLY from his source (DK 5 Dec 07:34: "Something auclair's dad was messing
around with which might be helpful"; source saved in docs/auclairsdad/CoilIgnition_part1/2.cpp.txt). Every rule and default below is his, not ours.

CORE SETUP on bar i (his 5 parameters; 5-minute bars, his stated chart):
  ATR = Wilder ATR(50). Coil = highest high / lowest low of the 20 bars ending at i-1; coiled if (coil high - coil low) / ATR[i-1] <= 4.0.
  Ignited if true range[i] / ATR[i-1] >= 1.5. Break: close[i] > coil high (long) / < coil low (short).
  Close position in the bar >= 0.70 (long) / <= 0.30 (short). Delta share = (ask vol - bid vol) / volume >= +0.15 (long) / <= -0.15 (short).
FILTERS as he shipped them: (1) trend ON: close above EMA36 and EMA72 and EMA36 > EMA72 (mirror for shorts); (2) range expansion ON:
  (high - low) / mean true range of the 20 coil bars >= 1.3; (3) displacement efficiency OFF (logged): (|close-open| / ATR[i-1]) / (|delta| / mean |delta| of the coil) >= 0.60.
EXITS as he shipped them (NQ tick 0.25): hard stop 80 ticks (20 pts); once 200 ticks (50 pts) in favour the stop trails 40 ticks (10 pts) behind the
  best price; target 5 x ATR[i]; time stop 40 bars after entry; flat at 15:55, no entries 15:55-18:05 and from Friday 15:55 to Sunday 18:05
  (taken as New York time); at most 5 trades per trading day (day starts 18:00 NY); 5-bar cooloff after an exit; one position; no breakeven lock.
  Signal on the bar close, market order: filled at the next 1-minute open.

DATA. (A) TRUE order flow = the fair test: CME NQ trades with aggressor side, 5-minute bars, 1 Apr-20 Nov 2026 (data_nq_cache/nq_true_delta_5m.csv.gz).
  (B) 2020-Nov 2025, where we only have a tick-rule stand-in for delta on CFD bars: the 0.15 threshold is replaced by the stand-in value at the same
  percentile as 0.15 holds in the true data (measured on the Apr-Nov 2026 overlap). An APPROXIMATION, labelled as such; never the basis for rejecting his idea.
  Path inside each bar for stops, trail and target: Dukascopy 1-minute US Tech 100 (bid); within a minute the adverse extreme is taken first.
COSTS reported three ways: none; 0.5 pt (futures: a tick each way); IG: 1.2 pts in New York cash hours, 2.2 outside.

FIXED BEFORE THE RUN. The config judged is the one he shipped (filters 1 and 2 on, 3 off). Core-only and each filter on/off are shown because his
logger exists to measure exactly that (forward 10/25/50-bar moves of every core setup, by filter pass/fail), but none is picked from.
REPORT money first: trades, trades a day, win rate, average winner and loser, points a trade and in total (gross, futures cost, IG cost), by month,
exit reasons, longs against shorts; beside his own published figures (3.5-5 trades a day, 56-57% won, +41 / -38 pts, +7-8 pts a trade)."""
import glob, sys, numpy as np, pandas as pd
TZ = "America/New_York"; TICK = 0.25
P = dict(atr=50, coil=20, maxc=4.0, minexp=1.5, cpos=0.70, dsh=0.15, f1=36, f2=72, rexp=1.3, eff=0.60, stop=80 * TICK, tact=200 * TICK, toff=40 * TICK, tgt=5.0, tbars=40, maxd=5, cool=5)

def wilder_atr(h, l, c, n):
    pc = np.r_[c[0], c[:-1]]; tr = np.maximum(h - l, np.maximum(np.abs(h - pc), np.abs(l - pc))); tr[0] = h[0] - l[0]; a = np.empty(len(tr)); a[0] = tr[0]
    for i in range(1, len(tr)):
        if i < n: a[i] = (a[i - 1] * i + tr[i]) / (i + 1)
        elif i == n: a[i] = tr[i - n + 1:i + 1].mean()
        else: a[i] = (a[i - 1] * (n - 1) + tr[i]) / n
    return tr, a

def features(d, dsh):
    o, h, l, c = (d[k].values.astype(float) for k in ("open", "high", "low", "close")); vol = d.vol.values.astype(float); dl = d.delta.values.astype(float)
    tr, atr = wilder_atr(h, l, c, P["atr"]); S = pd.Series; n = P["coil"]
    ch = S(h).rolling(n).max().shift(1).values; cl = S(l).rolling(n).min().shift(1).values; ra = np.r_[np.nan, atr[:-1]]
    contract = (ch - cl) / ra; expa = tr / ra; rng = h - l; cpos = np.where(rng > 0, (c - l) / np.where(rng > 0, rng, 1), 0.5); ds = np.where(vol > 0, dl / np.where(vol > 0, vol, 1), 0.0)
    ef = S(c).ewm(span=P["f1"], adjust=False).mean().values; es = S(c).ewm(span=P["f2"], adjust=False).mean().values
    bull = (c > ef) & (c > es) & (ef > es); bear = (c < ef) & (c < es) & (ef < es)
    coiled = contract <= P["maxc"]; ign = expa >= P["minexp"]
    L = coiled & ign & (c > ch) & (cpos >= P["cpos"]) & (ds >= dsh); Sh = coiled & ign & (c < cl) & (cpos <= 1 - P["cpos"]) & (ds <= -dsh)
    core = np.where(L, 1, np.where(Sh, -1, 0)); warm = P["atr"] + P["coil"] + 5; core[:warm] = 0
    rexp = rng / S(tr).rolling(n).mean().shift(1).values; ad = np.abs(dl); dn = ad / S(ad).rolling(n).mean().shift(1).values
    eff = np.where(dn > 0.01, (np.abs(c - o) / ra) / np.where(dn > 0.01, dn, 1), 0.0)
    F = pd.DataFrame(dict(core=core, atr=atr, close=c, pHTF=np.where(core == 1, bull, np.where(core == -1, bear, False)), pR=rexp >= P["rexp"], pE=eff >= P["eff"], ds=ds, contract=contract, expa=expa, rexp=rexp, eff=eff), index=d.index)
    for k in (10, 25, 50): F[f"f{k}"] = (S(c).shift(-k).values - c) * core
    return F

def simulate(F, sig, m1):
    """sig: array of -1/0/1 on F's bars (already filtered). m1: 1-minute path (UTC index; open/high/low/close). Returns trades."""
    ti = m1.index.values.astype("datetime64[ns]").astype("int64"); O, H, L, C = (m1[k].values for k in ("open", "high", "low", "close"))
    ny = F.index.tz_convert(TZ); mins = ny.hour * 60 + ny.minute; dow = ny.dayofweek
    closed = ((mins >= 955) & (mins < 1085)) | (dow == 5) | ((dow == 6) & (mins < 1085)) | ((dow == 4) & (mins >= 955))
    tday = (ny + pd.Timedelta(hours=6)).date; bt = F.index.values.astype("datetime64[ns]").astype("int64"); FIVE = 5 * 60 * 10**9; atr = F.atr.values
    T = []; busy_until = -1; last_exit_bar = -10**9; count = {}
    for i in np.where(sig != 0)[0]:
        if bt[i] + FIVE <= busy_until or closed[i] or i - last_exit_bar < P["cool"] or count.get(tday[i], 0) >= P["maxd"]: continue
        side = int(sig[i]); k = np.searchsorted(ti, bt[i] + FIVE)
        if k >= len(ti) or ti[k] - (bt[i] + FIVE) > 10 * 60 * 10**9: continue
        e = O[k]; stop = e - side * P["stop"]; tgt = e + side * max(round(atr[i] * P["tgt"] / TICK) * TICK, TICK); best = e; t_end = bt[i] + FIVE + (P["tbars"] + 1) * FIVE; how = None; j = k
        while j < len(ti):
            t = ti[j]; nyj = pd.Timestamp(t, tz="UTC").tz_convert(TZ) if (j - k) % 5 == 0 else None
            if t >= t_end: x = O[j]; how = "time"; break
            if nyj is not None and nyj.hour * 60 + nyj.minute >= 955 and nyj.hour * 60 + nyj.minute < 1085: x = O[j]; how = "day end"; break
            lo, hi = L[j], H[j]
            if side == 1:
                if lo <= stop: x = min(stop, O[j]) if O[j] < stop else stop; how = "stop" if stop < e else "trail"; break
                if hi >= tgt: x = tgt; how = "target"; break
                if hi > best:
                    best = hi
                    if best - e >= P["tact"]: stop = max(stop, best - P["toff"])
            else:
                if hi >= stop: x = max(stop, O[j]) if O[j] > stop else stop; how = "stop" if stop > e else "trail"; break
                if lo <= tgt: x = tgt; how = "target"; break
                if lo < best:
                    best = lo
                    if e - best >= P["tact"]: stop = min(stop, best + P["toff"])
            j += 1
        if how is None: break
        nye = pd.Timestamp(ti[k], tz="UTC").tz_convert(TZ); cash = 570 <= nye.hour * 60 + nye.minute < 960
        T.append(dict(t=pd.Timestamp(ti[k], tz="UTC"), side=side, entry=e, exit=x, pts=(x - e) * side, how=how, cash=cash, mins=(ti[j] - ti[k]) / 6e10))
        busy_until = ti[j]; last_exit_bar = int(np.searchsorted(bt, ti[j])); count[tday[i]] = count.get(tday[i], 0) + 1
    return pd.DataFrame(T)

def rep(T, lab, days):
    if len(T) < 5: print(f"  {lab}: {len(T)} trades"); return
    g = T.pts; fut = g - 0.5; ig = g - np.where(T.cash, 1.2, 2.2); w = g[g > 0]; lo = g[g <= 0]; m = (ig.groupby(T.t.dt.strftime("%Y-%m")).sum()).round(0).astype(int)
    print(f"  {lab}: {len(T)} trades ({len(T)/days:.1f}/day) won {(g > 0).mean()*100:.0f}% avg win {w.mean():+.1f} avg loss {lo.mean():+.1f} | per trade gross {g.mean():+.2f} futures {fut.mean():+.2f} IG {ig.mean():+.2f} pts"
          f" | total gross {g.sum():+.0f} futures {fut.sum():+.0f} IG {ig.sum():+.0f} | t(IG) {ig.mean()/ig.std()*np.sqrt(len(ig)):.2f} | long {int((T.side == 1).sum())} ({g[T.side == 1].mean():+.1f}) short {int((T.side == -1).sum())} ({g[T.side == -1].mean():+.1f})"
          f" | exits {T.how.value_counts().to_dict()} | IG by month {m.tolist() if len(m) <= 12 else (ig.groupby(T.t.dt.year).sum()).round(0).astype(int).to_dict()}")

if __name__ == "__main__":
    fs = sorted(set(glob.glob("data_dukas/USATECHIDXUSD_*1m.csv.gz")) | set(glob.glob("data_dukas/USATECHIDXUSD_1m.csv.gz")))
    m1 = pd.concat([pd.read_csv(f, usecols=["ts", "open", "high", "low", "close"], parse_dates=["ts"]) for f in fs]).drop_duplicates("ts").set_index("ts").sort_index(); m1.index = pd.to_datetime(m1.index, utc=True)
    # ---------------- (A) true order flow
    t = pd.read_csv("data_nq_cache/nq_true_delta_5m.csv.gz", index_col=0, parse_dates=True); t["delta"] = t.buy.astype("int64") - t.sell.astype("int64"); t.index = pd.to_datetime(t.index, utc=True)
    F = features(t, P["dsh"]); days = len(set(F.index.tz_convert(TZ).date[F.index.dayofweek < 5])); c = F.core.values
    print(f"(A) TRUE CME ORDER FLOW, {F.index[0].date()} to {F.index[-1].date()} ({days} weekdays): core setups {int((c != 0).sum())} ({(c != 0).sum()/days:.1f}/day; long {int((c == 1).sum())}, short {int((c == -1).sum())})")
    K = F[F.core != 0]
    print("  his logger's question - forward move in points, core setups, by filter (pass / fail):")
    for nm, col in (("1 trend (shipped ON)", "pHTF"), ("2 range expansion (shipped ON)", "pR"), ("3 efficiency (shipped OFF)", "pE")):
        a, b = K[K[col]], K[~K[col]]; print(f"    {nm:32s} n {len(a):4d} / {len(b):4d} | 10 bars {a.f10.mean():+.1f} / {b.f10.mean():+.1f} | 25 bars {a.f25.mean():+.1f} / {b.f25.mean():+.1f} | 50 bars {a.f50.mean():+.1f} / {b.f50.mean():+.1f}")
    print(f"    all core setups: 10 bars {K.f10.mean():+.1f}, 25 bars {K.f25.mean():+.1f}, 50 bars {K.f50.mean():+.1f} pts")
    out = {}
    for lab, mask in (("AS SHIPPED (filters 1+2)", K.pHTF & K.pR), ("core only", K.pHTF | True), ("trend only", K.pHTF), ("range expansion only", K.pR), ("all three filters", K.pHTF & K.pR & K.pE)):
        s = np.zeros(len(F), int); s[F.index.get_indexer(K.index[mask.values])] = K.core[mask.values].values; T = simulate(F, s, m1); out[lab] = T; rep(T, lab, days)
    out["AS SHIPPED (filters 1+2)"].to_csv("runs/research/coil_ignition_exact_true.csv", index=False); K.to_csv("runs/research/coil_ignition_exact_setups_true.csv")
    # ---------------- (B) stand-in delta, 2020-Nov 2025 (approximation)
    near = pd.read_csv("data_nq_cache/nq_5m.csv", index_col=0, parse_dates=True); near.index = pd.to_datetime(near.index, utc=True); ov = near.index.intersection(t.index)
    tds = ((t.buy - t.sell) / (t.buy + t.sell).replace(0, np.nan)).abs().reindex(ov).dropna(); pct = float((tds < P["dsh"]).mean()); sds = (near.delta / near.vol.replace(0, np.nan)).abs().reindex(ov).dropna(); thr = float(sds.quantile(pct))
    print(f"\n(B) STAND-IN DELTA (approximation): 0.15 is the {pct*100:.1f}th percentile of true |delta share|; the same percentile of the stand-in is {thr:.4f}; sign agreement of stand-in with true delta on the overlap: {float((np.sign(near.delta.reindex(ov)) == np.sign((t.buy - t.sell).reindex(ov))).mean())*100:.0f}%")
    hist = pd.concat([pd.read_csv(f, index_col=0, parse_dates=True) for f in sorted(glob.glob("data_nq_cache/nq_5m_20*.csv.gz"))]); hist.index = pd.to_datetime(hist.index, utc=True); hist = hist[~hist.index.duplicated()].sort_index()
    for lab, dd in (("stand-in on the SAME window as (A), for comparison", near[(near.index >= t.index[0]) & (near.index <= t.index[-1])]), ("stand-in 2020-Nov 2025 (years his code was never fitted to by us)", hist[hist.index < "2025-12-01"])):
        Fb = features(dd, thr); Kb = Fb[Fb.core != 0]; dy = len(set(Fb.index.tz_convert(TZ).date[Fb.index.dayofweek < 5])); s = np.zeros(len(Fb), int); mk = (Kb.pHTF & Kb.pR).values; s[Fb.index.get_indexer(Kb.index[mk])] = Kb.core[mk].values
        T = simulate(Fb, s, m1); print(f"  {lab}: core setups {len(Kb)} ({len(Kb)/dy:.1f}/day)"); rep(T, "AS SHIPPED", dy)
        if "2020" in lab: T.to_csv("runs/research/coil_ignition_exact_standin_2020_25.csv", index=False)
