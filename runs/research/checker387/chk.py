import sys, os, pickle, numpy as np, pandas as pd
os.chdir("/home/claude/qlab"); sys.dont_write_bytecode = True
sys.path.insert(0, "src/research")
import coil_ignition_his_panel as HP, nq_complete as NC
CE = HP.CE; P = CE.P; TZ = "America/New_York"
OUT = "/tmp/claude-0/-home-claude/6103913e-5d93-5930-ba67-b97312457994/scratchpad/checker387/"
assert (P["atr"], P["coil"], P["maxc"], P["minexp"], P["cpos"], P["tgt"], P["maxd"], P["cool"]) == (20, 5, 4.0, 1.25, 0.5, 40.0, 5, 5), P
M = NC.minutes()
MT = M.index.values.astype("datetime64[ns]").astype("int64"); MO, MH, ML = M.open.values, M.high.values, M.low.values
_ny = M.index.tz_convert(TZ); MNY = (_ny.hour * 60 + _ny.minute).values
MIN = 60 * 10**9; FIVE = 5 * MIN

def build(start, end):
    b = NC.bars5(M, start, end); F = CE.features(b, -1.0)
    sig = np.where((F.core.values != 0) & F.pHTF.values.astype(bool) & F.pR.values.astype(bool), F.core.values, 0)
    ny = F.index.tz_convert(TZ); mins = (ny.hour * 60 + ny.minute).values; dow = ny.dayofweek.values
    closed = ((mins >= 955) & (mins < 1085)) | (dow == 5) | ((dow == 6) & (mins < 1085)) | ((dow == 4) & (mins >= 955))
    tday = np.array((ny + pd.Timedelta(hours=6)).date)
    return dict(bt=F.index.values.astype("datetime64[ns]").astype("int64"), sig=sig, closed=closed, tday=tday, atr=F.atr.values)

def sim(B, maxd=5, L=None, G=None, gross_gov=False, fav_first=False, cmult=1.0, coolmode="contain", flat5=False, stop=50.0, tact=47.0, toff=27.5):
    bt, sig, closed, tday, atr = B["bt"], B["sig"], B["closed"], B["tday"], B["atr"]
    T = []; exit_t = -1; exit_bar = -10**9; cnt = {}; pnl = {}
    for i in np.nonzero(sig)[0]:
        te = bt[i] + FIVE
        if te <= exit_t or closed[i] or i - exit_bar < P["cool"]: continue
        d = tday[i]
        if cnt.get(d, 0) >= maxd: continue
        p = pnl.get(d, 0.0)
        if L is not None and p <= -L: continue
        if G is not None and p >= G: continue
        k = np.searchsorted(MT, te)
        if k >= len(MT) or MT[k] - te > 10 * MIN: continue
        s = int(sig[i]); e = MO[k]; st = e - s * stop; tg = e + s * max(round(atr[i] * P["tgt"] / 0.25) * 0.25, 0.25); best = e; j = k; how = None
        while j < len(MT):
            if (not flat5 or (j - k) % 5 == 0) and 955 <= MNY[j] < 1085: x = MO[j]; how = "flat"; break
            o, h, l = MO[j], MH[j], ML[j]
            fav, adv = (h, l) if s == 1 else (l, h)
            ff = (abs(o - fav) < abs(o - adv)) if fav_first == 'auto' else fav_first
            if ff:
                if (o - st) * s < 0: x = o; how = "stop"; break       # open already beyond the standing stop
                if (fav - best) * s > 0:
                    best = fav
                    if (best - e) * s >= tact: st = max(st, best - toff) if s == 1 else min(st, best + toff)
                if (adv - st) * s <= 0: x = st; how = "stop"; break
                if (fav - tg) * s >= 0: x = tg; how = "target"; break
            else:
                if (adv - st) * s <= 0: x = o if (o - st) * s < 0 else st; how = "stop"; break
                if (fav - tg) * s >= 0: x = tg; how = "target"; break
                if (fav - best) * s > 0:
                    best = fav
                    if (best - e) * s >= tact: st = max(st, best - toff) if s == 1 else min(st, best + toff)
            j += 1
        if how is None: break
        pts = (x - e) * s; cash = 570 <= MNY[k] < 960; cost = (1.2 if cash else 2.2) * cmult
        T.append((MT[k], MT[j], s, e, x, pts, cost, how, d, i))
        exit_t = MT[j]; r = np.searchsorted(bt, MT[j], side="right") - 1
        exit_bar = r if coolmode == "contain" else int(np.searchsorted(bt, MT[j]))
        cnt[d] = cnt.get(d, 0) + 1; pnl[d] = p + (pts if gross_gov else pts - cost)
    T = pd.DataFrame(T, columns=["t", "tx", "side", "entry", "exit", "pts", "cost", "how", "day", "bar"])
    T["t"] = pd.to_datetime(T.t, utc=True); T["tx"] = pd.to_datetime(T.tx, utc=True); T["ig"] = T.pts - T.cost; T["yr"] = T.t.dt.year
    return T

PER = {"A": ("2023-12-15", None, "2024-01-01", "2100-01-01"), "B": ("2019-12-15", "2024-01-05", "2020-01-01", "2024-01-01")}
BARS = {k: build(v[0], v[1]) for k, v in PER.items()}
def run(per, **kw):
    T = sim(BARS[per], **kw); _, _, a, b = PER[per]; return T[(T.t >= a) & (T.t < b)].reset_index(drop=True)
def dd(x): c = np.cumsum(x); return float((c - np.maximum.accumulate(np.r_[0.0, c])[1:]).min()) if len(x) else 0.0
def dd0(x): c = np.cumsum(x); return float((c - np.maximum.accumulate(c)).min())
def line(lab, T):
    by = T.groupby("yr").ig.sum().round(0).astype(int).to_dict()
    return f"{lab:34s} n {len(T):5d}  IG {T.ig.sum():+8.0f}  gross {T.pts.sum():+8.0f}  DD {dd0(T.ig.values):+7.0f} (from0 {dd(T.ig.values):+7.0f})  avg {T.ig.mean():+.2f}  {by}"
if __name__ == "__main__":
    print("data:", M.index[0], M.index[-1], len(M))
    R = {}
    cfgs = [("control", {}), ("L100", dict(L=100)), ("L150", dict(L=150)), ("L200", dict(L=200)), ("G100", dict(G=100)), ("G150", dict(G=150)), ("G200", dict(G=200)), ("3/day", dict(maxd=3)), ("1/day", dict(maxd=1))]
    for cm, f5 in (("left", True), ("left", False), ("contain", False)):
        for per in "AB":
            print(f"\n== period {per} | cool-off convention {cm} | forced-flat check every {'5 min from entry' if f5 else 'minute'}")
            for lab, kw in cfgs:
                T = run(per, coolmode=cm, flat5=f5, **kw); R[(per, lab, cm, f5)] = T; print(line(lab, T))
            if f5: continue
            print("  exits control:", R[(per, "control", cm, f5)].how.value_counts().to_dict())
            print("  -- (a) favourable first")
            for lab, kw in (cfgs[0], cfgs[1], cfgs[-2], cfgs[-1]): T = run(per, coolmode=cm, fav_first=True, **kw); R[(per, lab + " fav", cm, f5)] = T; print(line(lab + " fav", T))
            print("  -- (b) costs doubled")
            for lab, kw in (cfgs[0], cfgs[1], cfgs[-1]): print(line(lab + " x2cost", run(per, coolmode=cm, cmult=2.0, **kw)))
            print("  -- (c) L100 on gross"); print(line("L100 gross-gov", run(per, coolmode=cm, L=100, gross_gov=True)))
    pickle.dump(R, open(OUT + "R.pkl", "wb"))
