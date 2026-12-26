"""Doc 468 part 2 - COIL EXIT SHAPE. RULES FIXED BEFORE THE RUN.
Doc 468 part 1: Coil is close to an even bet - 52% winners, average win +47, average loss -49 - because the stop is 50 and the trail (armed at +47,
27.5 behind) banks winners at about the same size. Question: does letting winners run further, or cutting the stop, change the arithmetic?
Signals: demo's rule (no fills 07:00-12:59 UTC) as the base, and live's (all hours) beside it. Simulator and costs as doc 460.
Variants (stop / arm / trail, points): L0 50/47/27.5 (live) | W1 50/47/40 | W2 50/47/55 | W3 50/70/40 | W4 50/100/50 (run winners) |
  T1 35/47/27.5 | T2 25/47/27.5 (tighter stop) | E1 50/30/27.5 | E2 50/25/20 (lock in earlier) | N1 50/none (stop only, out at the day end).
Periods: 2024, Jan-Nov 2025, Test Dec 2025-Nov 2026. PASS (to the independent checker, then demo): against L0 on the SAME signal set, higher mean per
trade AND higher total in all three periods with the worst calendar month (train) no worse. Ten variants on three periods: a pass is a lead."""
import sys, numpy as np, pandas as pd
sys.path.insert(0, "src/research"); import coil_vol_stop as CV
CE = CV.CE; NC = CV.NC; m1 = NC.minutes(); b = NC.bars5(m1, "2023-12-15"); F = CE.features(b, -1.0); K = F[F.core != 0]; s = np.zeros(len(F), int); mk = (K.pHTF & K.pR).values
s[F.index.get_indexer(K.index[mk])] = K.core[mk].values; fu = (F.index + pd.Timedelta(minutes=5)).hour; d0 = np.where((fu >= 7) & (fu < 13), 0, s)
V = {"L0 50/47/27.5": (50, 47, 27.5), "W1 50/47/40": (50, 47, 40), "W2 50/47/55": (50, 47, 55), "W3 50/70/40": (50, 70, 40), "W4 50/100/50": (50, 100, 50), "T1 35/47/27.5": (35, 47, 27.5), "T2 25/47/27.5": (25, 47, 27.5),
     "E1 50/30/27.5": (50, 30, 27.5), "E2 50/25/20": (50, 25, 20), "N1 50/stop only": (50, 1e9, 1e9)}
P = [("2024", "2025"), ("2025", "2025-12-01"), ("2025-12-01", "2027")]; out = []
for nm, sg in (("DEMO RULE", d0), ("LIVE", s)):
    out.append(f"== {nm} signals"); base = None
    for k, (st, ar, tr) in V.items():
        T = CV.simulate(F, sg, m1, lambda a, st=st: float(st), lambda a, ar=ar: float(ar), lambda a, tr=tr: float(tr)); T = T[T.t >= "2024-01-01"]; ig = T.pts - np.where(T.cash, 1.2, 2.2)
        v = []; row = [f"  {k:16s}"]
        for a, b_ in P:
            x = ig[(T.t >= a) & (T.t < b_)]; v += [x.mean(), x.sum()]; row.append(f"n {len(x):4d} {x.mean():+5.2f} total {x.sum():+6.0f}")
        I = ig[T.t < "2025-12-01"]; mon = I.groupby(T.t[T.t < "2025-12-01"].dt.strftime("%Y-%m")).sum(); v.append(mon.min()); row.append(f"worst month {mon.min():+6.0f} won {100*(ig>0).mean():.0f}% avg win {ig[ig>0].mean():+.0f} loss {ig[ig<0].mean():+.0f}")
        if base is None: base = v
        else: row.append("PASS" if all(v[i] > base[i] for i in range(6)) and v[6] >= base[6] else "no")
        out.append(" | ".join(row)); print(out[-1], flush=True)
open("runs/research/coil_exit_shape.txt", "w").write(__doc__ + "\n" + "\n".join(out) + "\n")
