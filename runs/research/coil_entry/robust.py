import sys, numpy as np, pandas as pd; sys.path.insert(0, "src/research"); import coil_entry as E
# stricter fill: the limit counts as filled only if the 1-minute bar trades PEN points through it (mid prices; IG fills on its own bid/offer)
src = open("src/research/coil_entry.py").read().replace("if (L[j] <= lim) if side == 1 else (H[j] >= lim)", "if (L[j] <= lim - PEN) if side == 1 else (H[j] >= lim + PEN)")
ns = {"__name__": "x"}; exec(compile(src, "ce_strict", "exec"), ns)
m1 = E.NC.minutes(); b = E.NC.bars5(m1, "2023-12-15"); F = E.CE.features(b, -1.0); K = F[F.core != 0]; s = np.zeros(len(F), int); mk = (K.pHTF & K.pR).values; s[F.index.get_indexer(K.index[mk])] = K.core[mk].values
END = str((b.index[-1] + pd.Timedelta(days=1)).date()); print("data to", b.index[-1])
C = E.simulate(F, s, m1, "M"); C = C[C.t >= "2024-01-01"]
def show(nm, T):
    T = T[T.t >= "2024-01-01"]; ig = T.pts - T.w * np.where(T.cash, 1.2, 2.2); y = ig.groupby(T.t.dt.year).sum().round(0).astype(int).to_dict(); eq = ig.cumsum(); q = ig.groupby(T.t.dt.to_period("Q")).sum(); d = ig.groupby(T.t.dt.date).sum()
    print(f"{nm:16s} n {len(T)} per {ig.mean():+.2f} t(day) {d.mean()/(d.std()/len(d)**.5):+.1f} won {(ig>0).mean():.0%} total {ig.sum():+.0f} dd {(eq-eq.cummax()).min():+.0f} | years {y} | quarters up {(q>0).sum()}/{len(q)} | cash {ig[T.cash].mean():+.1f} (n {T.cash.sum()}) other {ig[~T.cash].mean():+.1f} | 2 legs/limit filled {(T.nlegs>1).mean() if 'nlegs' in T else 0:.0%}")
    return ig
show("control", C)
for pen in (0.0, 1.5, 3.0):
    ns["PEN"] = pen
    for nm, mode, k, W in (("LM 20/20", "LM", 20, 20), ("LM 15/20", "LM", 15, 20), ("LM 10/20", "LM", 10, 20), ("L 15/20", "L", 15, 20)):
        show(f"{nm} pen {pen}", ns["simulate"](F, s, m1, mode, float(k), W))
# where does the gain come from: filled-at-limit trades vs market-fallback trades (LM 20/20, pen 1.5)
ns["PEN"] = 1.5; src2 = src.replace('T.append(dict(t=', 'T.append(dict(lim=bool(f), t=')
ns2 = {"__name__": "x", "PEN": 1.5}; exec(compile(src2, "ce2", "exec"), ns2); T = ns2["simulate"](F, s, m1, "LM", 20.0, 20); T = T[T.t >= "2024-01-01"]; ig = T.pts - np.where(T.cash, 1.2, 2.2)
print("LM 20/20 pen 1.5: filled on the limit", int(T.lim.sum()), f"{ig[T.lim].mean():+.1f} a trade | market after 20 min", int((~T.lim).sum()), f"{ig[~T.lim].mean():+.1f}")
