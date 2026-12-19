"""Doc 390 - Coil on 2020-23 with the exits scaled to the price level. DK 19 Dec 13:43: "As I recall Auclair's dad thought any more than 2 years
backtesting was excessive and irrelevant" (his posts: tests 2.5 years only, "that range isn't coming back", 5 Oct 2026; no point testing 2022-23, 20 Sep).
The fair form of his point: his 50 / 47 / 27.5-point exits were set for an index near 25,000-30,000. In 2020-23 it traded at 9,000-16,000, so the same
points were two to three times bigger relative to price. Docs 384-387a judged the book on 2020-23 with unscaled points.
FIXED BEFORE THE RUN (this file committed first). Same book, data and IG costs as doc 384 (costs NOT scaled: IG's spread in points was no smaller then).
Scale = signal bar's close / REF, REF = the median 5-minute close of 2026 in the data. Stop 50 x scale, trail arms 47 x scale, trails 27.5 x scale.
Runs: unscaled and scaled, five a day and one a day, on 2020-23 and on 2024-Nov 2026.
QUESTION (not a pass mark; nothing changes on live or demo from this): does the 2020-23 loss of the five-a-day book go away when the exits are scaled?
Stated in advance: if scaled 2020-23 is still clearly negative, the old years count against the book whatever the price level; if it is about flat or
positive, the unscaled 2020-23 figures in docs 384-387a were an unfair test and should not be leaned on."""
import sys, numpy as np, pandas as pd
sys.path.insert(0, "src/research"); import coil_vol_stop as V
CE = V.CE; NC = V.NC; P = CE.P; TZ = CE.TZ; TICK = CE.TICK
def simulate(F, sig, m1, ref=None):
    ti = m1.index.values.astype("datetime64[ns]").astype("int64"); O, H, L, C = (m1[k].values for k in ("open", "high", "low", "close"))
    ny = F.index.tz_convert(TZ); mins = ny.hour * 60 + ny.minute; dow = ny.dayofweek
    closed = ((mins >= 955) & (mins < 1085)) | (dow == 5) | ((dow == 6) & (mins < 1085)) | ((dow == 4) & (mins >= 955))
    tday = (ny + pd.Timedelta(hours=6)).date; bt = F.index.values.astype("datetime64[ns]").astype("int64"); FIVE = 5 * 60 * 10**9; atr = F.atr.values; cl = F.close.values
    T = []; busy_until = -1; last_exit_bar = -10**9; count = {}
    for i in np.where(sig != 0)[0]:
        if bt[i] + FIVE <= busy_until or closed[i] or i - last_exit_bar < P["cool"] or count.get(tday[i], 0) >= P["maxd"]: continue
        side = int(sig[i]); k = np.searchsorted(ti, bt[i] + FIVE)
        if k >= len(ti) or ti[k] - (bt[i] + FIVE) > 10 * 60 * 10**9: continue
        sc = 1.0 if ref is None else cl[i] / ref; sd, ad, td = 50.0 * sc, 47.0 * sc, 27.5 * sc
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
        nye = pd.Timestamp(ti[k], tz="UTC").tz_convert(TZ); cash = 570 <= nye.hour * 60 + nye.minute < 960; pts = (x - e) * side
        T.append(dict(t=pd.Timestamp(ti[k], tz="UTC"), pts=pts, ig=pts - (1.2 if cash else 2.2), how=how, sd=sd, price=e))
        busy_until = ti[j]; last_exit_bar = int(np.searchsorted(bt, ti[j])); count[tday[i]] = count.get(tday[i], 0) + 1
    return pd.DataFrame(T)
if __name__ == "__main__":
    M1 = NC.minutes(); out = []
    def prep(a, b):
        bb = NC.bars5(M1, a, b); F = CE.features(bb, -1.0); K = F[F.core != 0]; s = np.zeros(len(F), int); mk = (K.pHTF & K.pR).values; s[F.index.get_indexer(K.index[mk])] = K.core[mk].values; return F, s
    FA, sA = prep("2023-12-15", None); REF = float(FA.close[FA.index >= "2026-01-01"].median()); FB, sB = prep("2019-12-15", "2024-01-05")
    print(f"REF (median 2026 close) {REF:.0f}; median close by year: " + ", ".join(f"{y} {v:.0f}" for y, v in pd.concat([FB.close, FA.close]).groupby(lambda t: t.year).median().items()))
    for cap in (5, 1):
        P["maxd"] = cap
        for lab, ref in (("unscaled", None), ("scaled", REF)):
            for pn, F, s, a, b in (("2020-23", FB, sB, "2020-01-01", "2024-01-01"), ("2024-Nov 2026", FA, sA, "2024-01-01", "2027-01-01")):
                T = simulate(F, s, M1, ref); T = T[(T.t >= a) & (T.t < b)].reset_index(drop=True); eq = T.ig.cumsum()
                print(f"cap {cap} {lab:8s} {pn:13s}: n {len(T):4d} won {(T.pts > 0).mean():.0%} median stop {T.sd.median():5.1f} after IG {T.ig.sum():+7.0f} worst stretch {(eq - eq.cummax()).min():+7.0f} by year {T.ig.groupby(T.t.dt.year).sum().round(0).astype(int).to_dict()} stops {int((T.how == 'stop').sum())} trails {int((T.how == 'trail').sum())}")
    P["maxd"] = 5
