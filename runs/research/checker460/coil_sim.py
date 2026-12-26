"""Checker 460: Coil runs. Reuses the vetted simulator src/research/coil_vol_stop.py (features + simulate) as a library; signal gates, windows, costs,
splits and statistics are mine.  Run from the repo root.  Usage: python3 runs/research/checker460/coil_sim.py OUT.pkl"""
import sys, pickle, numpy as np, pandas as pd
OUT = sys.argv[1]; sys.argv = sys.argv[:1]; sys.path.insert(0, "src/research")
import coil_vol_stop as CV
m1 = CV.NC.minutes(); b = CV.NC.bars5(m1, "2023-12-15"); F = CV.CE.features(b, -1.0)
live = np.where((F.core != 0) & F.pHTF.astype(bool) & F.pR.astype(bool), F.core, 0).astype(int)          # both gates on = the live book
fill_utc = F.index + pd.Timedelta(minutes=5); fny = fill_utc.tz_convert("America/New_York"); fmin = np.asarray(fny.hour * 60 + fny.minute); fuh = np.asarray(fill_utc.hour)
demo = np.where((fuh >= 7) & (fuh < 13), 0, live)                                                         # demo rule: no fills 07:00-12:59 UTC
def blk(base, lo, hi): return np.where((fmin >= lo) & (fmin < hi), 0, base)
RUNS = {"K0 live": live, "K4 08:45-08:59": blk(live, 525, 540), "K5 08:30-08:59": blk(live, 510, 540), "K6 08:30-09:29": blk(live, 510, 570),
        "KN1 08:15-09:14": blk(live, 495, 555), "KN2 08:45-09:44": blk(live, 525, 585), "KN3 08:00-08:59": blk(live, 480, 540), "KN4 09:00-09:59": blk(live, 540, 600),
        "D0 demo": demo, "D4 demo+08:45-08:59": blk(demo, 525, 540), "D5 demo+08:30-08:59": blk(demo, 510, 540), "D6 demo+08:30-09:29": blk(demo, 510, 570)}
keep = {}
for k, sg in RUNS.items():
    T = CV.simulate(F, sg, m1, lambda a: 50.0, lambda a: 47.0, lambda a: 27.5); T = T[T.t >= "2024-01-01"].reset_index(drop=True)
    T["net"] = T.pts - np.where(T.cash, 1.2, 2.2); keep[k] = T; print(k, len(T), round(T.net[T.t < "2025-12-01"].sum()), flush=True)
pickle.dump(dict(trades=keep, data_end=str(b.index[-1])), open(OUT, "wb"))
