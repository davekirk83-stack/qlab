"""Doc 384 - Coil book: a stop sized to volatility instead of the fixed 50 points. DK 15 Dec: "Presumably you have some useful data from the exercise
and can see where they are failing now" (doc 378: on the demo, 5 of 8 stop-outs were followed by a 55-204 point run the original way within the hour;
live 15-17 Dec: 5 of 11 trades were full 50-point stops).
FIXED BEFORE THE RUN (this file committed first).
BOOK: the live coil book exactly - his panel inputs, price only, BOTH GATES ON, cap 5 a day, cool-off 5 bars, no entries 15:55-18:05 NY, flat 15:55 NY.
DATA: complete 5-minute bars from the Dukascopy 1-minute series (src/research/nq_complete.py), exits walked on the 1-minute path, adverse extreme first.
COSTS: IG spread 1.2 points in New York cash hours, 2.2 otherwise, per round trip.
CONTROL C0: stop 50 / trail arms +47 / trails 27.5 - must reproduce doc 361 (+2,438 after IG, 2024 to the end of the data).
VARIANTS (ATR = the 20-bar ATR on the signal bar; stop floored at 30 and capped at 150 points):
  A-k: stop = k x ATR; trail unchanged (arms +47, trails 27.5).            k = 1.0, 1.5, 2.0, 2.5
  B-k: stop = k x ATR; trail keeps his proportions (arms at 0.94 x stop, trails 0.55 x stop).   k = 1.0, 1.5, 2.0, 2.5
TRAIN 1 Jan 2024 - 30 Nov 2025; TEST 1 Dec 2025 - end of data. The ONE variant with the most money after IG on TRAIN is the candidate.
PASS (candidate replaces the fixed stop on the DEMO book; live changes only on DK's word): the candidate makes more than C0 after IG on TRAIN and on
TEST, AND its worst stretch over the whole period is no deeper than C0's. Anything else: the stop stays as it is. Money first. Not final until
independently rebuilt."""
import sys, numpy as np, pandas as pd
sys.path.insert(0, "src/research"); import coil_ignition_his_panel as HP, nq_complete as NC
CE = HP.CE; P = CE.P; TZ = CE.TZ; TICK = CE.TICK
def simulate(F, sig, m1, stopf, armf, trailf):
    """CE.simulate with the stop / arm / trail distances given per trade as functions of the signal bar's ATR. Everything else identical."""
    ti = m1.index.values.astype("datetime64[ns]").astype("int64"); O, H, L, C = (m1[k].values for k in ("open", "high", "low", "close"))
    ny = F.index.tz_convert(TZ); mins = ny.hour * 60 + ny.minute; dow = ny.dayofweek
    closed = ((mins >= 955) & (mins < 1085)) | (dow == 5) | ((dow == 6) & (mins < 1085)) | ((dow == 4) & (mins >= 955))
    tday = (ny + pd.Timedelta(hours=6)).date; bt = F.index.values.astype("datetime64[ns]").astype("int64"); FIVE = 5 * 60 * 10**9; atr = F.atr.values
    T = []; busy_until = -1; last_exit_bar = -10**9; count = {}
    for i in np.where(sig != 0)[0]:
        if bt[i] + FIVE <= busy_until or closed[i] or i - last_exit_bar < P["cool"] or count.get(tday[i], 0) >= P["maxd"]: continue
        side = int(sig[i]); k = np.searchsorted(ti, bt[i] + FIVE)
        if k >= len(ti) or ti[k] - (bt[i] + FIVE) > 10 * 60 * 10**9: continue
        sd, ad, td = stopf(atr[i]), armf(atr[i]), trailf(atr[i])
        e = O[k]; stop = e - side * sd; tgt = e + side * max(round(atr[i] * P["tgt"] / TICK) * TICK, TICK); best = e; how = None; j = k
        while j < len(ti):
            t = ti[j]; nyj = pd.Timestamp(t, tz="UTC").tz_convert(TZ) if (j - k) % 5 == 0 else None
            if nyj is not None and nyj.hour * 60 + nyj.minute >= 955 and nyj.hour * 60 + nyj.minute < 1085: x = O[j]; how = "day end"; break
            lo, hi = L[j], H[j]
            if side == 1:
                if lo <= stop: x = min(stop, O[j]) if O[j] < stop else stop; how = "stop" if stop < e else "trail"; break
                if hi >= tgt: x = tgt; how = "target"; break
                if hi > best:
                    best = hi
                    if best - e >= ad: stop = max(stop, best - td)
            else:
                if hi >= stop: x = max(stop, O[j]) if O[j] > stop else stop; how = "stop" if stop > e else "trail"; break
                if lo <= tgt: x = tgt; how = "target"; break
                if lo < best:
                    best = lo
                    if e - best >= ad: stop = min(stop, best + td)
            j += 1
        if how is None: break
        nye = pd.Timestamp(ti[k], tz="UTC").tz_convert(TZ); cash = 570 <= nye.hour * 60 + nye.minute < 960
        T.append(dict(t=pd.Timestamp(ti[k], tz="UTC"), side=side, entry=e, exit=x, pts=(x - e) * side, how=how, cash=cash, atr=atr[i], stopd=sd))
        busy_until = ti[j]; last_exit_bar = int(np.searchsorted(bt, ti[j])); count[tday[i]] = count.get(tday[i], 0) + 1
    return pd.DataFrame(T)
def variants():
    V = {"C0 fixed 50/47/27.5": (lambda a: 50.0, lambda a: 47.0, lambda a: 27.5)}
    for k in (1.0, 1.5, 2.0, 2.5):
        s = (lambda kk: (lambda a: float(min(150.0, max(30.0, kk * a)))))(k)
        V[f"A-{k} stop {k}xATR, trail 47/27.5"] = (s, lambda a: 47.0, lambda a: 27.5)
        V[f"B-{k} stop {k}xATR, trail 0.94/0.55 of stop"] = (s, (lambda ss: (lambda a: 0.94 * ss(a)))(s), (lambda ss: (lambda a: 0.55 * ss(a)))(s))
    return V
def stats(T, a, b):
    m = (T.t >= a) & (T.t < b); ig = (T.pts - np.where(T.cash, 1.2, 2.2))[m]; eq = ig.cumsum()
    return dict(n=int(m.sum()), won=float((T.pts[m] > 0).mean()), ig=float(ig.sum()), dd=float((eq - eq.cummax()).min()) if len(eq) else 0.0)
if __name__ == "__main__":
    m1 = NC.minutes(); b = NC.bars5(m1, "2023-12-15"); F = CE.features(b, -1.0); K = F[F.core != 0]; s = np.zeros(len(F), int); mk = (K.pHTF & K.pR).values
    s[F.index.get_indexer(K.index[mk])] = K.core[mk].values; END = str((b.index[-1] + pd.Timedelta(days=1)).date())
    print(f"data to {b.index[-1]}; signal-bar ATR on taken setups: median {np.median(K.atr[mk]):.1f}, 10th-90th pct {np.percentile(K.atr[mk],10):.1f}-{np.percentile(K.atr[mk],90):.1f}")
    R = {}
    for lab, (sf, af, tf) in variants().items():
        T = simulate(F, s, m1, sf, af, tf); T = T[T.t >= "2024-01-01"].reset_index(drop=True); R[lab] = (T, stats(T, "2024-01-01", "2025-12-01"), stats(T, "2025-12-01", END), stats(T, "2024-01-01", END))
        tr, te, al = R[lab][1:]; y = (T.pts - np.where(T.cash, 1.2, 2.2)).groupby(T.t.dt.year).sum().round(0).astype(int).to_dict()
        print(f"{lab:42s} n {al['n']:4d} won {al['won']:.0%} med stop {T.stopd.median():5.1f} | TRAIN {tr['ig']:+7.0f} | TEST {te['ig']:+7.0f} | ALL {al['ig']:+7.0f} worst stretch {al['dd']:+7.0f} | by year {y} | exits {T.how.value_counts().to_dict()}")
        T.to_csv(f"runs/research/coil_vol_stop_{lab.split()[0]}.csv", index=False)
    c = R["C0 fixed 50/47/27.5"]; cand = max((k for k in R if k != "C0 fixed 50/47/27.5"), key=lambda k: R[k][1]["ig"]); x = R[cand]
    ok = x[1]["ig"] > c[1]["ig"] and x[2]["ig"] > c[2]["ig"] and x[3]["dd"] >= c[3]["dd"]
    print(f"\nCANDIDATE (most money on TRAIN): {cand}\n  TRAIN {x[1]['ig']:+.0f} vs control {c[1]['ig']:+.0f} | TEST {x[2]['ig']:+.0f} vs {c[2]['ig']:+.0f} | worst stretch {x[3]['dd']:+.0f} vs {c[3]['dd']:+.0f}\nPASS: {ok}")
