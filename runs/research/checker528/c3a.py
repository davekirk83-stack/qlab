"""Backtest trade list for check 2/3/4: checker_1219's live-faithful simulator (V0 = the live panel exit), function only. Run with cwd = longnq scratch copy."""
import sys; sys.dont_write_bytecode = True; sys.path.insert(0, "/home/claude/qlab/runs/research/checker_1219")
src = open("/home/claude/qlab/runs/research/checker_1219/faithful.py").read(); src = src[:src.index("rows = []")]
ns = {}; exec(src, ns); simf, SIG, V, IDX, np, pd, A = (ns[k] for k in ("simf", "SIG_LIVE", "V", "IDX", "np", "pd", "A"))
t = simf(SIG, *V["V0"]); t.to_csv("/home/claude/qlab/runs/research/checker528/bt_faithful_v0.csv", index=False)
I = t[(t.t >= "2020") & (t.t < "2026")]; print("calibration 2020-25: n", len(I), "pts", round(I.pts.mean(), 2), "t", round(I.pts.mean() / I.pts.std() * np.sqrt(len(I)), 2), "sd", round(I.pts.std(), 1), "win", round((I.pts > 0).mean(), 3))
