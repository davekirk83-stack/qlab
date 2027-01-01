"""Doc 547 - Coil: later entry + volume gate together on the true-volume window. Rules: runs/research/coil_combo/RULES.md (committed first)."""
import sys, glob, numpy as np, pandas as pd
sys.path.insert(0, "src/research"); import coil_ignition_his_panel as HP, coil_entry as E
CE = HP.CE
src = open("src/research/coil_entry.py").read()
hold = src.replace('if f: legs.append((f[0], f[1], 1.0 if mode != "S" else 0.5))', "if f: pass"); nsH = {"__name__": "x"}; exec(compile(hold, "hold", "exec"), nsH)
dly = hold.replace("if (L[j] <= lim) if side == 1 else (H[j] >= lim)", "if False").replace("(O[kend] - cl[i]) * side <= 25", "True"); nsD = {"__name__": "x"}; exec(compile(dly, "delay", "exec"), nsD)
fs = sorted(set(glob.glob("data_dukas/USATECHIDXUSD_*1m.csv.gz")) | set(glob.glob("data_dukas/USATECHIDXUSD_1m.csv.gz")))
m1 = pd.concat([pd.read_csv(f, usecols=["ts", "open", "high", "low", "close"], parse_dates=["ts"]) for f in fs]).drop_duplicates("ts").set_index("ts").sort_index(); m1.index = pd.to_datetime(m1.index, utc=True)
t = pd.read_csv("data_nq_cache/nq_true_delta_5m.csv.gz", index_col=0, parse_dates=True); t.index = pd.to_datetime(t.index, utc=True); t["delta"] = t.buy.astype("int64") - t.sell.astype("int64")
F = CE.features(t, -1.0); K = F[F.core != 0]; mk = (K.pHTF & K.pR).values; s = np.zeros(len(F), int); s[F.index.get_indexer(K.index[mk])] = K.core[mk].values
vol = t.vol.astype(float); vs = (vol / vol.rolling(20).mean().shift(1)).reindex(F.index).values; sg = np.where(vs >= 1.386, s, 0)
F["close"] = m1.close.reindex(F.index + pd.Timedelta(minutes=4), method="ffill", tolerance=pd.Timedelta(minutes=10)).values   # the CFD price at the signal bar's close (the volume file is futures prices: a different level)
out = []
def row(nm, T):
    ig = T.pts - np.where(T.cash, 1.2, 2.2); h = T.t < "2026-08-01"; eq = ig.cumsum(); d = ig.groupby(T.t.dt.date).sum()
    r = dict(version=nm, trades=len(T), per_trade=round(ig.mean(), 2), won=round((ig > 0).mean(), 3), total=round(ig.sum()), first_half=round(ig[h].sum()), second_half=round(ig[~h].sum()), worst_stretch=round((eq - eq.cummax()).min()), t_by_day=round(d.mean() / (d.std() / len(d) ** .5), 2), worst_trade=round(ig.min()))
    out.append(r); print(f"{nm:10s} n {r['trades']:4d} per {r['per_trade']:+5.2f} won {r['won']:.0%} total {r['total']:+6d} halves {r['first_half']:+6d} / {r['second_half']:+6d} worst stretch {r['worst_stretch']:+6d} t {r['t_by_day']:+.1f}", flush=True)
    T.to_csv(f"runs/research/coil_combo/trades_{nm.replace(' ', '_').replace('+', 'G').replace('/', '_')}.csv", index=False)
for gn, sig in (("", s), ("+G", sg)):
    row("NOW" + gn, E.simulate(F, sig, m1, "M")); row("D10" + gn, nsD["simulate"](F, sig, m1, "LM", 0.0, 10)); row("H30" + gn, nsH["simulate"](F, sig, m1, "LM", 30.0, 10)); row("H20" + gn, nsH["simulate"](F, sig, m1, "LM", 20.0, 10))
    row("D20" + gn, nsD["simulate"](F, sig, m1, "LM", 0.0, 20)); row("H30/20" + gn, nsH["simulate"](F, sig, m1, "LM", 30.0, 20))
pd.DataFrame(out).to_csv("runs/research/coil_combo/summary.csv", index=False)
