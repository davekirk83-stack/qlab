"""Weekly trade review 19 Dec 2026 - SCORE BOOK LATE-ENTRY CUT-OFF (hypothesis from 2 live trades on 18 Dec: the 17:05 and 20:35 UTC longs
bought late highs and lost). Two trades are a hypothesis, so test it on full history before believing it.
Rule = live engine (as score_exit_fixes.py V0, calibrated: 2020-25 n 6,671, +1.61 pts/trade). Only the last allowed signal-bar start changes.
Pre-registered variants (written before the run): C0 = now (bars starting up to 15:50 NY); C1 last bar 14:55 NY; C2 last bar 13:55 NY;
C3 no entries 12:00-13:55 NY (lunch) but keep the rest.
ADOPT (demo only) only if, vs C0: higher mean on 2020-25 AND in BOTH halves AND on the hold-out (Aug 2026 on) AND worst month no worse.
Run from the long-history scratch copy (data_nq_cache/nq_5m.csv = 2020-01 .. now)."""
import warnings; warnings.filterwarnings("ignore")
import os, sys, numpy as np, pandas as pd
sys.path.insert(0, "src"); os.environ.setdefault("QLAB_ROOT", os.getcwd())
src = open("src/research/score_exit_fixes.py").read(); exec(src[src.index("import warnings"):src.index("tt = lambda")])
ny = IDX.tz_convert("America/New_York"); mins = ny.hour * 60 + ny.minute
base = sig.copy()
C = {"C0 now (to 15:50)": base, "C1 last bar 14:55": np.where(mins <= 14 * 60 + 55, base, 0),
     "C2 last bar 13:55": np.where(mins <= 13 * 60 + 55, base, 0),
     "C3 skip 12:00-13:55": np.where((mins >= 12 * 60) & (mins <= 13 * 60 + 55), 0, base)}
tt = lambda x: round(x.mean() / x.std() * np.sqrt(len(x)), 2) if len(x) > 2 else np.nan
rows = []
for k, sg in C.items():
    sig = sg; t = run(25, 1.0, 0)
    oo = t[t.t < "2026-01-01"]; h1 = oo[oo.t < "2023-01-01"]; h2 = oo[oo.t >= "2023-01-01"]; fw = t[t.t >= "2026-08-01"]
    mon = oo.groupby(oo.t.dt.strftime("%Y-%m")).pts.sum()
    rows.append(dict(variant=k, n=len(oo), pts=round(oo.pts.mean(), 2), t=tt(oo.pts), total=round(oo.pts.sum()), h1=round(h1.pts.mean(), 2), h2=round(h2.pts.mean(), 2),
                     holdout_n=len(fw), holdout=round(fw.pts.mean(), 2), worst_month=round(mon.min(), 1), months_pos=f"{int((mon > 0).sum())}/{len(mon)}"))
R = pd.DataFrame(rows); R.to_csv("runs/research/score_time_cutoff.csv", index=False); print(R.to_string(index=False))
b = R.iloc[0]; print("\nCALIBRATION", "OK" if (b.n == 6671 and abs(b.pts - 1.61) < 0.02) else "FAILED")
for _, r in R.iloc[1:].iterrows():
    ok = r.pts > b.pts and r.h1 > b.h1 and r.h2 > b.h2 and r.holdout > b.holdout and r.worst_month >= b.worst_month
    print(f"{r.variant:22s} {'ADOPT (demo)' if ok else 'not adopted'}  d_mean {r.pts - b.pts:+.2f} d_h1 {r.h1 - b.h1:+.2f} d_h2 {r.h2 - b.h2:+.2f} d_hold {r.holdout - b.holdout:+.2f} worst {r.worst_month} vs {b.worst_month}")
