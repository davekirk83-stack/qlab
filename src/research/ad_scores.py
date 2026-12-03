"""Doc 307 next step - AuclairsDad stage 5: his SETUP and TRIGGER as 0-100 SCORES, not yes/no gates.
His words (blueprint memory): SETUP score 0-100 = compression: bar-time behaviour, order-flow flattening, range stability, channel
tightness, activity decay. TRIGGER score 0-100 = activity surge, one-sided flow, range expansion, close location; plus directional
agreement of flow, candle and structure. Stage 4 showed our boolean entry picks direction about as well as chance (47% win at a fixed
bracket sized like his trades, chance ~45%, his 56.5%).
Build (all inputs known at the signal bar's close; ranks are rolling 2,000-bar percentiles of the PAST, so no look-ahead):
  setup components (on the 20 bars BEFORE the signal bar, low = compressed, so 100 - rank):
    range stability   = 20-bar high-low / ATR
    channel tightness = sd of 20 closes / ATR
    activity decay    = volume of the last 5 bars / mean of the 20
    flow flattening   = |sum delta| / sum volume over 10 bars
    (bar-time behaviour needs seconds-per-bar, which we don't have - left out and said so)
  trigger components (signal bar): volume / mean prior 20, |delta share|, range / mean prior 20 range, close location in the move direction.
  score = mean of the component percentiles. Direction = sign of the candle; flow sign and HTF EMA20/50 must agree.
Grid: setup >= {0,50,60,70} x trigger >= {60,70,80,90} x exits {A: fixed bracket S40 / +1.23S (his /CL shape, stage 4),
  P: panel stop 45, break-even +25, trail 1 ATR, target 9 ATR (stage 2/3 pick)}, 3h cap, one trade at a time.
Same rule: pick ONLY on Jan-Jul 2026 fingerprint distance; verdict = that config on 2020-25. Pre-registered before results."""
import warnings; warnings.filterwarnings("ignore")
import os, sys, itertools, numpy as np, pandas as pd
sys.path.insert(0, "src"); os.environ.setdefault("QLAB_ROOT", os.getcwd())
src = open("src/ad_stack_gate.py").read(); exec(src[:src.index("R = []")])
nyh = lt.hour; recent = d.index >= "2025-10-01"
hmed = pd.Series(d.spread.values[recent]).groupby(nyh[recent]).median()
d["cost"] = pd.Series(nyh).map(hmed).fillna(hmed.median()).values + np.where(cash, 0.0, 1.0)
FP = dict(tpd=4.25, win=56.5, aw=41.0, al=-38.0, lng=50.0); W = 2000; CAP = 36

F = P7.features(d); a = F.atr; v = F.vol.astype(float); dl = F.delta.astype(float); c = F.close; h = F.high; l = F.low; o = F.open
rk = lambda x: x.rolling(W, min_periods=500).rank(pct=True) * 100
p = lambda x: x.shift(1)                                                    # setup window ends at the bar BEFORE the signal bar
setup_parts = [100 - rk(p((h.rolling(20).max() - l.rolling(20).min()) / a)),
               100 - rk(p(c.rolling(20).std() / a)),
               100 - rk(p(v.rolling(5).mean() / v.rolling(20).mean())),
               100 - rk(p(dl.rolling(10).sum().abs() / v.rolling(10).sum().replace(0, np.nan)))]
rng_ = h - l; loc = ((c - l) / rng_.replace(0, np.nan)).fillna(0.5); side = np.sign(c - o)
trig_parts = [rk(v / p(v.rolling(20).mean())), rk((dl / v.replace(0, np.nan)).abs()), rk(rng_ / p(rng_.rolling(20).mean())),
              rk(np.where(side > 0, loc, 1 - loc) * 1.0 + 0 * c)]
SET = pd.concat(setup_parts, axis=1).mean(axis=1, skipna=False).values
TRG = pd.concat(trig_parts, axis=1).mean(axis=1, skipna=False).values
agree = (np.sign(dl.values) == side.values) & (F.htf.values == side.values) & (side.values != 0)
O_, H_, L_, C_, A_ = o.values, h.values, l.values, c.values, a.values; cost = d.cost.reindex(F.index).values; N = len(F); IDX = F.index
print("scores built", np.isfinite(SET).mean().round(3), np.isfinite(TRG).mean().round(3), flush=True)


def run(sig, exit_):
    out = []; busy = -1
    for i in np.where(sig != 0)[0]:
        if i <= busy or i + 1 >= N or not np.isfinite(A_[i]): continue
        s = int(sig[i]); e = O_[i + 1]; cst = cost[i + 1]
        if exit_ == "A": stop, tgt = e - s * 40, e + s * 49.2
        else: stop, tgt = e - s * max(45.0, 1.5 * A_[i]), e + s * 9 * A_[i]
        best = e; be = False; res = None
        for j in range(i + 1, min(i + 1 + CAP, N)):
            adv = L_[j] if s == 1 else H_[j]; fav = H_[j] if s == 1 else L_[j]
            if (s == 1 and adv <= stop) or (s == -1 and adv >= stop): res = (stop, j); break
            if (s == 1 and fav >= tgt) or (s == -1 and fav <= tgt): res = (tgt, j); break
            if exit_ == "P":
                best = max(best, fav) if s == 1 else min(best, fav)
                if not be and s * (best - e) >= 25: be = True; stop = e + s * cst
                if be:
                    t = best - s * A_[i]
                    if (s == 1 and t > stop) or (s == -1 and t < stop): stop = t
        if res is None:
            j = min(i + CAP, N - 1)
            if j <= i + 1: continue
            res = (C_[j], j)
        busy = res[1]; out.append((IDX[i], s, s * (res[0] - e) - cst))
    return pd.DataFrame(out, columns=["t", "side", "pts"])


tt = lambda x: round(x.pts.mean() / x.pts.std() * np.sqrt(len(x)), 2) if len(x) > 2 else np.nan
days = pd.Series(IDX[(IDX >= "2026-01-01") & (IDX < "2026-08-01")].date).nunique(); rows = []
for ts, tg, ex in itertools.product((0, 50, 60, 70), (60, 70, 80, 90), ("A", "P")):
    ok = agree & (TRG >= tg) & ((SET >= ts) if ts else True) & np.isfinite(TRG) & np.isfinite(SET)
    t = run(np.where(ok, side.values, 0), ex); key = f"ADSC set{ts} trg{tg} exit{ex}"
    w = t[(t.t >= "2026-01-01") & (t.t < "2026-08-01")]; oo = t[t.t < "2026-01-01"]; fw = t[t.t >= "2026-08-01"]
    if len(w) < 20: print(key, "too few fit trades", len(w)); continue
    f = dict(tpd=len(w) / days, win=(w.pts > 0).mean() * 100, aw=w.pts[w.pts > 0].mean(), al=w.pts[w.pts <= 0].mean(), lng=(w.side > 0).mean() * 100)
    dist = abs(np.log(f["tpd"] / FP["tpd"])) + abs(f["win"] - FP["win"]) / 10 + abs(f["aw"] - FP["aw"]) / 20 + abs(f["al"] - FP["al"]) / 20 + abs(f["lng"] - FP["lng"]) / 20
    rows.append(dict(cfg=key, dist=round(dist, 2), **{k: round(x, 1) for k, x in f.items()}, fit_pts=round(w.pts.mean(), 2),
                     oos_n=len(oo), oos_pts=round(oo.pts.mean(), 2), oos_t=tt(oo), oos_win=round((oo.pts > 0).mean() * 100, 1),
                     fwd_n=len(fw), fwd_pts=round(fw.pts.mean(), 2), fwd_t=tt(fw), oos_years=oo.groupby(oo.t.dt.year).pts.mean().round(2).to_dict()))
    print(rows[-1], flush=True)
R = pd.DataFrame(rows).sort_values("dist"); R.to_csv("runs/research/ad_scores.csv", index=False)
print("\nFINGERPRINT (his):", FP); print(R.drop(columns="oos_years").head(12).to_string(index=False))
b = R.iloc[0]
print("\nPRE-REGISTERED PICK:", b.cfg, "| OOS 2020-25: n", b.oos_n, "pts/trade", b.oos_pts, "t", b.oos_t, "win", b.oos_win,
      "| Aug-Nov 2026", b.fwd_pts, "t", b.fwd_t, "| by year", b.oos_years)
