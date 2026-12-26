"""Checker 460: Score runs. Reuses ONLY the vetted simulator (checker_1219 indep.py signals + faithful.simf, function text only, so the slow table
is not run and faithful.csv is not rewritten). Filters, windows and everything downstream are mine.  Run with cwd = a long-history folder
(default /home/claude/longnq).  Usage: python3 score_sim.py OUT.pkl"""
import sys, os, pickle
OUT = sys.argv[1]
CK = "/home/claude/qlab/runs/research/checker_1219/"
# indep.py execs the live engine's scores() text in a namespace without `os`; since commit 9e14b380 that text also holds a module-level
# os.environ line (IG_SCORE_SKIP_NY), so a plain import now dies with NameError. Patch the namespace in memory only (no file is changed).
isrc = open(CK + "indep.py").read(); isrc = isrc[:isrc.index('if __name__ == "__main__":')].replace('ns = {"np": np, "pd": pd, "W": W}', 'ns = {"np": np, "pd": pd, "W": W, "os": os}')
os.environ.pop("IG_SCORE_SKIP_NY", None)
fsrc = open(CK + "faithful.py").read(); fsrc = fsrc[fsrc.index("T = IDX.asi8"):fsrc.index("rows = []")]
ns = {}; exec(isrc, ns); exec(fsrc, ns)
simf, SIG, V, IDX, np, pd = (ns[k] for k in ("simf", "SIG_LIVE", "V", "IDX", "np", "pd"))
ny = IDX.tz_convert("America/New_York"); fillmin = np.asarray(ny.hour * 60 + ny.minute) + 5      # fill = signal bar start + 5 min (NY minutes of day)
def block(lo, hi): return np.where((fillmin >= lo) & (fillmin < hi), 0, SIG)
RUNS = {"S0": (SIG, "V0"), "S3 10:00-10:29": (block(600, 630), "V0"),
        "N1 09:45-10:14": (block(585, 615), "V0"), "N2 10:15-10:44": (block(615, 645), "V0"), "N3 10:00-10:59": (block(600, 660), "V0"), "N4 10:30-10:59": (block(630, 660), "V0"),
        "F1 10:00 only": (block(600, 605), "V0"), "F2 10:05-10:29": (block(605, 630), "V0"),
        "V1": (SIG, "V1"), "V3": (SIG, "V3"), "V4": (SIG, "V4"), "V5": (SIG, "V5"), "V6": (SIG, "V6")}
keep = {}
for k, (sg, v) in RUNS.items():
    t = simf(sg, *V[v]); keep[k] = t; print(k, len(t), flush=True)
# day cleanliness (mine): NY date has all 78 cash bars (09:30..15:55 bar starts)
cm = fillmin - 5; cash = (cm >= 570) & (cm < 960); day = pd.Series(ny.strftime("%Y-%m-%d"))
cnt = day[cash].value_counts(); 
# trade-level cleanliness (mine): every 5-min bar present from the signal bar to min(signal+3h, 15:55 NY bar)
Tsec = IDX.asi8 // (10**9 if "[ns" in str(IDX.dtype) else 10**6 if "[us" in str(IDX.dtype) else 1)
pos = pd.Series(np.arange(len(IDX)), index=IDX)
def trade_clean(ts):
    i = pos[ts]; mi = cm[i]; need = min(36, (955 - mi) // 5); j = i + need
    return j < len(IDX) and Tsec[j] - Tsec[i] == need * 300
tc = {k: np.array([trade_clean(x) for x in t.t]) for k, t in keep.items()}
pickle.dump(dict(trades=keep, daycount=cnt, tradeclean=tc, weekdays=sorted(set(day[np.asarray(ny.weekday) < 5]))), open(OUT, "wb"))
