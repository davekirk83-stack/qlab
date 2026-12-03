"""Doc 306 s.4 stage 3 - STOP AND TARGET (DK 3 Dec 11:26 "I like this approach so far"). Entry = stage 1 pick, management = stage 2 pick
(BE 25, trail 1 ATR, cap 36). Grid only the knobs stages 1-2 held fixed: floor stop STOP {30,45,60} pts x ATR stop {1.0,1.5,2.5} x target TGT_ATR {3,6,9,15}.
Same rule: pick ONLY on Jan-Jul 2026 fingerprint distance; verdict = that config on 2020-25.
Stage 2 notes follow. Stage 1 (ad_fingerprint.py) matched his frequency and win rate but our winners average ~27 pts vs his +41
and losers ~-31 vs his -38 (checker: no config near his trade rate gets past ~30). So keep the stage-1 pre-registered entry
(ign1.25 ds0.0 reg0 coil1 conv1) and grid only the exit/management knobs: break-even trigger BE {15,25,40,off}, trail TRAIL_ATR {1,2,3},
time cap CAP {36,72} bars. Same rule: pick ONLY on Jan-Jul 2026 fingerprint distance, verdict = that one config on 2020-25 (unseen)."""
import warnings; warnings.filterwarnings("ignore")
import os, sys, itertools, numpy as np, pandas as pd
sys.path.insert(0, "src"); os.environ.setdefault("QLAB_ROOT", os.getcwd())
src = open("src/ad_stack_gate.py").read(); exec(src[:src.index("R = []")])
nyh = lt.hour; recent = d.index >= "2025-10-01"
hmed = pd.Series(d.spread.values[recent]).groupby(nyh[recent]).median()
d["cost"] = pd.Series(nyh).map(hmed).fillna(hmed.median()).values + np.where(cash, 0.0, 1.0)
FP = dict(tpd=4.25, win=56.5, aw=41.0, al=-38.0, lng=50.0)
rows = []
IGN, DSH, reg, coil, conv_on = 1.25, 0.0, False, True, True
for ST_, SA_, TG_ in itertools.product((30.0, 45.0, 60.0), (1.0, 1.5, 2.5), (3.0, 6.0, 9.0, 15.0)):
    P7.IGN, P7.DSHARE, P7.BE, P7.TRAIL_ATR, P7.CAP = IGN, DSH, 25.0, 1.0, 36
    P7.STOP, P7.V11_STOP_ATR, P7.TGT_ATR = ST_, SA_, TG_
    F = P7.features(d); a = F.atr.values; ds = F.dshare.values; htf = F.htf.values; C_, H_, L_ = F.close.values, F.high.values, F.low.values; N = len(F)
    rng = H_ - L_; loc = np.where(rng > 0, (C_ - L_) / np.where(rng > 0, rng, 1), 0.5)
    s = F.sig.values * ((RNG20 <= 4.0 * a) if coil else 1)
    if conv_on:
        cv = np.where((ds >= 2 * max(DSH, 0.04)) & (loc >= 0.7) & (htf == 1), 1, np.where((ds <= -2 * max(DSH, 0.04)) & (loc <= 0.3) & (htf == -1), -1, 0))
        s = np.where(s == 0, cv, s)
    if reg: s = np.where(REG == s, s, 0)
    ok = (s != 0) & np.isfinite(a); ix = np.where(ok)[0]
    key = f"ADS st{int(ST_)} sa{SA_} tg{TG_}"
    sf = lambda x, ix=ix, s=s: sigframe(F.index[ix], s[ix].astype(int), "market", np.nan, np.maximum(P7.STOP, P7.V11_STOP_ATR * a[ix]), P7.TGT_ATR * a[ix], P7.CAP, dist=True)
    G.judge(key, d, sf, manage=ign_manage)
    t = pd.read_csv(f"{G.OUT}/{key.replace(' ', '_').replace('/', '-')}_trades.csv", parse_dates=["t"])
    w = t[(t.t >= "2026-01-01") & (t.t < "2026-08-01")]; o = t[t.t < "2026-01-01"]
    if len(w) < 20: continue
    days = pd.Series(d.index[(d.index >= "2026-01-01") & (d.index < "2026-08-01")].date).nunique()
    f = dict(tpd=len(w) / days, win=(w.pts > 0).mean() * 100, aw=w.pts[w.pts > 0].mean(), al=w.pts[w.pts <= 0].mean(), lng=(w.side > 0).mean() * 100 if "side" in w else 50)
    dist = abs(np.log(f["tpd"] / FP["tpd"])) + abs(f["win"] - FP["win"]) / 10 + abs(f["aw"] - FP["aw"]) / 20 + abs(f["al"] - FP["al"]) / 20 + abs(f["lng"] - FP["lng"]) / 20
    yr = o.groupby(o.t.dt.year).pts.mean().round(2).to_dict()
    rows.append(dict(cfg=key, dist=round(dist, 2), **{k: round(v, 1) for k, v in f.items()}, fit_pts=round(w.pts.mean(), 2),
                     oos_n=len(o), oos_pts=round(o.pts.mean(), 2), oos_t=round(o.pts.mean() / o.pts.std() * np.sqrt(len(o)), 2), oos_years=yr))
    print(rows[-1], flush=True)
R = pd.DataFrame(rows).sort_values("dist"); R.to_csv("runs/research/ad_fingerprint_stops.csv", index=False)
print("\nFINGERPRINT (his):", FP); print(R.head(10).drop(columns="oos_years").to_string(index=False))
b = R.iloc[0]; print("\nPRE-REGISTERED PICK:", b.cfg, "| OOS 2020-25: n", b.oos_n, "pts/trade", b.oos_pts, "t", b.oos_t, "| by year", b.oos_years)
