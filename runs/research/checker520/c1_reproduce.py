# Check 1: campaign tables (book's own engine v my own simulation) and zone tags (owner's file v my own tagging), all ten coins.
# Also builds the working table camp.pkl (deleted at the end) with fill tags, placement tags, grids, v1 and features.
import sys, io, os, re, contextlib, time; sys.path.insert(0, "runs/research/checker520")
from lib import *
# --- the book's own engine, patched exactly as the owner does, to give the baseline
s2 = open("src/research/dk_v2_review.py").read().split('d = A.coin("BTCUSDT")')[0].split("import os, sys, re, numpy as np, pandas as pd")[1]
a = 'out.append((U[j], res / lvl * 100, sum(done), U[k1].hour if k1 is not None else -1))'; assert a in s2; s2 = s2.replace(a, 'out.append((U[j], res / lvl * 100, sum(done), k1 if k1 is not None else -1, rungs[0]))')
a = 'columns=["t", "r", "n", "fh"]'; assert a in s2; s2 = s2.replace(a, 'columns=["t", "r", "n", "k1", "px"]'); ns = {}; exec("import os, sys, re, numpy as np, pandas as pd\n" + s2, ns)
own = pd.read_csv("runs/research/maps/dkv2_upper_half_unseen.csv"); own["t"] = pd.to_datetime(own.t, utc=True)
allr = []; ST = {}
for c in COINS:
    t0 = time.time(); d = bars(c); E = ns["run"](d, wts=WTS).reset_index(); M = simulate(d)
    assert len(E) == len(M), (c, len(E), len(M))
    dr = np.abs(E.r.values - M.r.values).max(); same = (E.t.values == M.t.values).all() and (E.k1.values == M.k1.values).all() and (E.n.values == M.n.values).all()
    st = state(d); U = d.index
    M["zone_fill"], M["pos_fill"] = zip(*[tag(st, U[k], p) for k, p in zip(M.k1, M.px)])
    M["zone_place"], M["pos_place"] = zip(*[tag(st, U[j], p) for j, p in zip(M.j, M.px)])
    o = own[own.coin == c].reset_index(drop=True); mo = M.merge(o[["t", "r", "zone"]], on="t", how="outer", suffixes=("", "_o"), indicator=True)
    nb = (mo._merge != "both").sum(); zmis = (mo.zone_fill != mo.zone).sum(); rmis = np.nanmax(np.abs(mo.r - mo.r_o))
    print(f"{c:5s} campaigns engine {len(E)} mine {len(M)} | identical starts/first fills/rungs: {same} | max |r diff| v engine {dr:.2e} | v owner file: unmatched rows {nb}, max |r diff| {rmis:.2e}, zone mismatches {zmis} | {time.time() - t0:.0f}s", flush=True)
    M["coin"] = c; M["tfill"] = U[M.k1.values]; M["texit"] = U[M.kx.values]
    # features known at placement (own code)
    dl = daily(d); dd_ = M.t.dt.floor("1D"); H, L, C = d.high.values, d.low.values, d.close.values
    M["d_hi20"] = M.px.values / dl.hi20.reindex(dd_).values - 1; M["ema_up"] = dl.ema_up.reindex(dd_).fillna(False).values.astype(float); M["sma_up"] = dl.up.reindex(dd_).fillna(False).values.astype(float)
    M["atrp"] = dl.atrp.reindex(dd_).values; M["ret20"] = dl.ret20.reindex(dd_).values
    M["fall4_place"] = [(H[j - 16:j].max() - p) / p for j, p in zip(M.j, M.px)]; M["fall4_fill"] = [(H[max(k - 16, 0):k].max() - p) / p for k, p in zip(M.k1, M.px)]
    lr = np.diff(np.log(C)); M["rv24"] = [lr[j - 97:j - 1].std() * np.sqrt(96) for j in M.j]; M["gap"] = [C[j - 1] / p - 1 for j, p in zip(M.j, M.px)]
    # other grids and scanner v1
    for off in (1, 2, 3):
        so = state(d, off); M[f"zf{off}"] = [tag(so, U[k], p)[0] for k, p in zip(M.k1, M.px)]; M[f"zp{off}"] = [tag(so, U[j], p)[0] for j, p in zip(M.j, M.px)]
    s1 = state(d, 0, V1); M["zf_v1"] = [tag(s1, U[k], p)[0] for k, p in zip(M.k1, M.px)]; M["zp_v1"] = [tag(s1, U[j], p)[0] for j, p in zip(M.j, M.px)]
    # every possible placement slot (07:00 and 13:00 UTC), tagged at placement: used for placebo and cross-coin tests
    sl = np.nonzero(np.isin(U.hour, (7, 13)) & (U.minute == 0))[0]; sl = sl[sl >= 96]; lv = np.array([L[j - 96:j].min() * 0.997 for j in sl])
    g = pd.DataFrame({"t": U[sl], "lvl": lv}); g["zone"], g["pos"] = zip(*[tag(st, U[j], p) for j, p in zip(sl, lv)]); g["coin"] = c; g.to_pickle(f"{CACHE}/grid_{c}.pkl")
    pd.to_pickle({k: v for k, v in st.items() if k != "d4"}, f"{CACHE}/state_{c}.pkl"); allr.append(M)
T = pd.concat(allr, ignore_index=True)
b = pd.concat([pd.read_pickle(f"{CACHE}/grid_BTC.pkl")]).set_index("t"); bd = daily(bars("BTC")); dd_ = T.t.dt.floor("1D")
T["btc_ema_up"] = bd.ema_up.reindex(dd_).fillna(False).values.astype(float); T["btc_ret20"] = bd.ret20.reindex(dd_).values; T["btc_zone"] = b.zone.reindex(T.t).values
T["week"] = T.t.dt.tz_localize(None).dt.to_period("W").astype(str); T["year"] = T.t.dt.year
T.to_pickle(f"{CACHE}/camp.pkl"); T.drop(columns=["j", "kx"]).to_csv(f"{OUT}/campaigns_checker.csv", index=False)
def ln(g): return f"{len(g):5d} | {g.r.mean():+.3f} each | total {g.r.sum():+7.1f} | won {(g.r > 0).mean():3.0%}"
for nm, col in (("FILL-time tag (owner's)", "zone_fill"), ("PLACEMENT-time tag", "zone_place")):
    print(f"\n== {nm}")
    for c in COINS: g = T[T.coin == c]; u = g[col] == "range: upper half"; print(f"  {c:5s} upper half {ln(g[u])} || rest {ln(g[~u])} || {'worse' if g[u].r.mean() < g[~u].r.mean() else 'NOT worse'}")
    N = T[T.coin != "BTC"]; h = N.t.median(); u = N[col] == "range: upper half"; print(f"  nine unseen coins, split at {h:%d %b %Y}")
    for lab, m in (("all", N.t > "2000"), ("first half", N.t < h), ("second half", N.t >= h)): print(f"   {lab:12s} upper half {ln(N[u & m])} || rest {ln(N[~u & m])}")
    for z in ZN:
        g = N[N[col] == z]
        if len(g): print(f"     {z:32s} {ln(g)} | first half {g[g.t < h].r.mean():+.3f} second half {g[g.t >= h].r.mean():+.3f}")
    g = T[T.coin == "BTC"]; print("   BTC by zone: " + " | ".join(f"{z.split(': ')[1]} n{(g[col] == z).sum()} {g[g[col] == z].r.mean():+.3f}" for z in ZN if (g[col] == z).sum()))
