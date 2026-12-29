import sys; sys.path.insert(0, "/home/claude/qlab/runs/research/checker523"); sys.dont_write_bytecode = True
from eng import *
A_, B_ = "2024", "2026"; YRS = 2 + 335 / 366  # 1 Jan 2024 - 30 Nov 2026
D5 = {c: load5(c).loc[A_:B_] for c in COINS}; D = {c: to15(D5[c]) for c in COINS}; PP = {c: prep(D[c]) for c in COINS}
def allc(maskf=lambda P: P["g"] >= 0.02, **kw): return pd.concat([run(PP[c], maskf(PP[c]), **kw).assign(coin=c) for c in COINS], ignore_index=True)
def sec(s): print("\n" + "=" * 8 + " " + s, flush=True)
J = allc(); print("base judged:", st(J))
# ---------------- 3c five-minute engine
def run5(c, through=0.0, ex_through=0.0005, delay=0, stopk=12, depth=2.5, gain=0.02):
    P = PP[c]; b = D5[c]; t5 = b.index.values.astype("datetime64[s]").astype("int64"); o, h, l, cl, v = (b[k].values.astype(float) for k in "ohlcv"); d5 = t5 // 86400; n5 = len(t5)
    tp = (h + l + cl) / 3; pv = pd.Series(tp * v).groupby(d5).cumsum().values; vv = pd.Series(v).groupby(d5).cumsum().values; vw5 = np.where(vv > 0, pv / np.where(vv > 0, vv, 1), cl)
    t15 = P["idx"].values.astype("datetime64[s]").astype("int64"); C, vw, A, day, bi, g = P["C"], P["vw"], P["A"], P["day"], P["bi"], P["g"]; n = len(C); out = []; i = 100
    while i < n - 2:
        if not (g[i] >= gain and 8 <= bi[i] < 92 and A[i] == A[i]) or day[i + 1] != day[i]: i += 1; continue
        bid = vw[i] * (1 - depth * A[i])
        if bid >= C[i]: i += 1; continue
        T0 = t15[i + 1]; p0 = np.searchsorted(t5, T0)
        if p0 >= n5 or t5[p0] != T0: i += 1; continue
        p = -1
        for q in range(p0 + delay, min(p0 + 3, n5)):
            if t5[q] >= T0 + 900: break
            if l[q] < bid * (1 - through): p = q; break
        if p < 0: i += 1; continue
        e = min(bid, o[p]); q = p
        while True:
            last = q + 1 >= n5 or d5[q + 1] != d5[p]
            if q > p and h[q] >= vw5[q - 1] * (1 + ex_through): x = max(vw5[q - 1], o[q]); r = x / e - 1; why = "vwap"; break
            if stopk and t5[q] % 900 == 600 and cl[q] < e * (1 - stopk * A[i]) and not last: x = o[q + 1]; r = x / e - 1 - TAK; why = "stop"; q += 1; break
            if last: x = cl[q]; r = x / e - 1 - TAK; why = "day end"; break
            q += 1
        out.append((pd.Timestamp(t5[p], unit="s", tz="UTC"), r * 100, why, p - p0, (q - p) * 5, (cl[p] / e - 1) * 100, (cl[min(p + 1, n5 - 1)] / e - 1) * 100, c)); i = np.searchsorted(t15, t5[q] - t5[q] % 900) + 1
    return pd.DataFrame(out, columns=["t", "r", "why", "sub", "mins", "c5", "c10", "coin"])
def all5(**kw): return pd.concat([run5(c, **kw) for c in COINS], ignore_index=True)
sec("3c FIVE-MINUTE PLACEMENT AND FILL")
F = all5(); print("  5m engine (bid live for the 15 min after the signal; sell at 5m-updated VWAP, needs 0.05% trade-through):", st(F)); print("     by year " + " ".join(f"{y}:{g.r.sum():+.0f} ({len(g)})" for y, g in F.groupby(F.t.dt.year)) + " | by exit: " + " | ".join(f"{k}: {len(g)} at {g.r.mean():+.2f}%" for k, g in F.groupby("why")) + f" | coins up {(F.groupby('coin').r.sum() > 0).sum()}/10")
print("     which 5m sub-bar filled: " + " | ".join(f"min {s * 5}-{s * 5 + 5}: {len(g)} at {g.r.mean():+.3f}%" for s, g in F.groupby("sub")) + " | 5m close of the fill bar v entry: mean %+.2f%%, below entry %.0f%% | next 5m close: mean %+.2f%%" % (F.c5.mean(), (F.c5 < 0).mean() * 100, F.c10.mean()) + " | median hold %d min, mean %d min" % (F.mins.median(), F.mins.mean()))
F.to_csv("/home/claude/qlab/runs/research/checker523/judged_5m.csv", index=False)
for kw, nm in ((dict(ex_through=0), "5m engine, exit touch (no trade-through needed)"), (dict(ex_through=.001), "5m engine, exit needs 0.10% through"), (dict(through=.001), "5m engine, entry 0.1% through"), (dict(through=.002), "5m engine, entry 0.2% through"), (dict(through=.003), "5m engine, entry 0.3% through"), (dict(through=.003, ex_through=.001), "5m, entry 0.3% through + exit 0.1% through"), (dict(delay=1), "5m engine, order live only from minute 5 (slow placement)")):
    T = all5(**kw); print(f"  {nm}: {st(T)} | by year " + " ".join(f"{y}:{g.r.sum():+.0f}" for y, g in T.groupby(T.t.dt.year)), flush=True)
