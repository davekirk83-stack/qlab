"""Doc 544 - Coil: pullback / staggered entry. Rules: runs/research/coil_entry/RULES.md (committed first)."""
import sys, numpy as np, pandas as pd
sys.path.insert(0, "src/research"); import coil_vol_stop as V
CE = V.CE; NC = V.NC; P = CE.P; TZ = "America/New_York"
def simulate(F, sig, m1, mode="M", k=0.0, W=0):
    ti = m1.index.values.astype("datetime64[ns]").astype("int64"); O, H, L, C = (m1[x].values for x in ("open", "high", "low", "close"))
    ny = F.index.tz_convert(TZ); mins = ny.hour * 60 + ny.minute; dow = ny.dayofweek
    closed = ((mins >= 955) & (mins < 1085)) | (dow == 5) | ((dow == 6) & (mins < 1085)) | ((dow == 4) & (mins >= 955))
    tday = (ny + pd.Timedelta(hours=6)).date; bt = F.index.values.astype("datetime64[ns]").astype("int64"); FIVE = 5 * 60 * 10**9; MIN = 60 * 10**9; cl = F.close.values
    T = []; busy = -1; last_exit_bar = -10**9; count = {}
    def run(k0, e, side):
        stop = e - side * P["stop"]; best = e; j = k0
        while j < len(ti):
            if (j - k0) % 5 == 0:
                q = pd.Timestamp(ti[j], tz="UTC").tz_convert(TZ); mq = q.hour * 60 + q.minute
                if 955 <= mq < 1085: return O[j], "day end", j
            lo, hi = L[j], H[j]
            if side == 1:
                if lo <= stop: return (min(stop, O[j]) if O[j] < stop else stop), ("stop" if stop < e else "trail"), j
                if hi > best:
                    best = hi
                    if best - e >= P["tact"]: stop = max(stop, best - P["toff"])
            else:
                if hi >= stop: return (max(stop, O[j]) if O[j] > stop else stop), ("stop" if stop > e else "trail"), j
                if lo < best:
                    best = lo
                    if e - best >= P["tact"]: stop = min(stop, best + P["toff"])
            j += 1
        return None, None, j
    for i in np.where(sig != 0)[0]:
        if bt[i] + FIVE <= busy or closed[i] or i - last_exit_bar < P["cool"] or count.get(tday[i], 0) >= P["maxd"]: continue
        side = int(sig[i]); k0 = np.searchsorted(ti, bt[i] + FIVE)
        if k0 >= len(ti) or ti[k0] - (bt[i] + FIVE) > 10 * MIN: continue
        legs = []                                   # (entry index, entry price, weight)
        if mode in ("M", "S"): legs.append((k0, O[k0], 1.0 if mode == "M" else 0.5))
        if mode in ("L", "LM", "S"):
            lim = cl[i] - side * k; kend = np.searchsorted(ti, ti[k0] + (W if mode != "S" else 20) * MIN); f = None
            for j in range(k0, min(kend, len(ti))):
                if (L[j] <= lim) if side == 1 else (H[j] >= lim): f = (j, min(lim, O[j]) if side == 1 else max(lim, O[j])); break
            if f: legs.append((f[0], f[1], 1.0 if mode != "S" else 0.5))
            elif mode == "LM" and kend < len(ti) and (O[kend] - cl[i]) * side <= 25: legs.append((kend, O[kend], 1.0))
            if not legs: busy = ti[min(kend, len(ti) - 1)]; continue
        pts = 0.0; jmax = 0; w = 0.0; hows = []
        for (kk, e, wt) in legs:
            x, how, j = run(kk, e, side)
            if how is None: continue
            pts += wt * (x - e) * side; w += wt; jmax = max(jmax, j); hows.append(how)
        if not w: break
        q = pd.Timestamp(ti[legs[0][0]], tz="UTC").tz_convert(TZ); cash = 570 <= q.hour * 60 + q.minute < 960
        T.append(dict(t=pd.Timestamp(ti[legs[0][0]], tz="UTC"), side=side, pts=pts, w=w, how=hows[-1], cash=cash, nlegs=len(legs)))
        busy = ti[jmax]; last_exit_bar = int(np.searchsorted(bt, ti[jmax])); count[tday[i]] = count.get(tday[i], 0) + 1
    return pd.DataFrame(T)
def st(T, a, b):
    t = T[(T.t >= a) & (T.t < b)]; ig = t.pts - t.w * np.where(t.cash, 1.2, 2.2); eq = ig.cumsum()
    return dict(n=len(t), ig=ig.sum(), per=ig.mean() if len(t) else 0, won=(ig > 0).mean() if len(t) else 0, dd=(eq - eq.cummax()).min() if len(t) else 0)
if __name__ == "__main__":
    m1 = NC.minutes(); b = NC.bars5(m1, "2023-12-15"); F = CE.features(b, -1.0); K = F[F.core != 0]; s = np.zeros(len(F), int); mk = (K.pHTF & K.pR).values
    s[F.index.get_indexer(K.index[mk])] = K.core[mk].values; END = str((b.index[-1] + pd.Timedelta(days=1)).date()); R = {}
    V_ = [("control", "M", 0, 0)] + [(f"L {k}/{W}", "L", k, W) for k in (5, 10, 15, 20, 30) for W in (10, 20, 30)] + [(f"LM {k}/{W}", "LM", k, W) for k in (5, 10, 15, 20, 30) for W in (10, 20, 30)] + [(f"S {k}", "S", k, 20) for k in (5, 10, 15, 20, 30)]
    for nm, mode, k, W in V_:
        T = simulate(F, s, m1, mode, float(k), W); T = T[T.t >= "2024-01-01"].reset_index(drop=True); tr, te, al = st(T, "2024-01-01", "2025-12-01"), st(T, "2025-12-01", END), st(T, "2024-01-01", END); R[nm] = (T, tr, te, al)
        print(f"{nm:9s} n {al['n']:4d} won {al['won']:.0%} per trade {al['per']:+5.1f} | TRAIN {tr['ig']:+7.0f} ({tr['per']:+5.1f}, won {tr['won']:.0%}) | TEST {te['ig']:+7.0f} ({te['per']:+5.1f}, won {te['won']:.0%}) | ALL {al['ig']:+7.0f} worst stretch {al['dd']:+6.0f}", flush=True)
        T.to_csv(f"runs/research/coil_entry/trades_{nm.replace(' ', '_').replace('/', '_')}.csv", index=False)
    c = R["control"]; cand = max((x for x in R if x != "control"), key=lambda x: R[x][1]["ig"]); x = R[cand]
    print(f"\nCANDIDATE (most money on TRAIN): {cand}: TRAIN {x[1]['ig']:+.0f} vs control {c[1]['ig']:+.0f} | TEST {x[2]['ig']:+.0f} vs {c[2]['ig']:+.0f} | worst stretch {x[3]['dd']:+.0f} vs {c[3]['dd']:+.0f} | PASS {x[1]['ig'] > c[1]['ig'] and x[2]['ig'] > c[2]['ig'] and x[3]['dd'] >= c[3]['dd']}")
