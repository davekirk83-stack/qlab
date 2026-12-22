"""Checker 420: re-run the coil control with entries blocked in a UTC-hour window. Copy of coil_governors.simulate with a block mask."""
import sys, time, numpy as np, pandas as pd
sys.path.insert(0, "src/research"); import coil_governors as G
V = G.V; CE = G.CE; NC = G.NC; P = G.P; TZ = G.TZ; TICK = G.TICK
def simulate(F, sig, m1, block=None):
    ti = m1.index.values.astype("datetime64[ns]").astype("int64"); O, H, L, C = (m1[k].values for k in ("open", "high", "low", "close"))
    ny = F.index.tz_convert(TZ); mins = ny.hour * 60 + ny.minute; dow = ny.dayofweek
    closed = ((mins >= 955) & (mins < 1085)) | (dow == 5) | ((dow == 6) & (mins < 1085)) | ((dow == 4) & (mins >= 955))
    tday = (ny + pd.Timedelta(hours=6)).date; bt = F.index.values.astype("datetime64[ns]").astype("int64"); FIVE = 5 * 60 * 10**9; atr = F.atr.values
    T = []; busy_until = -1; last_exit_bar = -10**9; count = {}
    for i in np.where(sig != 0)[0]:
        if bt[i] + FIVE <= busy_until or closed[i] or i - last_exit_bar < P["cool"] or count.get(tday[i], 0) >= P["maxd"]: continue
        side = int(sig[i]); k = np.searchsorted(ti, bt[i] + FIVE)
        if k >= len(ti) or ti[k] - (bt[i] + FIVE) > 10 * 60 * 10**9: continue
        if block is not None and block(pd.Timestamp(ti[k], tz="UTC")): continue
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
        busy_until = ti[j]; last_exit_bar = int(np.searchsorted(bt, ti[j])); count[tday[i]] = count.get(tday[i], 0) + 1
    return pd.DataFrame(T)
def utc(a, b): return lambda t: a <= t.hour < b
def lon(a, b): return lambda t: a <= t.tz_convert("Europe/London").hour < b
if __name__ == "__main__":
    t0 = time.time(); M1 = NC.minutes(); G.M1 = M1; P["maxd"] = 5
    PER = {"2024": (G.prep("2023-12-15", None), "2024-01-01", "2027-01-01"), "2020": (G.prep("2019-12-15", "2024-01-05"), "2020-01-01", "2024-01-01")}
    print("prep", round(time.time() - t0), "s", flush=True)
    V_ = {"control": None, "utc07_13": utc(7, 13), "utc07_12": utc(7, 12), "utc08_13": utc(8, 13), "utc06_12": utc(6, 12), "utc07_14": utc(7, 14),
          "utc07_10": utc(7, 10), "lon07_13": lon(7, 13), "lon08_13": lon(8, 13), "lon08_14": lon(8, 14)}
    for v, blk in V_.items():
        row = f"{v:9s}"
        for pn, ((F, s), a, b) in PER.items():
            T = simulate(F, s, M1, blk); T = T[(T.t >= a) & (T.t < b)].reset_index(drop=True); T.to_csv(f"runs/research/checker420/resim_{v}_{pn}.csv", index=False)
            eq = T.ig.cumsum(); row += f" | {pn}: n {len(T):4d} ig {T.ig.sum():+8.0f} dd {(eq - eq.cummax()).min():+6.0f} {T.ig.groupby(T.t.dt.year).sum().round(0).astype(int).to_dict()}"
        print(row, round(time.time() - t0), "s", flush=True)
