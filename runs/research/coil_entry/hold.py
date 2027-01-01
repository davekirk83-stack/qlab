import sys, numpy as np, pandas as pd; sys.path.insert(0, "src/research"); import coil_entry as E
# H k/W = mode LM with the limit leg never taken: a touch of the k level during the wait cancels the trade
src = open("src/research/coil_entry.py").read().replace("if f: legs.append((f[0], f[1], 1.0 if mode != \"S\" else 0.5))", "if f: pass")
ns = {"__name__": "x"}; exec(compile(src, "hold", "exec"), ns)
m1 = E.NC.minutes(); b = E.NC.bars5(m1, "2023-12-15"); F = E.CE.features(b, -1.0); K = F[F.core != 0]; s = np.zeros(len(F), int); mk = (K.pHTF & K.pR).values; s[F.index.get_indexer(K.index[mk])] = K.core[mk].values
def show(nm, T):
    T = T[T.t >= "2024-01-01"]; ig = T.pts - np.where(T.cash, 1.2, 2.2); y = ig.groupby(T.t.dt.year).agg(["sum", "mean"]).round(1); eq = ig.cumsum(); q = ig.groupby(T.t.dt.to_period("Q")).sum(); d = ig.groupby(T.t.dt.date).sum(); tr = T.t < "2025-12-01"
    print(f"{nm:9s} n {len(T):4d} ({len(T)/2.9:.0f}/yr) per {ig.mean():+5.2f} t(day) {d.mean()/(d.std()/len(d)**.5):+4.1f} won {(ig>0).mean():.0%} | TRAIN {ig[tr].sum():+6.0f} ({ig[tr].mean():+4.1f}) TEST {ig[~tr].sum():+6.0f} ({ig[~tr].mean():+4.1f}) | total {ig.sum():+6.0f} dd {(eq-eq.cummax()).min():+6.0f} | by year " + " ".join(f"{i}: {r['sum']:+.0f} ({r['mean']:+.1f})" for i, r in y.iterrows()) + f" | quarters up {(q>0).sum()}/{len(q)} | cash {ig[T.cash].mean():+.1f} other {ig[~T.cash].mean():+.1f} | longs {ig[T.side==1].mean():+.1f} shorts {ig[T.side==-1].mean():+.1f}", flush=True)
show("control", E.simulate(F, s, m1, "M"))
for W in (10, 20, 30):
    for k in (10, 15, 20, 30):
        T = ns["simulate"](F, s, m1, "LM", float(k), W); show(f"H {k}/{W}", T); T.to_csv(f"runs/research/coil_entry/trades_H_{k}_{W}.csv", index=False)
# plain delay with no condition (is it the waiting or the holding?)
src3 = src.replace("if (L[j] <= lim) if side == 1 else (H[j] >= lim)", "if False").replace("(O[kend] - cl[i]) * side <= 25", "True"); ns3 = {"__name__": "x"}; exec(compile(src3, "delay", "exec"), ns3)
for W in (10, 20, 30): show(f"delay {W}", ns3["simulate"](F, s, m1, "LM", 0.0, W))
# the skipped ones: what the setups that DID pull back made at market (control trades minus kept) - reported from control trades by whether they dipped 20 in 20 min
