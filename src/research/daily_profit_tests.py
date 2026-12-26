"""Doc 460 (DK 26 Dec: "Test your points 1-4"). RULES FIXED BEFORE THE RUN; this file is committed before any result is read.
Simulators and adopt rule are those of src/research/us_open_window.py (weekly review 26 Dec), unchanged: Score = checker's live-faithful simulator
(runs/research/checker_1219/faithful.py); Coil = coil_vol_stop.simulate, stop 50 / arm 47 / trail 27.5, IG cost 1.2 cash / 2.2 other.
ADOPT (to DEMO only) a variant only if against its control: higher mean points per trade on the in-sample period AND in BOTH halves AND on the hold-out,
AND the worst calendar month no worse. Totals are shown too (a filter can raise the mean and lower the total).

POINT 1  SCORE EXITS (run: score). Control V0 = live (breakeven at +25, trail 1 ATR). Variants as tested 19 Dec: V1 no breakeven/trail, V3 BE25 trail 2 ATR,
  V4 BE25 trail 3 ATR, V5 BE50 trail 1 ATR, V6 BE50 trail 2 ATR. NEW here: the hold-out (Aug-Dec 2026) is rebuilt as CLEAN DAYS ONLY = trades whose
  New York day has all 78 cash bars in the data (the 19 Dec verdicts failed only on a hold-out with 23-57% incomplete days). The same clean-day filter is
  also shown for 2020-25 so the two are comparable. Calibration: V0 2020-25 all days must be +0.30 (+/-0.02).
POINT 2  SCORE, NO FILLS 10:00-10:29 NEW YORK (run: score). S3 against S0 live, V0 exit. Fill time = signal bar start + 5 min. Both the all-days and the
  clean-days hold-out are reported; the adopt rule uses the clean-days hold-out.
POINT 3  COIL AFTER THE 08:30 RELEASES (run: coil). Controls K0 live (calibration: TRAIN total +1655) and D0 = demo's current rule (no fills 07:00-12:59 UTC,
  doc 420). Variants: K4 no fills 08:45-08:59 NY; K5 no fills 08:30-08:59 NY; K6 no fills 08:30-09:29 NY; each also on top of D0 (D4, D5, D6).
  Halves 2024 / Jan-Nov 2025, test Dec 2025 on.
POINT 4  RANGE LADDER ON DEMO (run: range). No simulation: the demo ledger (runs/ig_demo/book_eq.json, entries tagged 'range') is split at each commit that
  changed the ladder's rules or parameters (git log of the runner and workflow), and each version's record is reported: trades, pounds, win rate, days up."""
import sys, os, numpy as np, pandas as pd
sys.path.insert(0, "/home/claude/qlab/src/research"); _a = sys.argv[1:]; sys.argv = sys.argv[:1]
from us_open_window import summ, verdict, window
if _a == ["score"]:
    sys.path.insert(0, "/home/claude/qlab/runs/research/checker_1219")
    from faithful import simf, SIG_LIVE, V, m, IDX
    import faithful as FA
    b = pd.Series(1, index=IDX); ny = IDX.tz_convert("America/New_York"); mm = ny.hour * 60 + ny.minute; cb = (mm >= 570) & (mm < 960)
    cnt = pd.Series(cb.astype(int), index=ny.strftime("%Y-%m-%d")).groupby(level=0).sum(); clean = set(cnt[cnt >= 78].index)
    fill = m + 5; out = []
    def rec(lab, sg, v, only_clean):
        t = simf(sg, *V[v]); d = pd.to_datetime(t.t, utc=True).dt.tz_convert("America/New_York").dt.strftime("%Y-%m-%d")
        if only_clean: t = t[d.isin(clean).values]
        return dict(variant=lab, **summ(t.pts, t.t, ("2020", "2023"), ("2023", "2026"), ("2020", "2026"), ("2026-08-01", "2027")))
    for oc, nm in ((False, "ALL DAYS"), (True, "CLEAN DAYS ONLY (78 cash bars)")):
        rows = [rec(f"{v} exit", SIG_LIVE, v, oc) for v in ("V0", "V1", "V3", "V4", "V5", "V6")]; R = pd.DataFrame(rows)
        out += [f"== POINT 1 Score exits, {nm}", R.to_string(index=False), verdict(R)]
        if not oc: out.append("CALIBRATION " + ("OK" if abs(R.iloc[0]["mean"] - 0.30) < 0.02 else f"FAILED ({R.iloc[0]['mean']})"))
        S3 = np.where(window(fill, 600, 630), 0, SIG_LIVE); R2 = pd.DataFrame([rec("S0 live", SIG_LIVE, "V0", oc), rec("S3 no fills 10:00-10:29", S3, "V0", oc)])
        out += [f"== POINT 2 Score 10:00-10:29 block, {nm}", R2.to_string(index=False), verdict(R2)]
    t = simf(SIG_LIVE, *V["V0"]); f = (pd.to_datetime(t.t, utc=True).dt.tz_convert("America/New_York")); fm = f.dt.hour * 60 + f.dt.minute + 5; t["hh"] = (fm // 30) * 30
    g = t[t.t < "2026"].groupby("hh").pts.agg(["count", "mean", "sum"]).round(2); g.index = [f"{h//60:02d}:{h%60:02d}" for h in g.index]; out += ["== Score V0 2020-25 by half hour of fill (New York)", g.to_string()]
    open("/home/claude/qlab/runs/research/daily_profit_tests_score.txt", "w").write("\n".join(out) + "\n"); print("\n".join(out))
if _a == ["coil"]:
    sys.path.insert(0, "src/research"); import coil_vol_stop as CV
    CE = CV.CE; NC = CV.NC; m1 = NC.minutes(); b = NC.bars5(m1, "2023-12-15"); F = CE.features(b, -1.0); K = F[F.core != 0]; s = np.zeros(len(F), int); mk = (K.pHTF & K.pR).values
    s[F.index.get_indexer(K.index[mk])] = K.core[mk].values
    ny = F.index.tz_convert("America/New_York"); fill = ny.hour * 60 + ny.minute + 5; fu = (F.index + pd.Timedelta(minutes=5)).hour; d0 = np.where((fu >= 7) & (fu < 13), 0, s)
    S = {"K0 live": s, "K4 no fills 08:45-08:59": np.where(window(fill, 525, 540), 0, s), "K5 no fills 08:30-08:59": np.where(window(fill, 510, 540), 0, s), "K6 no fills 08:30-09:29": np.where(window(fill, 510, 570), 0, s),
         "D0 demo (no 07-13 UTC)": d0, "D4 demo + 08:45-08:59": np.where(window(fill, 525, 540), 0, d0), "D5 demo + 08:30-08:59": np.where(window(fill, 510, 540), 0, d0), "D6 demo + 08:30-09:29": np.where(window(fill, 510, 570), 0, d0)}
    rows = []
    for k, sg in S.items():
        T = CV.simulate(F, sg, m1, lambda a: 50.0, lambda a: 47.0, lambda a: 27.5); T = T[T.t >= "2024-01-01"].reset_index(drop=True); ig = T.pts - np.where(T.cash, 1.2, 2.2)
        rows.append(dict(variant=k, train_total=round(ig[T.t < "2025-12-01"].sum()), **summ(ig, T.t, ("2024", "2025"), ("2025", "2025-12-01"), ("2024", "2025-12-01"), ("2025-12-01", "2027")))); print(rows[-1], flush=True)
    R = pd.DataFrame(rows); out = [R.to_string(index=False), "CALIBRATION " + ("OK" if R.iloc[0].train_total == 1655 else f"FAILED ({R.iloc[0].train_total})"), "-- against live:", verdict(R.iloc[:4]), "-- against demo:", verdict(R.iloc[4:])]
    open("runs/research/daily_profit_tests_coil.txt", "w").write("\n".join(out) + "\n"); print("\n".join(out))
