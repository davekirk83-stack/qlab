"""Doc 387 - Coil book with AuclairsDad's daily governors. DK 17 Dec 19:44 "Okay investigate that please" (adding his daily loss cap and daily
profit target, rather than only lowering the five-a-day limit, which DK parked at 19:41).
WHAT HE RUNS: his live systems each carry a $4,000 daily loss limit at one NQ contract ($20 a point) = 200 points (posts of 22 Aug 2026; our Ignition
v1 paper book used the same 200). A daily profit target is listed among his governors; its size is not in anything we hold. The CoilIgnition study he
posted has neither - only the trade limit and cool-off (source checked: it tracks the day's result for display only).
FIXED BEFORE THE RUN (this file committed first). The live coil book unchanged (his inputs, price only, gates on, 50 / 47 / 27.5, five a day, cool-off 5),
complete bars, IG spread 1.2 cash / 2.2 otherwise. The day is the trading day from the 18:00 New York reopen. A governor stops NEW entries for the rest
of that day once the day's closed result after cost reaches its level; an open trade is left to its own exit.
  Control: none.
  Loss cap: L200 (his figure), L150, L100.        (With a 50-point stop and five trades a day the worst day is about -260, so 200 can only act after
                                                    four straight losses; 150 and 100 are the proportionate versions for this book.)
  Profit target: G100, G150, G200.
The ONE governor with the most money after IG on 2024-Nov 2026 is the candidate. PASS (goes on the DEMO book; live only on DK's word): it makes more
than the control after IG in 2024-Nov 2026 AND in 2020-23, AND its worst stretch is no deeper than the control's in both. Money first."""
import sys, numpy as np, pandas as pd
sys.path.insert(0, "src/research"); import coil_vol_stop as V
CE = V.CE; NC = V.NC; P = CE.P; TZ = CE.TZ; TICK = CE.TICK
def simulate(F, sig, m1, loss=None, gain=None):
    ti = m1.index.values.astype("datetime64[ns]").astype("int64"); O, H, L, C = (m1[k].values for k in ("open", "high", "low", "close"))
    ny = F.index.tz_convert(TZ); mins = ny.hour * 60 + ny.minute; dow = ny.dayofweek
    closed = ((mins >= 955) & (mins < 1085)) | (dow == 5) | ((dow == 6) & (mins < 1085)) | ((dow == 4) & (mins >= 955))
    tday = (ny + pd.Timedelta(hours=6)).date; bt = F.index.values.astype("datetime64[ns]").astype("int64"); FIVE = 5 * 60 * 10**9; atr = F.atr.values
    T = []; busy_until = -1; last_exit_bar = -10**9; count = {}; dayp = {}
    for i in np.where(sig != 0)[0]:
        if bt[i] + FIVE <= busy_until or closed[i] or i - last_exit_bar < P["cool"] or count.get(tday[i], 0) >= P["maxd"]: continue
        dp = dayp.get(tday[i], 0.0)
        if (loss is not None and dp <= -loss) or (gain is not None and dp >= gain): continue
        side = int(sig[i]); k = np.searchsorted(ti, bt[i] + FIVE)
        if k >= len(ti) or ti[k] - (bt[i] + FIVE) > 10 * 60 * 10**9: continue
        e = O[k]; stop = e - side * 50.0; tgt = e + side * max(round(atr[i] * P["tgt"] / TICK) * TICK, TICK); best = e; how = None; j = k
        while j < len(ti):
            t = ti[j]; nyj = pd.Timestamp(t, tz="UTC").tz_convert(TZ) if (j - k) % 5 == 0 else None
            if nyj is not None and nyj.hour * 60 + nyj.minute >= 955 and nyj.hour * 60 + nyj.minute < 1085: x = O[j]; how = "day end"; break
            lo, hi = L[j], H[j]
            if side == 1:
                if lo <= stop: x = min(stop, O[j]) if O[j] < stop else stop; how = "stop" if stop < e else "trail"; break
                if hi >= tgt: x = tgt; how = "target"; break
                if hi > best:
                    best = hi
                    if best - e >= 47.0: stop = max(stop, best - 27.5)
            else:
                if hi >= stop: x = max(stop, O[j]) if O[j] > stop else stop; how = "stop" if stop > e else "trail"; break
                if lo <= tgt: x = tgt; how = "target"; break
                if lo < best:
                    best = lo
                    if e - best >= 47.0: stop = min(stop, best + 27.5)
            j += 1
        if how is None: break
        nye = pd.Timestamp(ti[k], tz="UTC").tz_convert(TZ); cash = 570 <= nye.hour * 60 + nye.minute < 960; pts = (x - e) * side; ig = pts - (1.2 if cash else 2.2)
        T.append(dict(t=pd.Timestamp(ti[k], tz="UTC"), side=side, pts=pts, ig=ig, how=how, cash=cash, day=tday[i]))
        busy_until = ti[j]; last_exit_bar = int(np.searchsorted(bt, ti[j])); count[tday[i]] = count.get(tday[i], 0) + 1; dayp[tday[i]] = dp + ig
    return pd.DataFrame(T)
def prep(a, b):
    bb = NC.bars5(M1, a, b); F = CE.features(bb, -1.0); K = F[F.core != 0]; s = np.zeros(len(F), int); mk = (K.pHTF & K.pR).values; s[F.index.get_indexer(K.index[mk])] = K.core[mk].values; return F, s
if __name__ == "__main__":
    M1 = NC.minutes(); P["maxd"] = 5
    PER = {"2024-Nov 2026": (prep("2023-12-15", None), "2024-01-01", "2027-01-01"), "2020-23": (prep("2019-12-15", "2024-01-05"), "2020-01-01", "2024-01-01")}
    G = {"control": {}, "L200 (his)": dict(loss=200), "L150": dict(loss=150), "L100": dict(loss=100), "G100": dict(gain=100), "G150": dict(gain=150), "G200": dict(gain=200)}; R = {}
    for g, kw in G.items():
        for pn, ((F, s), a, b) in PER.items():
            T = simulate(F, s, M1, **kw); T = T[(T.t >= a) & (T.t < b)].reset_index(drop=True); eq = T.ig.cumsum(); d = T.groupby("day").ig.sum()
            R[g, pn] = dict(n=len(T), ig=float(T.ig.sum()), dd=float((eq - eq.cummax()).min()), worst_day=float(d.min()), best_day=float(d.max()), yrs=T.ig.groupby(T.t.dt.year).sum().round(0).astype(int).to_dict())
            T.to_csv(f"runs/research/coil_gov_{g.split()[0]}_{pn[:4]}.csv", index=False)
        a, b = R[g, "2024-Nov 2026"], R[g, "2020-23"]
        print(f"{g:11s} | 2024-26: n {a['n']:4d} {a['ig']:+7.0f} worst stretch {a['dd']:+6.0f} worst day {a['worst_day']:+5.0f} best day {a['best_day']:+5.0f} {a['yrs']} | 2020-23: n {b['n']:4d} {b['ig']:+7.0f} worst stretch {b['dd']:+6.0f} worst day {b['worst_day']:+5.0f} {b['yrs']}")
    cand = max((g for g in G if g != "control"), key=lambda g: R[g, "2024-Nov 2026"]["ig"]); c = {p: R["control", p] for p in PER}; x = {p: R[cand, p] for p in PER}
    ok = all(x[p]["ig"] > c[p]["ig"] and x[p]["dd"] >= c[p]["dd"] for p in PER)
    print(f"\nCANDIDATE (most money on 2024-Nov 2026): {cand}\nPASS: {ok}")
