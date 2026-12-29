"""Doc 519 - MAP (no rule): the two crypto paper books' campaigns scored by WHERE the first bid filled in the market's structure.
Range maps (docs 507, 511): a resting bid at a range edge wins 44% (36% when reached on a spike), about 40% against the daily trend; a lost range low is
a coin toss. Both paper books rest bids. Campaigns are the books' own backtests, unchanged (as src/research/map_bids_hit_fast.py, doc 509).
ZONE of the first fill, from the structure scanner (v2, 4-hour bars) at the last COMPLETED 4-hour bar before the fill:
  range live: fill BELOW the range low / bottom fifth / lower middle (0.2-0.5) / upper half
  no range live: last range broke DOWN (under 10 days ago / longer) / last range broke UP (under 10 days / longer)
A zone matters only if it is clearly different in BOTH halves of the record."""
import warnings; warnings.filterwarnings("ignore")
import sys, io, contextlib; sys.path.insert(0, "src")
import numpy as np, pandas as pd
sys.path.insert(0, "src/research"); import structure_scanner as S
_ST = {}
def zone(U, H, L, C, kf, px):
    key = id(U)
    if key not in _ST:
        d4 = pd.DataFrame({"open": C, "high": H, "low": L, "close": C, "vol": 1.0}, index=U).resample("4h").agg({"open": "first", "high": "max", "low": "min", "close": "last", "vol": "sum"}).dropna(); cl, cur, X = S.walk(d4); n = len(d4); RH = np.full(n, np.nan); RL = np.full(n, np.nan); ld = np.zeros(n); si = np.full(n, np.nan); brk = np.zeros(n)
        for r in cl + ([cur] if cur else []):
            e = r.get("end", n); RH[r["det"]:e] = r["RH"]; RL[r["det"]:e] = r["RL"]
            if "end" in r: brk[r["end"]] = r["exit"]
        a = 0; b = -1
        for i in range(n):
            if brk[i] != 0: a, b = brk[i], i
            ld[i] = a; si[i] = (i - b) / 6 if b >= 0 else np.nan
        _ST[key] = (d4.index + pd.Timedelta(hours=4), RH, RL, ld, si)
    ix, RH, RL, ld, si = _ST[key]; i = ix.searchsorted(U[kf], side="right") - 1
    if i < 0: return "no data"
    if np.isfinite(RH[i]):
        p = (px - RL[i]) / (RH[i] - RL[i]); return "range: below the low" if p < 0 else "range: bottom fifth" if p < 0.2 else "range: lower middle" if p < 0.5 else "range: upper half"
    if ld[i] < 0: return "no range: broke DOWN <10d ago" if si[i] < 10 else "no range: broke down longer ago"
    if ld[i] > 0: return "no range: broke UP <10d ago" if si[i] < 10 else "no range: broke up longer ago"
    return "no data"
def feats(U, H, L, C, kf, px):
    s = pd.Series(C, index=U); dl = pd.DataFrame({"h": pd.Series(H, index=U).resample("1D").max(), "l": pd.Series(L, index=U).resample("1D").min(), "c": s.resample("1D").last()}).dropna()
    adr = ((dl.h - dl.l) / dl.c).rolling(14).mean().shift(1); up = (dl.c.ewm(span=50, adjust=False).mean() > dl.c.ewm(span=200, adjust=False).mean()).shift(1); d = U[kf].floor("1D")
    return (H[max(kf - 16, 0):kf].max() - px) / px / adr.get(d, np.nan), bool(up.get(d, False)), zone(U, H, L, C, kf, px)
def table(name, T):
    T = T.dropna(subset=["speed"]); T["sp"] = pd.cut(T.speed, [-9, 0.25, 0.5, 99], labels=["slow", "medium", "fast"]); h = T.index[len(T) // 2]
    def ln(g): return f"{len(g):4d} | mean {g.r.mean():+.3f} | total {g.r.sum():+6.1f} | full ladders {(g.n == 4).mean():.0%} | first half {g[g.index < h].r.mean():+.3f} ({(g.index < h).sum()}) second half {g[g.index >= h].r.mean():+.3f} ({(g.index >= h).sum()})"
    print(f"\n== {name}: {len(T)} campaigns, split at {h:%b %Y}\n  all                              {ln(T)}")
    for k, g in sorted(T.groupby("zone"), key=lambda z: z[0]): print(f"  {k:32s} {ln(g)}")
    for (k, u), g in sorted(T.groupby(["zone", "up"]), key=lambda z: z[0]): print(f"  {k:26s} trend {'up  ' if u else 'down'} {ln(g)}") if len(g) >= 15 else None
    rl = T.zone.str.startswith("range"); print(f"  ANY RANGE LIVE                   {ln(T[rl])}\n  NO RANGE LIVE                    {ln(T[~rl])}")
with contextlib.redirect_stdout(io.StringIO()):
    import liq_book as LB
    src = open("src/research/liq_books_review.py").read(); exec(src.split('print("A ladder book, weights")')[0].split("import numpy as np, pandas as pd")[1].replace("with contextlib.redirect_stdout(io.StringIO()): import liq_book as LB", ""))
rows = []; busy = -1
for j, lvl, tgt, near in E.values:
    j = int(j)
    if j <= busy: continue
    r = ladder(j, lvl, (.1, .2, .3, .4))
    if r is None: continue
    kf = next((k for k in range(j, min(N, j + 193)) if L[k] <= lvl), j); sp, up, zn = feats(U, H, L, C, kf, lvl); rows.append((U[j], r[0], r[1], sp, up, zn)); busy = j + 96
table("LIQUIDATION LADDER", pd.DataFrame(rows, columns=["t", "r", "n", "speed", "up", "zone"]).set_index("t"))
s2 = open("src/research/dk_v2_review.py").read().split('d = A.coin("BTCUSDT")')[0].split("import os, sys, re, numpy as np, pandas as pd")[1]
a = 'out.append((U[j], res / lvl * 100, sum(done), U[k1].hour if k1 is not None else -1))'; assert a in s2; s2 = s2.replace(a, 'out.append((U[j], res / lvl * 100, sum(done), k1 if k1 is not None else -1, rungs[0]))')
a = 'columns=["t", "r", "n", "fh"]'; assert a in s2; s2 = s2.replace(a, 'columns=["t", "r", "n", "k1", "px"]'); import os, re; exec(s2)
d = A.coin("BTCUSDT"); T = run(d, wts=(.2, .3, .3, .2)); U2, H2, L2, C2 = d.index, d.high.values, d.low.values, d.close.values
f = [feats(U2, H2, L2, C2, int(k), p) if k >= 0 else (np.nan, False, "no data") for k, p in zip(T.k1, T.px)]; T["speed"] = [x[0] for x in f]; T["up"] = [x[1] for x in f]; T["zone"] = [x[2] for x in f]; table("DK v2 LONGS", T)
