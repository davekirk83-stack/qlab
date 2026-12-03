"""Doc 306 s.4 stage 4 - HIS OWN TRADE GEOMETRY (DK 3 Dec 16:44 "Continue").
Stages 1-3 used our break-even + trail. The one trade-management rule we hold in his own words (blueprint memory, his /CL room algo
2009-2021): "edge came from scaling in at -12 and -17 pips before a -26 hard stop, one +32 target for all lots, both sides".
His NQ stats (+41 avg win / -38 avg loss, 56% win) look like a fixed bracket, not a trail. So: stage-1 entry (ign1.25 ds0 reg0 coil1
conv1), no break-even, no trail, 3h cap (his panel), and his /CL geometry scaled to NQ by the hard stop S:
  A = fixed bracket: 1 lot, stop -S, target +1.23S (32/26).
  B = his scale-in: lot 1 at entry, lot 2 at -0.46S, lot 3 at -0.65S (12/26, 17/26), all out at -S or at +1.23S from the FIRST entry.
S in {30, 40, 50, 60, 80}. Pts per trade = sum over lots filled (each lot pays the bar cost). Same rule as before: pick ONLY on the
Jan-Jul 2026 fingerprint distance (per trade, all lots), verdict = that one config on 2020-25. Pre-registered before results."""
import warnings; warnings.filterwarnings("ignore")
import os, sys, numpy as np, pandas as pd
sys.path.insert(0, "src"); os.environ.setdefault("QLAB_ROOT", os.getcwd())
src = open("src/ad_stack_gate.py").read(); exec(src[:src.index("R = []")])
nyh = lt.hour; recent = d.index >= "2025-10-01"
hmed = pd.Series(d.spread.values[recent]).groupby(nyh[recent]).median()
d["cost"] = pd.Series(nyh).map(hmed).fillna(hmed.median()).values + np.where(cash, 0.0, 1.0)
FP = dict(tpd=4.25, win=56.5, aw=41.0, al=-38.0, lng=50.0)
IGN, DSH = 1.25, 0.0; P7.IGN, P7.DSHARE = IGN, DSH
F = P7.features(d); a = F.atr.values; ds = F.dshare.values; htf = F.htf.values; C_, H_, L_ = F.close.values, F.high.values, F.low.values
O_ = d.open.reindex(F.index).values; cost = d.cost.reindex(F.index).values; N = len(F)
rng = H_ - L_; loc = np.where(rng > 0, (C_ - L_) / np.where(rng > 0, rng, 1), 0.5)
s = F.sig.values * (RNG20 <= 4.0 * a)
cv = np.where((ds >= 2 * max(DSH, 0.04)) & (loc >= 0.7) & (htf == 1), 1, np.where((ds <= -2 * max(DSH, 0.04)) & (loc <= 0.3) & (htf == -1), -1, 0))
s = np.where(s == 0, cv, s).astype(int); s[~np.isfinite(a)] = 0
CAP = 36


def run(S, scale):
    adds = (0.46 * S, 0.65 * S) if scale else (); T = 1.23 * S; out = []; busy = -1
    for i in np.where(s != 0)[0]:
        if i <= busy or i + 1 >= N: continue
        sd = s[i]; e0 = O_[i + 1]; stop = e0 - sd * S; tgt = e0 + sd * T
        lots = [(e0, cost[i + 1])]; pend = [e0 - sd * x for x in adds]; res = None
        for j in range(i + 1, min(i + 1 + CAP, N)):
            adv = L_[j] if sd == 1 else H_[j]; fav = H_[j] if sd == 1 else L_[j]
            while pend and ((sd == 1 and adv <= pend[0]) or (sd == -1 and adv >= pend[0])):
                lots.append((pend.pop(0), cost[j]))                        # resting limit add, filled at its level
            if (sd == 1 and adv <= stop) or (sd == -1 and adv >= stop): res = (stop, j, "stop"); break   # stop first if both in one bar
            if (sd == 1 and fav >= tgt) or (sd == -1 and fav <= tgt): res = (tgt, j, "target"); break
        if res is None:
            j = min(i + CAP, N - 1)
            if j <= i + 1: continue
            res = (C_[j], j, "cap")
        px, j, how = res; busy = j
        pts = sum(sd * (px - e) - c for e, c in lots)
        out.append((F.index[i], sd, len(lots), pts, how))
    return pd.DataFrame(out, columns=["t", "side", "lots", "pts", "how"])


rows = []
for scale in (False, True):
    for S in (30, 40, 50, 60, 80):
        t = run(S, scale); key = f"AD{'B scalein' if scale else 'A bracket'} S{S}"
        w = t[(t.t >= "2026-01-01") & (t.t < "2026-08-01")]; o = t[t.t < "2026-01-01"]; f2 = t[t.t >= "2026-08-01"]
        days = pd.Series(F.index[(F.index >= "2026-01-01") & (F.index < "2026-08-01")].date).nunique()
        f = dict(tpd=len(w) / days, win=(w.pts > 0).mean() * 100, aw=w.pts[w.pts > 0].mean(), al=w.pts[w.pts <= 0].mean(), lng=(w.side > 0).mean() * 100)
        dist = abs(np.log(f["tpd"] / FP["tpd"])) + abs(f["win"] - FP["win"]) / 10 + abs(f["aw"] - FP["aw"]) / 20 + abs(f["al"] - FP["al"]) / 20 + abs(f["lng"] - FP["lng"]) / 20
        tt = lambda x: round(x.pts.mean() / x.pts.std() * np.sqrt(len(x)), 2)
        rows.append(dict(cfg=key, dist=round(dist, 2), **{k: round(v, 1) for k, v in f.items()}, fit_pts=round(w.pts.mean(), 2), lots=round(w.lots.mean(), 2),
                         oos_n=len(o), oos_pts=round(o.pts.mean(), 2), oos_t=tt(o), fwd_n=len(f2), fwd_pts=round(f2.pts.mean(), 2), fwd_t=tt(f2),
                         oos_years=o.groupby(o.t.dt.year).pts.mean().round(2).to_dict()))
        print(rows[-1], flush=True)
R = pd.DataFrame(rows).sort_values("dist"); R.to_csv("runs/research/ad_fingerprint_scalein.csv", index=False)
print("\nFINGERPRINT (his):", FP); print(R.drop(columns="oos_years").to_string(index=False))
for v in ("A bracket", "B scalein"):
    b = R[R.cfg.str.contains(v)].iloc[0]
    print(f"\nPRE-REGISTERED PICK ({v}):", b.cfg, "| OOS 2020-25: n", b.oos_n, "pts/trade", b.oos_pts, "t", b.oos_t, "| Aug-Nov 2026", b.fwd_pts, "t", b.fwd_t, "| by year", b.oos_years)
