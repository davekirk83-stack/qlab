"""Doc 474 - Coil: is the volume gate still worth having if the volume arrives late?  Yahoo's CME volume is free but delayed (about 10 minutes, to be measured).
FIXED BEFORE THE RUN. True-flow window Apr-20 Nov 2026, price-only live rule (as coil_flow_log.py), cut 1.386 on the SIGNAL bar's true volume surge.
  C0  control: every signal, entry at the next bar's open (the live book).                      [in-sample reference from doc 473]
  G0  gate known at once: only signals at or above the cut, same entry (needs a real-time feed).
  D1  gate known one bar late: entry 5 minutes later, only if at or above the cut and price has not already moved 25 points past the signal close in the trade's direction.
  D2  gate known two bars late: entry 10 minutes later, same conditions.
  D3  three bars late (15 minutes).
All full re-simulations (a skipped signal frees the slot). After IG cost (1.2 cash / 2.2 otherwise). Halves: Apr-Jul, Aug-Nov.
READING: a delayed form is worth a silent demo log if it beats C0 per trade and in total in both halves. The cut was found on this window: evidence, not proof."""
import sys, glob, numpy as np, pandas as pd
sys.path.insert(0, "src/research"); import coil_ignition_his_panel as HP
CE = HP.CE; out = []
def P(*a):
    s = " ".join(str(x) for x in a); print(s); out.append(s)
fs = sorted(set(glob.glob("data_dukas/USATECHIDXUSD_*1m.csv.gz")) | set(glob.glob("data_dukas/USATECHIDXUSD_1m.csv.gz")))
m1 = pd.concat([pd.read_csv(f, usecols=["ts", "open", "high", "low", "close"], parse_dates=["ts"]) for f in fs]).drop_duplicates("ts").set_index("ts").sort_index(); m1.index = pd.to_datetime(m1.index, utc=True)
t = pd.read_csv("data_nq_cache/nq_true_delta_5m.csv.gz", index_col=0, parse_dates=True); t.index = pd.to_datetime(t.index, utc=True); t["delta"] = t.buy.astype("int64") - t.sell.astype("int64")
F = CE.features(t, -1.0); K = F[F.core != 0]; mk = (K.pHTF & K.pR).values; s = np.zeros(len(F), int); s[F.index.get_indexer(K.index[mk])] = K.core[mk].values
vol = t.vol.astype(float); vs = (vol / vol.rolling(20).mean().shift(1)).values; c = t.close.values.astype(float); N = len(F)
def delayed(k):
    d = np.zeros(N, int)
    for i in np.where(s != 0)[0]:
        j = i + k
        if j >= N or not vs[i] >= 1.386: continue
        if (t.index[j] - t.index[i]) != pd.Timedelta(minutes=5 * k): continue
        if k and (c[j] - c[i]) * s[i] > 25: continue
        if d[j] == 0: d[j] = s[i]
    return d
def row(nm, sig):
    T = CE.simulate(F, sig, m1); T["ig"] = T.pts - np.where(T.cash, 1.2, 2.2); h = T.t < "2026-08-01"; eq = T.ig.cumsum()
    f = lambda g: f"n {len(g):3d} {g.ig.mean():+5.1f} a trade, total {g.ig.sum():+6.0f}, won {100 * (g.pts > 0).mean():.0f}%"
    P(f"{nm:34s} all {f(T)} | H1 {f(T[h])} | H2 {f(T[~h])} | worst stretch {(eq - eq.cummax()).min():+.0f} | months up {int((T.ig.groupby(T.t.dt.month).sum() > 0).sum())}/8"); return T
row("C0 control (live rule)", s); row("G0 gate, known at once", np.where(vs >= 1.386, s, 0))
for k in (1, 2, 3): row(f"D{k} gate known {5 * k} min late", delayed(k))
open("runs/research/coil_delayed_gate.txt", "w").write("\n".join(out) + "\n")
