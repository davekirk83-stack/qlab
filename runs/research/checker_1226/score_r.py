"""Checker 26 Dec: Score S0/S1/S2 re-run with the checker_1219 faithful simulator (function only, its module loop NOT run), judged in R; window checked in UTC.
Run with cwd = longnq scratch copy."""
import sys; sys.path.insert(0, "/home/claude/qlab/runs/research/checker_1219")
src = open("/home/claude/qlab/runs/research/checker_1219/faithful.py").read(); src = src[:src.index("rows = []")]
ns = {}; exec(src, ns); simf, SIG, V, m, IDX, np, pd = (ns[k] for k in ("simf", "SIG_LIVE", "V", "m", "IDX", "np", "pd"))
from zoneinfo import ZoneInfo
fill_utc = IDX + pd.Timedelta(minutes=5); fny = np.array([(x.astimezone(ZoneInfo("America/New_York"))) for x in fill_utc.to_pydatetime()]) if False else fill_utc.tz_convert("America/New_York")
fm = fny.hour * 60 + fny.minute
sel = (m >= 500) & (m < 700); print("fill-minute mismatch inside 08:20-11:40 bars:", int((fm[sel] != (m + 5)[sel]).sum()), "of", int(sel.sum()))   # m+5 never crosses midnight within the window
for ts in ("2026-12-21 14:35", "2026-12-22 14:30", "2026-12-22 14:45", "2026-12-24 14:35", "2026-07-15 13:35"):
    i = IDX.get_indexer([pd.Timestamp(ts, tz="UTC")])[0]
    print(ts, "UTC signal bar -> NY fill", (fny[i] if i >= 0 else None), "SIG_LIVE", SIG[i] if i >= 0 else "no bar", "blocked by S1", (570 <= m[i] + 5 < 600) if i >= 0 else None)
win = lambda lo, hi: np.where((m + 5 >= lo) & (m + 5 < hi), 0, SIG)
S = {"S0": SIG, "S1": win(570, 600), "S2": win(570, 630), "S2b 10:00-10:29 only": win(600, 630)}
tt = lambda x: x.mean() / x.std() * np.sqrt(len(x))
keep = {}
for k, sg in S.items():
    t = simf(sg, *V["V0"]); t["R"] = t.pts / t.sd; keep[k] = t
    I = t[(t.t >= "2020") & (t.t < "2026")]; h1 = I[I.t < "2023"]; h2 = I[I.t >= "2023"]; ho = t[t.t >= "2026-08-01"]
    mon = I.groupby(I.t.dt.strftime("%Y-%m")); 
    print(f"{k:22s} n {len(I)} pts {I.pts.mean():+.2f} R {I.R.mean():+.4f} tR {tt(I.R):.2f} | h1 pts {h1.pts.mean():+.2f} R {h1.R.mean():+.4f} | h2 pts {h2.pts.mean():+.2f} R {h2.R.mean():+.4f}"
          f" | hold n {len(ho)} pts {ho.pts.mean():+.2f} R {ho.R.mean():+.4f} | worst month pts {mon.pts.sum().min():.0f} R {mon.R.sum().min():.2f} | total pts {I.pts.sum():.0f}")
    yr = I.groupby(I.t.dt.year).R.mean().round(4).to_dict(); print("   by year R/trade", yr)
b = keep["S0"]; b["ny"] = (b.t.dt.tz_convert("America/New_York").dt.hour * 60 + b.t.dt.tz_convert("America/New_York").dt.minute) + 5
for lab, lo, hi in (("fills 09:35-09:59", 570, 600), ("fills 10:00-10:29", 600, 630)):
    x = b[(b.ny >= lo) & (b.ny < hi)]
    print("S0 trades", lab, " | ".join(f"{p}: n {len(g)} R {g.R.mean():+.4f} pts {g.pts.mean():+.2f}" for p, g in x.groupby(np.where(x.t < "2023", "2020-22", np.where(x.t < "2026", "2023-25", np.where(x.t >= "2026-08-01", "hold", "gap"))))))
pd.to_pickle(keep, "/home/claude/qlab/runs/research/checker_1226/score_trades.pkl")
