"""Doc 463 - SCORE VERSIONS REPLAYED ON IG'S OWN BARS. RULES FIXED BEFORE THE RUN.
Why: the improved Score versions (docs 460-462) beat live in every year 2020-25 and lose to it in 2026, but the 2026 Dukascopy file has a third to a
half of its days incomplete in several months. The demo runner has logged IG's own 5-minute US Tech 100 bars since 20 Oct 2026 (runs/ig_demo/bars_*.csv,
with IG's own spread). That is a complete, unseen record on the prices the book actually trades.
Data: all runs/ig_demo/bars_YYYY-MM-DD.csv joined (duplicates dropped, last kept). Engine warm-up needs 2,000 bars, so trades are counted from the first
New York session after 2,000 bars exist. Simulator: the checker's live-faithful one, unchanged.
Versions: S0 live | A1 block 10:00-10:29 | A2 block 10:00-10:59 | B1 A1 + wide trail (BE25, 3 ATR) | B2 A2 + wide trail | V4 wide trail, no block.
Reported per version: trades, points per trade, total, win rate, worst day, days up; and against live, the paired daily difference (mean and t).
This is about two months: it cannot prove anything. READING FIXED IN ADVANCE: if a version beats live here in total AND per trade, the 2026 weakness is
more likely the patchy file and the version stays a demo candidate; if live wins here as well, 2026 is more likely real and the versions stay behind
live. The actual demo and live Score trades in the same period are printed beside the replay as a sanity check on the simulator."""
import sys, glob, os, numpy as np, pandas as pd
if sys.argv[1:] == ["build"]:
    fs = sorted(glob.glob("/home/claude/qlab/runs/ig_demo/bars_2026-*.csv") + glob.glob("/home/claude/qlab/runs/ig_demo/bars_NQ_2026*.csv") + glob.glob("/home/claude/qlab/runs/ig_live/bars_2026-*.csv") + glob.glob("/home/claude/qlab/runs/ig_live/bars_NQ_2026*.csv"))
    b = pd.concat([pd.read_csv(f, header=None, names=["ts", "open", "high", "low", "close", "vol", "delta", "spread"]) for f in fs]); b = b[b.ts != "ts"]; b["ts"] = pd.to_datetime(b.ts, utc=True, format="mixed")
    for c in ("open", "high", "low", "close", "vol", "delta", "spread"): b[c] = pd.to_numeric(b[c], errors="coerce")
    b = b.dropna(subset=["close"])
    b = b.drop_duplicates("ts", keep="last").set_index("ts").sort_index(); os.makedirs("data_nq_cache", exist_ok=True); b.to_csv("data_nq_cache/nq_5m.csv"); print(len(b), b.index[0], b.index[-1]); sys.exit()
sys.path.insert(0, "/home/claude/qlab/runs/research/checker_1219")
_src = open("/home/claude/qlab/runs/research/checker_1219/faithful.py").read(); _ns = {}; exec(_src[:_src.index("\nrows = []")], _ns)   # the simulator only; its 2020-25 table cannot run on two months of bars
simf, SIG_LIVE, V, m, IDX = (_ns[k] for k in ("simf", "SIG_LIVE", "V", "m", "IDX"))
fill = m + 5; blk = lambda lo, hi: np.where((fill >= lo) & (fill < hi), 0, SIG_LIVE); start = IDX[2000]
X = {"S0 live": (SIG_LIVE, "V0"), "A1 block 10:00-10:29": (blk(600, 630), "V0"), "A2 block 10:00-10:59": (blk(600, 660), "V0"), "B1 A1 + wide trail": (blk(600, 630), "V4"), "B2 A2 + wide trail": (blk(600, 660), "V4"), "V4 wide trail only": (SIG_LIVE, "V4")}
D = {}; rows = []
for k, (sg, v) in X.items():
    t = simf(sg, *V[v]); t["t"] = pd.to_datetime(t.t, utc=True); t = t[t.t >= start]; d = t.groupby(t.t.dt.tz_convert("America/New_York").dt.strftime("%Y-%m-%d")).pts.sum(); D[k] = d
    rows.append(dict(version=k, trades=len(t), per_trade=round(t.pts.mean(), 2), total=round(t.pts.sum()), win=round(100 * (t.pts > 0).mean()), days=len(d), days_up=round(100 * (d > 0).mean()), worst_day=round(d.min()), by_month=t.groupby(t.t.dt.strftime("%m")).pts.sum().round().to_dict()))
R = pd.DataFrame(rows); out = [f"IG bars {IDX[0]} .. {IDX[-1]}, {len(IDX)} bars; trades counted from {start}", R.to_string(index=False), ""]
alld = sorted(set().union(*[set(d.index) for d in D.values()])); b = D["S0 live"].reindex(alld).fillna(0)
for k in list(X)[1:]:
    x = D[k].reindex(alld).fillna(0) - b; out.append(f"{k:24s} minus live, per day: mean {x.mean():+.1f} pts, total {x.sum():+.0f}, t {x.mean()/x.std()*len(x)**.5:+.2f}, better on {100*(x>0).mean():.0f}% / worse on {100*(x<0).mean():.0f}% of {len(x)} days")
for nm, f in (("demo", "/home/claude/qlab/runs/ig_demo/score_trades.csv"), ("live", "/home/claude/qlab/runs/ig_live/score_trades.csv")):
    if os.path.exists(f):
        a = pd.read_csv(f); out.append(f"ACTUAL {nm} Score trades: n {len(a)}, points {a.pts.sum():+.1f}, per trade {a.pts.mean():+.2f}, first {a.opened.iloc[0][:10]}")
open("/home/claude/qlab/runs/research/score_ig_replay.txt", "w").write(__doc__ + "\n" + "\n".join(out) + "\n"); print("\n".join(out))
