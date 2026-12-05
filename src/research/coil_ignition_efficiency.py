"""Doc 350 part 2 - what in AuclairsDad's CoilIgnition study is usable. Part 1 (coil_ignition_exact.py): as shipped it loses on true order flow
(Apr-Nov 2026), but his third filter, displacement efficiency (shipped OFF, "calibrate from the log first"), separated the setups sharply on 14 cases.
His own instruction is to pick the threshold from the logged distribution. This does that, the way his logger is built: forward moves of setups.
FIXED BEFORE THE RUN:
 1. Core setups (188) split into efficiency thirds; forward 10/25/50-bar move per third; first half of the window (Apr-Jul) and second half (Aug-Nov) separately.
 2. A wider set so the count is not tiny: every "ignition bar" = his core setup WITHOUT the coil and coil-break conditions (true range >= 1.5 ATR, close
    position >= 0.70 / <= 0.30, delta share >= 0.15 with the bar's direction). Same thirds, same halves.
 3. Counted as a real separation only if the top third beats the bottom third at 25 and 50 bars in BOTH halves on the wider set.
 4. Can we even measure it without CME data? Correlation between the tick-rule stand-in (what IG and our long history give us) and true CME order flow on
    the same bars: delta sign, delta share, |delta| relative to its 20-bar mean, and efficiency itself.
 5. Trend filter: pass/fail forward move in each half (part 1 showed fail > pass on the whole window)."""
import sys, numpy as np, pandas as pd
sys.path.insert(0, "src/research"); import coil_ignition_exact as X
P = X.P
t = pd.read_csv("data_nq_cache/nq_true_delta_5m.csv.gz", index_col=0, parse_dates=True); t["delta"] = t.buy.astype("int64") - t.sell.astype("int64"); t.index = pd.to_datetime(t.index, utc=True)
F = X.features(t, P["dsh"]); c = t.close.values; h, l = t.high.values, t.low.values; rng = h - l; cpos = np.where(rng > 0, (c - l) / np.where(rng > 0, rng, 1), .5)
ign = np.where((F.expa >= 1.5) & (cpos >= .7) & (F.ds >= .15), 1, np.where((F.expa >= 1.5) & (cpos <= .3) & (F.ds <= -.15), -1, 0)); ign[:75] = 0
W = F.copy(); W["dir"] = ign
for k in (10, 25, 50): W[f"g{k}"] = (pd.Series(c).shift(-k).values - c) * ign
W = W[W.dir != 0]; half = pd.Timestamp("2026-08-01", tz="UTC")
def thirds(D, cols, lab):
    D = D.dropna(subset=["eff"]); q = D.eff.quantile([1/3, 2/3]).values; D = D.assign(tier=np.where(D.eff <= q[0], "low", np.where(D.eff <= q[1], "mid", "high")))
    print(f"{lab}: n {len(D)}, efficiency thirds cut at {q[0]:.2f} / {q[1]:.2f}")
    for nm, S in (("whole window", D), ("Apr-Jul", D[D.index < half]), ("Aug-Nov", D[D.index >= half])):
        print(f"   {nm:13s}" + " | ".join(f"{tier}: n {int((S.tier == tier).sum()):3d} 10b {S[cols[0]][S.tier == tier].mean():+6.1f} 25b {S[cols[1]][S.tier == tier].mean():+6.1f} 50b {S[cols[2]][S.tier == tier].mean():+6.1f}" for tier in ("low", "mid", "high")))
    return D
K = F[F.core != 0]; thirds(K, ("f10", "f25", "f50"), "1. CORE SETUPS"); D = thirds(W, ("g10", "g25", "g50"), "2. IGNITION BARS (no coil)")
ok = all(D[(D.index < half) == a][D.tier == "high"][g].mean() > D[(D.index < half) == a][D.tier == "low"][g].mean() for a in (True, False) for g in ("g25", "g50"))
print("3. top third beats bottom third at 25 and 50 bars in both halves:", "YES" if ok else "NO")
x = D.g50; print(f"   all ignition bars: 50-bar move {x.mean():+.1f} pts (t {x.mean()/x.std()*np.sqrt(len(x)):.2f}); correlation of efficiency with the 50-bar move {D.eff.corr(D.g50):+.3f} (rank {D.eff.rank().corr(D.g50.rank()):+.3f})")
near = pd.read_csv("data_nq_cache/nq_5m.csv", index_col=0, parse_dates=True); near.index = pd.to_datetime(near.index, utc=True); ov = near.index.intersection(t.index); a = near.reindex(ov); b = t.reindex(ov); Fa = X.features(a, 0.037); Fb = F.reindex(ov)
nz = (a.delta != 0) & (b.delta != 0); ada = a.delta.abs() / a.delta.abs().rolling(20).mean().shift(1); adb = b.delta.abs() / b.delta.abs().rolling(20).mean().shift(1); big = (b.delta.abs() / b.vol.replace(0, np.nan)) >= .15
print(f"4. STAND-IN against TRUE order flow, {len(ov)} shared bars: delta sign agrees {float((np.sign(a.delta[nz]) == np.sign(b.delta[nz])).mean())*100:.0f}% (on bars where true |delta share| >= 0.15: {float((np.sign(a.delta[nz & big]) == np.sign(b.delta[nz & big])).mean())*100:.0f}%)"
      f" | delta-share correlation {float((a.delta / a.vol.replace(0, np.nan)).corr(b.delta / b.vol.replace(0, np.nan))):+.2f} | relative |delta| correlation {float(ada.corr(adb)):+.2f} | efficiency rank correlation {float(Fa.eff.rank().corr(Fb.eff.rank())):+.2f} | volume correlation {float(a.vol.corr(b.vol)):+.2f}")
print("5. TREND FILTER on core setups, 50-bar move pass / fail:", " | ".join(f"{nm} {S.f50[S.pHTF].mean():+.1f} (n {int(S.pHTF.sum())}) / {S.f50[~S.pHTF].mean():+.1f} (n {int((~S.pHTF).sum())})" for nm, S in (("Apr-Jul", K[K.index < half]), ("Aug-Nov", K[K.index >= half]))))
D.to_csv("runs/research/coil_ignition_ignition_bars_true.csv")
