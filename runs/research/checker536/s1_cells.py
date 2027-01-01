"""Checker 536, step 1: per-day result of every grid cell, GROSS of cost, for three entry families. Own code.
ORB  opening-range breakout: range 15/30/60 min; side long/short/first-break; target .25,.5,.75,1,1.5,2 ranges or close; stop .25..2 ranges from entry. 378 cells (proposer's grid).
RET  return-to-range: after the range is broken (touch) wait for price to come back to the broken edge, enter AT THE EDGE (resting limit) with the break; no entry after 150 min. same 378 cells.
ENG  30-minute engulfing candle by the clock (body covers previous body, opposite colour), first one of the day; enter next bar open; candle-range filter 0/0.3%/0.5%;
     side bull-only/bear-only/both; target .5,1,1.5,2 candle ranges or close; stop .5,1,1.5,2 candle ranges. 180 cells.
Inside a bar the stop is taken before the target; the entry bar's whole range counts against the stop; gaps through a stop fill at the bar open; targets fill at the level."""
import sys; sys.dont_write_bytecode = True
import numpy as np, pandas as pd, glob
ROOT = "/home/claude/qlab/"; HERE = ROOT + "runs/research/checker536/"
RNG = (15, 30, 60); TP = (.25, .5, .75, 1, 1.5, 2, None); SL = (.25, .5, .75, 1, 1.5, 2)
EF = (0., .003, .005); ETP = (.5, 1, 1.5, 2, None); ESL = (.5, 1, 1.5, 2)
def exits(o, h, l, c, k, s, e, W, tps, sls):
    """gross return for each (tp, sl). convert to a long problem by mirroring prices for shorts"""
    if s == 1: hh, ll, oo, cl, ee = h[k:], l[k:], o[k:], c[-1], e
    else: hh, ll, oo, cl, ee = -l[k:], -h[k:], -o[k:], -c[-1], -e
    n = len(hh); rmin = np.minimum.accumulate(ll); rmax = np.maximum.accumulate(hh[1:]) if n > 1 else np.array([])
    out = np.empty((len(tps), len(sls)))
    it = []
    for tp in tps:
        if tp is None or not len(rmax): it.append(n + 5); continue
        j = int(np.searchsorted(rmax, ee + tp * W, side="left")); it.append(j + 1 if j < len(rmax) else n + 5)
    for b, sl in enumerate(sls):
        st = ee - sl * W; i_s = int(np.searchsorted(-rmin, -st, side="left"))
        for a, tp in enumerate(tps):
            if i_s < n and i_s <= it[a]: px = st if i_s == 0 else min(st, oo[i_s])
            elif it[a] < n: px = ee + tp * W
            else: px = cl
            out[a, b] = (px - ee) / abs(ee)
    return out
def both(resL, resS, kL, kS):
    if kL is not None and (kS is None or kL < kS): return resL, 1
    if kS is not None and (kL is None or kS < kL): return resS, -1
    return None, 0
def day_all(o, h, l, c, mins, slen):
    nT, nS = len(TP), len(SL)
    orb = np.full((3, 3, nT, nS), np.nan); ret = np.full((3, 3, nT, nS), np.nan); eng = np.full((len(EF), 3, len(ETP), len(ESL)), np.nan)
    so = np.zeros((3, 3), np.int8); sr = np.zeros((3, 3), np.int8); se = np.zeros((len(EF), 3), np.int8); wo = np.full(3, np.nan); we = np.full((len(EF), 3), np.nan)
    icut = int(np.searchsorted(mins, 150))
    for ri, rm in enumerate(RNG):
        ir = int(np.searchsorted(mins, rm))
        if ir >= len(c) - 5 or ir < 3: continue
        H, L = h[:ir].max(), l[:ir].min(); W = H - L
        if W <= 0: continue
        wo[ri] = W / o[0]
        # ORB
        ks = {}
        for si, s in ((0, 1), (1, -1)):
            hit = np.flatnonzero(h[ir:] > H) if s == 1 else np.flatnonzero(l[ir:] < L)
            if len(hit):
                k = hit[0] + ir; e = max(H, o[k]) if s == 1 else min(L, o[k]); orb[ri, si] = exits(o, h, l, c, k, s, e, W, TP, SL); so[ri, si] = s; ks[s] = k
        r, s = both(orb[ri, 0], orb[ri, 1], ks.get(1), ks.get(-1))
        if r is not None: orb[ri, 2] = r; so[ri, 2] = s
        # RET
        js = {}
        for si, s in ((0, 1), (1, -1)):
            if s not in ks or ks[s] >= icut: continue
            k = ks[s]; edge = H if s == 1 else L
            back = np.flatnonzero(l[k + 1:icut] <= edge) if s == 1 else np.flatnonzero(h[k + 1:icut] >= edge)
            if len(back):
                j = back[0] + k + 1; ret[ri, si] = exits(o, h, l, c, j, s, edge, W, TP, SL); sr[ri, si] = s; js[s] = j
        r, s = both(ret[ri, 0], ret[ri, 1], js.get(1), js.get(-1))
        if r is not None: ret[ri, 2] = r; sr[ri, 2] = s
    # ENG
    nb = slen // 30; done = set(); first = {}
    for b in range(1, nb - 1):
        cur = np.flatnonzero((mins >= b * 30) & (mins < b * 30 + 30)); prv = np.flatnonzero((mins >= b * 30 - 30) & (mins < b * 30)); nxt = np.flatnonzero(mins >= b * 30 + 30)
        if len(cur) < 20 or len(prv) < 20 or len(nxt) < 5: continue
        po, pc, co, cc = o[prv[0]], c[prv[-1]], o[cur[0]], c[cur[-1]]; rg = h[cur].max() - l[cur].min(); s = int(np.sign(cc - co))
        if s == 0 or s != -np.sign(pc - po) or max(co, cc) < max(po, pc) or min(co, cc) > min(po, pc) or rg <= 0: continue
        res = None
        for fi, f in enumerate(EF):
            if rg / co < f: continue
            si = 0 if s == 1 else 1
            for key in ((fi, si), (fi, 2)):
                if key in done: continue
                if res is None: j = nxt[0]; res = exits(o, h, l, c, j, s, o[j], rg, ETP, ESL)
                eng[key] = res; se[key] = s; we[key] = rg / o[j]; done.add(key)
    return orb.ravel(), ret.ravel(), eng.ravel(), so, sr, se, wo, we
def load(mk):
    if mk in ("QQQ", "SPY"):
        d = pd.read_csv(ROOT + f"data_alpaca/{mk}_1m.csv.gz"); tz, op, slen = "America/New_York", 570, 390
    else:
        fs = sorted(glob.glob(ROOT + f"data_dukas/{mk}_*1m.csv.gz")); fs = [x for x in fs if "fill" not in x] + [x for x in fs if "fill" in x]
        d = pd.concat([pd.read_csv(x) for x in fs])
        tz, op, slen = {"DEUIDXEUR": ("Europe/Berlin", 540, 510), "GBRIDXGBP": ("Europe/London", 480, 510)}.get(mk, ("America/New_York", 570, 390))
    d["ts"] = pd.to_datetime(d.ts, utc=True); d = d.drop_duplicates("ts", keep="first").set_index("ts").sort_index(); d.index = d.index.tz_convert(tz)
    m = d.index.hour * 60 + d.index.minute - op; d = d[(m >= 0) & (m < slen)]; return d, op, slen
def build(mk):
    d, op, slen = load(mk); mins_all = (d.index.hour * 60 + d.index.minute - op).values; dates = d.index.normalize().tz_localize(None).values
    o, h, l, c = d.open.values, d.high.values, d.low.values, d.close.values; brk = np.r_[0, np.flatnonzero(dates[1:] != dates[:-1]) + 1, len(d)]
    days, A, B, E, SO, SR, SE, aux, WO, WE = [], [], [], [], [], [], [], [], [], []; skipped = 0
    for a, b in zip(brk[:-1], brk[1:]):
        mins = mins_all[a:b]; day = pd.Timestamp(dates[a])
        if day.weekday() >= 5: continue
        if b - a < int(slen * .95) or mins[0] != 0 or mins[-1] < slen - 3: skipped += 1; continue
        oo, hh, ll, cc = o[a:b], h[a:b], l[a:b], c[a:b]
        x = day_all(oo, hh, ll, cc, mins, slen); days.append(day); A.append(x[0]); B.append(x[1]); E.append(x[2]); SO.append(x[3]); SR.append(x[4]); SE.append(x[5]); WO.append(x[6]); WE.append(x[7])
        i30 = int(np.searchsorted(mins, 30)); aux.append((oo[0], oo[i30], cc[-1]))
    np.savez_compressed(HERE + f"cells_{mk}.npz", days=np.array(days, dtype="datetime64[D]"), ORB=np.array(A, np.float32), RET=np.array(B, np.float32), ENG=np.array(E, np.float32),
                        sORB=np.array(SO), sRET=np.array(SR), sENG=np.array(SE), aux=np.array(aux), wORB=np.array(WO), wENG=np.array(WE))
    print(mk, "sessions", len(days), "skipped", skipped, days[0].date(), days[-1].date(), "trade rate ORB/RET/ENG (30m both / filter0 both):",
          np.mean(~np.isnan(np.array(A)[:, 0])).round(2), flush=True)
if __name__ == "__main__":
    for mk in sys.argv[1:]: build(mk)
