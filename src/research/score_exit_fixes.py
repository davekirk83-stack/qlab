"""Weekly trade review 19 Dec 2026 - SCORE BOOK EXIT TEST (promised in the 15-18 Dec reports: "test Score without its breakeven/tight stop").
Why: live 15-18 Dec, Score's winners kept ~41% of their best open profit (14 trades with excursions); on 16, 17 and 18 Dec the tape kept
running 120-360 pts after the trail closed the trade. Question: does a looser exit beat the panel exit on FULL history, or is the
give-back the price of the edge (as it was for Ignition, doc 267)?

Rule under test = the live engine (src/ig_score_engine.py) = ad_scores_cash.py "spread set0 trg60 exitP": cash-hours bars, candle/delta/EMA
agree, trigger >= 60; entry next bar open; stop max(45, 1.5 ATR); IG limit +9 ATR; 36-bar cap; cost = each bar's data spread (+1 out of hours).
CALIBRATION (must reproduce before any verdict): V0 on 2020-25 = n 6,671, +1.61 pts/trade, t 2.97; Aug-Nov 2026 n 463, +6.63.

Pre-registered variants (written before the run; only the exit changes):
  V0 panel: breakeven at +25 (stop to entry + cost), then trail 1 ATR behind the best         <- live now
  V1 no breakeven, no trail: stop + 9 ATR target + 3h cap only                                  <- the promised test
  V2 breakeven +25 only, no trail
  V3 breakeven +25, then trail 2 ATR
  V4 breakeven +25, then trail 3 ATR
  V5 breakeven +50, then trail 1 ATR
  V6 breakeven +50, then trail 2 ATR
  V7 no breakeven; trail 1 ATR switched on only once the trade is +2 ATR in profit
ADOPT (to demo only) a variant only if, vs V0: higher mean on 2020-25 AND higher in BOTH halves (2020-22, 2023-25) AND higher on the
hold-out (Aug-Nov 2026) AND its worst month is no worse. Also reported: Jan-Jul 2026, R per trade (pts / initial stop distance), win %.
"""
import warnings; warnings.filterwarnings("ignore")
import os, sys, numpy as np, pandas as pd
sys.path.insert(0, "src"); os.environ.setdefault("QLAB_ROOT", os.getcwd())
src = open("src/research/ad_scores_cash.py").read(); exec(src[src.index("import warnings"):src.index("def run(")])
OUTH = ~pd.Series(cash, index=d.index).reindex(IDX).fillna(False).values
cost = d.spread.reindex(IDX).fillna(d.spread.median()).values + np.where(OUTH, 1.0, 0.0)          # the "spread" cost of the calibrated config
sig = np.where(agree & ~OUTH & (TRG >= 60) & np.isfinite(TRG) & np.isfinite(SET), side.values, 0)

V = {"V0 panel BE25 trail1": (25, 1.0, 0), "V1 no BE no trail": (None, None, 0), "V2 BE25 only": (25, None, 0),
     "V3 BE25 trail2": (25, 2.0, 0), "V4 BE25 trail3": (25, 3.0, 0), "V5 BE50 trail1": (50, 1.0, 0), "V6 BE50 trail2": (50, 2.0, 0),
     "V7 trail1 from +2ATR": (None, 1.0, 2.0)}


def run(be_pts, trail, arm_atr):
    out = []; busy = -1
    for i in np.where(sig != 0)[0]:
        if i <= busy or i + 1 >= N or not np.isfinite(A_[i]): continue
        s = int(sig[i]); e = O_[i + 1]; cst = cost[i + 1]; sd = max(45.0, 1.5 * A_[i])
        stop, tgt = e - s * sd, e + s * 9 * A_[i]; best = e; be = False; armed = False; res = None
        for j in range(i + 1, min(i + 1 + CAP, N)):
            adv = L_[j] if s == 1 else H_[j]; fav = H_[j] if s == 1 else L_[j]
            if (s == 1 and adv <= stop) or (s == -1 and adv >= stop): res = (stop, j); break
            if (s == 1 and fav >= tgt) or (s == -1 and fav <= tgt): res = (tgt, j); break
            best = max(best, fav) if s == 1 else min(best, fav)
            if be_pts is not None and not be and s * (best - e) >= be_pts: be = True; stop = e + s * cst
            if trail is not None:
                if be_pts is not None: armed = be
                elif not armed and s * (best - e) >= arm_atr * A_[i]: armed = True
                if armed:
                    t = best - s * trail * A_[i]
                    if (s == 1 and t > stop) or (s == -1 and t < stop): stop = t
        if res is None:
            j = min(i + CAP, N - 1)
            if j <= i + 1: continue
            res = (C_[j], j)
        busy = res[1]; out.append((IDX[i], s, s * (res[0] - e) - cst, sd))
    t = pd.DataFrame(out, columns=["t", "side", "pts", "sd"]); t["R"] = t.pts / t.sd; return t


tt = lambda x: round(x.mean() / x.std() * np.sqrt(len(x)), 2) if len(x) > 2 else np.nan
rows = []; trades = {}
for k, (b, tr, arm) in V.items():
    t = run(b, tr, arm); trades[k] = t
    oo = t[t.t < "2026-01-01"]; h1 = oo[oo.t < "2023-01-01"]; h2 = oo[oo.t >= "2023-01-01"]
    fit = t[(t.t >= "2026-01-01") & (t.t < "2026-08-01")]; fw = t[t.t >= "2026-08-01"]
    mon = oo.groupby(oo.t.dt.strftime("%Y-%m")).pts.sum()
    rows.append(dict(variant=k, n=len(oo), pts=round(oo.pts.mean(), 2), t=tt(oo.pts), R=round(oo.R.mean(), 4), win=round((oo.pts > 0).mean() * 100, 1),
                     h1_2020_22=round(h1.pts.mean(), 2), h2_2023_25=round(h2.pts.mean(), 2), jan_jul26=round(fit.pts.mean(), 2),
                     holdout_n=len(fw), holdout=round(fw.pts.mean(), 2), holdout_t=tt(fw.pts), worst_month=round(mon.min(), 1),
                     months_pos=f"{int((mon > 0).sum())}/{len(mon)}", median=round(oo.pts.median(), 2)))
    print(rows[-1], flush=True)
R = pd.DataFrame(rows); os.makedirs("runs/research", exist_ok=True); R.to_csv("runs/research/score_exit_fixes.csv", index=False)
print(R.to_string(index=False))
b = R.iloc[0]
cal = b.n == 6671 and abs(b.pts - 1.61) < 0.02
print("\nCALIBRATION", "OK" if cal else "FAILED - no verdicts", "| V0 2020-25 n", b.n, "pts", b.pts, "t", b.t, "| hold-out n", b.holdout_n, b.holdout)
for _, r in R.iloc[1:].iterrows():
    ok = r.pts > b.pts and r.h1_2020_22 > b.h1_2020_22 and r.h2_2023_25 > b.h2_2023_25 and r.holdout > b.holdout and r.worst_month >= b.worst_month
    print(f"{r.variant:24s} {'ADOPT (demo)' if (ok and cal) else 'not adopted'}  d_mean {r.pts - b.pts:+.2f}  d_h1 {r.h1_2020_22 - b.h1_2020_22:+.2f}  "
          f"d_h2 {r.h2_2023_25 - b.h2_2023_25:+.2f}  d_hold {r.holdout - b.holdout:+.2f}  worst month {r.worst_month} vs {b.worst_month}")
