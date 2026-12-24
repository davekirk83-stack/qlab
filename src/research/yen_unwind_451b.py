"""Doc 451b POST-HOC robustness on the cell that met M1 (A trigger, US Tech 100, 5 bars). Written AFTER seeing the registered run, so these are checks, not a new verdict."""
import os, sys, numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import yen_unwind_451 as Y
os.chdir(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
T = Y.triggers()["A"]; X = Y.load("NDX"); f, mode, rt, fd = Y.INST["NDX"]
res = [(D,) + Y.trade(X, mode, rt, fd, D, 5) for D in T.D if Y.trade(X, mode, rt, fd, D, 5)]
df = pd.DataFrame(res, columns=["D", "t0", "t1", "r"]); df["bp"] = df.r * 1e4; df[["t0", "t1", "bp"]].to_csv("runs/research/yen451_trades_NDX_A_h5.csv", index=False)
def s(lab, m): g = df[m].r * 100; print(f"{lab:34s} n {len(g):2d} mean {g.mean():+.2f}% win {(g>0).mean()*100:3.0f}% worst {g.min():+.1f} t {g.mean()/(g.std(ddof=1)/np.sqrt(len(g))):+.2f}")
y = df.D.dt.year; s("all", y > 0); s("ex 2008", y != 2008); s("ex 2008-09", ~y.isin([2008, 2009])); s("2010 onward", y >= 2010); s("2015 onward", y >= 2015)
s("weekday D (not Sunday)", df.D.dt.dayofweek != 6); s("Sunday D", df.D.dt.dayofweek == 6)
print("by 5-year block:"); [s(f"  {a}-{a+4}", (y >= a) & (y <= a + 4)) for a in range(2000, 2026, 5)]
