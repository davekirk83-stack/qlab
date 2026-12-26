"""Weekly trade review 26 Dec 2026 - US-OPEN NO-ENTRY WINDOW, tested engine by engine (Score and Coil, both live on NQ at 0.01/pt).
Why: 21-24 Dec, live entries filled 14:30-15:00 UTC (09:30-10:00 New York) were stopped within minutes and price then went their way:
score shorts 21 Dec 14:40 (-41, then +164 in favour), 22 Dec 14:35 (-44, +135) and 14:50 (-57, +76); coil long 23 Dec 14:45 (-50, bought the top of a
170-pt bar); coil short 21 Dec 13:50 (pre-open, -50, then +166). But score's 24 Dec 14:40 long kept 73% of a 72-pt run. Five trades are a hypothesis.

FIXED BEFORE THE RUN (this file is committed before any result is read). Window is in NEW YORK time (DST-correct), by FILL time = signal bar close.
SCORE (rule = live engine, simulated with the independent checker's live-faithful simulator runs/research/checker_1219/faithful.py: live entry window,
wall-clock 3h cap, stop updates past the close rejected, gap fills at the open; V0 panel exit BE+25 / trail 1 ATR):
  S0 live                      CALIBRATION: must reproduce the checker's faithful V0 2020-25 = +0.30 pts/trade
  S1 no fills 09:30-09:59 NY   (signal bars starting 09:25-09:50)
  S2 no fills 09:30-10:29 NY   (first hour)
COIL (rule = live coil book, coil_vol_stop.simulate on Dukascopy 1-min paths, stop 50 / arm 47 / trail 27.5, IG cost 1.2 cash / 2.2 other):
  K0 live                      CALIBRATION: must reproduce coil_wider_stop_out.txt control TRAIN +1655 (2024-01-01..2025-11-30)
  K1 no fills 09:30-09:59 NY
  K2 no fills 08:30-09:59 NY   (pre-open + first half hour; the 21 Dec 13:50 UTC short)
  K3 no fills 09:30-10:29 NY
Periods: Score 2020-22 / 2023-25 halves, hold-out Aug 2026 on (incomplete data, noted by the checker). Coil 2024 / 2025-01..11 halves, TEST 2025-12 on.
ADOPT (to DEMO only) a variant only if vs its control: higher mean per trade on the full in-sample period AND in BOTH halves AND on the hold-out/TEST,
AND the worst calendar month is no worse. Also reported: total points (a window that only removes trades can raise the mean and lower the total).
Score run with cwd = long-history scratch copy (data_nq_cache/nq_5m.csv = 2020-01..now); coil with cwd = the repo (data_dukas)."""
import sys, os, numpy as np, pandas as pd

def summ(pts, t, h1, h2, ins, hold):
    t = pd.to_datetime(t, utc=True); pts = pd.Series(np.asarray(pts, float), index=t)
    seg = lambda a, b: pts[(pts.index >= a) & (pts.index < b)]
    I = seg(*ins); mon = I.groupby(I.index.strftime("%Y-%m")).sum()
    return dict(n=len(I), mean=round(I.mean(), 2), total=round(I.sum()), h1=round(seg(*h1).mean(), 2), h2=round(seg(*h2).mean(), 2),
                hold_n=len(seg(*hold)), hold=round(seg(*hold).mean(), 2), worst_month=round(mon.min(), 1), t=round(I.mean() / I.std() * np.sqrt(len(I)), 2))

def verdict(R):
    b = R.iloc[0]; out = []
    for _, r in R.iloc[1:].iterrows():
        ok = [r["mean"] > b["mean"], r.h1 > b.h1, r.h2 > b.h2, r.hold > b.hold, r.worst_month >= b.worst_month]
        out.append(f"{r.variant:28s} {'ADOPT (demo)' if all(ok) else 'not adopted'}  [mean, h1, h2, hold, worst] {ok}  d_mean {r['mean'] - b['mean']:+.2f} d_total {r.total - b.total:+.0f}")
    return "\n".join(out)

def window(ny_fill_min, lo, hi): return (ny_fill_min >= lo) & (ny_fill_min < hi)

if sys.argv[1:] == ["score"]:
    sys.path.insert(0, "/home/claude/qlab/runs/research/checker_1219")
    from faithful import simf, SIG_LIVE, V, m, IDX
    fill = m + 5                                     # signal bar start + 5 min = fill time (NY minutes)
    S = {"S0 live": SIG_LIVE, "S1 no fills 09:30-09:59": np.where(window(fill, 570, 600), 0, SIG_LIVE),
         "S2 no fills 09:30-10:29": np.where(window(fill, 570, 630), 0, SIG_LIVE)}
    rows = []
    for k, sg in S.items():
        t = simf(sg, *V["V0"]); rows.append(dict(variant=k, **summ(t.pts, t.t, ("2020", "2023"), ("2023", "2026"), ("2020", "2026"), ("2026-08-01", "2027"))))
        print(rows[-1], flush=True)
    R = pd.DataFrame(rows); R.to_csv("/home/claude/qlab/runs/research/us_open_window_score.csv", index=False); print(R.to_string(index=False))
    print("CALIBRATION", "OK" if abs(R.iloc[0]["mean"] - 0.30) < 0.02 else "FAILED"); print(verdict(R))

if sys.argv[1:] == ["coil"]:
    sys.path.insert(0, "src/research"); import coil_vol_stop as CV
    CE = CV.CE; NC = CV.NC
    m1 = NC.minutes(); b = NC.bars5(m1, "2023-12-15"); F = CE.features(b, -1.0); K = F[F.core != 0]; s = np.zeros(len(F), int); mk = (K.pHTF & K.pR).values
    s[F.index.get_indexer(K.index[mk])] = K.core[mk].values
    ny = F.index.tz_convert("America/New_York"); fill = ny.hour * 60 + ny.minute + 5
    S = {"K0 live": s, "K1 no fills 09:30-09:59": np.where(window(fill, 570, 600), 0, s), "K2 no fills 08:30-09:59": np.where(window(fill, 510, 600), 0, s),
         "K3 no fills 09:30-10:29": np.where(window(fill, 570, 630), 0, s)}
    rows = []
    for k, sg in S.items():
        T = CV.simulate(F, sg, m1, lambda a: 50.0, lambda a: 47.0, lambda a: 27.5); T = T[T.t >= "2024-01-01"].reset_index(drop=True)
        ig = T.pts - np.where(T.cash, 1.2, 2.2)
        rows.append(dict(variant=k, train_total=round(ig[T.t < "2025-12-01"].sum()), **summ(ig, T.t, ("2024", "2025"), ("2025", "2025-12-01"), ("2024", "2025-12-01"), ("2025-12-01", "2027"))))
        T.to_csv(f"runs/research/us_open_window_coil_{k.split()[0]}.csv", index=False); print(rows[-1], flush=True)
    R = pd.DataFrame(rows); R.to_csv("runs/research/us_open_window_coil.csv", index=False); print(R.to_string(index=False))
    print("CALIBRATION", "OK" if R.iloc[0].train_total == 1655 else f"FAILED ({R.iloc[0].train_total} vs 1655)"); print(verdict(R))
