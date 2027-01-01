"""Since 23 Nov: per entry day T, the own-recorder gate, the SqueezeMetrics gate, the US 500 trend filter and the runner's own dip signals (entries() on the final bars before T)."""
import os, sys, importlib.util, tempfile, warnings, pandas as pd
warnings.simplefilter("ignore"); sys.dont_write_bytecode = True
ROOT = "/home/claude/qlab"; os.chdir(ROOT); sys.path.insert(0, ROOT + "/src")
os.environ.update({"IG_OUT": tempfile.mkdtemp(), "QLAB_ROOT": ROOT, "IG_MODE": "live", "IG_DAILY_LIVE_CONFIRMED": "CAP021-AMENDED-2026-11-10-IG-DAILY-CORE-500", "IG_DAILY_LOOSE": "1"})
spec = importlib.util.spec_from_file_location("m", ROOT + "/src/ig_daily_books.py"); m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
H = {n: m.add_ind(m.local(n).copy()) for n in m.IDX}; sp = H["US500"]
g = pd.read_csv("runs/research/checker549/gate_by_day.csv"); tot = []
print(f"{'T (entry)':11s} {'own':4s} {'SM':4s} {'bear':5s} RSI4 on the final close before T (US500 NQ WALLST DAX FTSE) | dip signals RSI4/RSI4L on an index")
for _, r in g.iterrows():
    T = pd.Timestamp(r["T"]); p = sp[sp.index < T].iloc[-1]; bear = bool(p.close < p.ma200); sig = []; r4 = []
    for n in m.IDX:
        h = H[n][H[n].index < T]; r4.append(f"{h.r4.iloc[-1]:.0f}")
        for bk in ("RSI4", "RSI4L"):
            if bool(m.entries(h, bk, n).iloc[-1]): sig.append(f"{bk}:{n}")
    own = str(r.own_neg) == "True"; smn = bool(r["sm_neg(T-1)"]); hit = own and not smn and not bear and bool(sig)
    if hit: tot.append(r["T"])
    print(f"{r['T']:11s} {'neg' if own else 'pos':4s} {'neg' if smn else 'pos':4s} {str(bear):5s} {' '.join(r4):20s} | {', '.join(sig) or '-'}{'   <== blocked by own, allowed by SqueezeMetrics' if hit else ''}")
print("entry days where own said negative, SqueezeMetrics positive, trend filter open AND an index dip signal was present:", len(tot), tot)
