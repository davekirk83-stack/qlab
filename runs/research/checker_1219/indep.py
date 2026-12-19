"""Independent checker 19 Dec: re-implement Score V0..V7 from the LIVE engine text (src/ig_score_engine.py scores()), own simulator.
Run with cwd = longnq scratch copy (data 2020-01..2026-12-18)."""
import warnings; warnings.filterwarnings("ignore")
import os, sys, numpy as np, pandas as pd, re
sys.path.insert(0, "src")
import paperbook7 as P7
eng = open("/home/claude/qlab/src/ig_score_engine.py").read()
fsrc = eng[eng.index("def scores(b):"):eng.index("class ScoreEngine")]
W = 2000; ns = {"np": np, "pd": pd, "W": W}; exec(fsrc, ns); scores = ns["scores"]
b = pd.read_csv("data_nq_cache/nq_5m.csv", index_col=0); b.index = pd.to_datetime(b.index, utc=True)
S = scores(b)
ny = b.index.tz_convert("America/New_York"); m = ny.hour * 60 + ny.minute
O, H, L, C = (b[k].values for k in ("open", "high", "low", "close")); A = S.atr.values; N = len(b); IDX = b.index
cashbar = (m >= 570) & (m < 960)
cost = b.spread.fillna(b.spread.median()).values + np.where(cashbar, 0.0, 1.0)
base_ok = S.agree.values & (S.trigger.values >= 60) & np.isfinite(S.trigger.values) & np.isfinite(S.setup.values) & (S.side.values != 0)
SIG_RES = np.where(base_ok & cashbar, S.side.values, 0).astype(int)                    # research window (bar start 09:30..15:55)
SIG_LIVE = np.where(base_ok & (m >= 570) & (m < 955) & (ny.weekday < 5), S.side.values, 0).astype(int)   # live engine window (..15:50)
gapsec = np.r_[np.diff(IDX.asi8) / 1e9, 300]                                              # seconds to next bar

def sim(sig, be_pts, trail, arm_atr, gapfill=False, be_cost="entry"):
    out = []; busy = -1
    for i in np.flatnonzero(sig):
        if i <= busy or i + 1 >= N or not np.isfinite(A[i]): continue
        s = sig[i]; e = O[i + 1]; cst = cost[i + 1]; sd = max(45.0, 1.5 * A[i]); a = A[i]
        stop = e - s * sd; tgt = e + s * 9 * a; best = e; armed = False; beon = False; r = None; gapx = False
        for j in range(i + 1, min(i + 37, N)):
            if j > i + 1 and gapsec[j - 1] > 300: gapx = True
            lo, hi = L[j], H[j]
            if s * (lo if s == 1 else hi) <= s * stop if False else ((s == 1 and lo <= stop) or (s == -1 and hi >= stop)):
                px = stop
                if gapfill and ((s == 1 and O[j] < stop) or (s == -1 and O[j] > stop)): px = O[j]
                r = (px, j, "stop"); break
            if (s == 1 and hi >= tgt) or (s == -1 and lo <= tgt):
                px = tgt
                if gapfill and ((s == 1 and O[j] > tgt) or (s == -1 and O[j] < tgt)): px = O[j]
                r = (px, j, "tgt"); break
            best = max(best, hi) if s == 1 else min(best, lo)
            if be_pts is not None and not beon and s * (best - e) >= be_pts:
                beon = True; stop = e + s * (cst if be_cost == "entry" else cost[i])
            if trail is not None:
                if be_pts is not None: armed = beon
                elif not armed and s * (best - e) >= arm_atr * a: armed = True
                if armed:
                    t = best - s * trail * a
                    if s * (t - stop) > 0: stop = t
        if r is None:
            j = min(i + 36, N - 1)
            if j <= i + 1: continue
            r = (C[j], j, "cap")
        busy = r[1]
        out.append((IDX[i], s, s * (r[0] - e) - cst, sd, r[2], r[1] - i, gapx, s * (best - e), i))
    return pd.DataFrame(out, columns=["t", "side", "pts", "sd", "how", "bars", "gap", "mfe", "i"])

tt = lambda x: x.mean() / x.std() * np.sqrt(len(x))
def summ(t):
    oo = t[t.t < "2026-01-01"]; fw = t[t.t >= "2026-08-01"]; mon = oo.groupby(oo.t.dt.strftime("%Y-%m")).pts.sum()
    return dict(n=len(oo), pts=round(oo.pts.mean(), 2), t=round(tt(oo.pts), 2), h1=round(oo[oo.t < "2023"].pts.mean(), 2), h2=round(oo[oo.t >= "2023"].pts.mean(), 2),
                hold_n=len(fw), hold=round(fw.pts.mean(), 2), worst=round(mon.min(), 1), wm=mon.idxmin(), med=round(oo.pts.median(), 2),
                Rm=round((oo.pts / oo.sd).mean(), 4), win=round((oo.pts > 0).mean() * 100, 1), gap_trades=int(oo.gap.sum()))
V = {"V0": (25, 1.0, 0), "V1": (None, None, 0), "V2": (25, None, 0), "V3": (25, 2.0, 0), "V4": (25, 3.0, 0), "V5": (50, 1.0, 0), "V6": (50, 2.0, 0), "V7": (None, 1.0, 2.0)}
if __name__ == "__main__":
    rows = []; keep = {}
    for lab, sg, gf in (("research-window", SIG_RES, False), ("live-window", SIG_LIVE, False), ("live-window+gapfill", SIG_LIVE, True)):
        for k, v in V.items():
            t = sim(sg, *v, gapfill=gf); keep[(lab, k)] = t; rows.append(dict(cfg=lab, var=k, **summ(t))); print(rows[-1], flush=True)
    R = pd.DataFrame(rows); R.to_csv("/home/claude/qlab/runs/research/checker_1219/indep_exit.csv", index=False); print(R.to_string())
    pd.to_pickle(keep, "/tmp/claude-0/-home-claude-qlab/0ec13668-96ed-5db9-9733-91b439439c9d/scratchpad/chk_trades.pkl")
