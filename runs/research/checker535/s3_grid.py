from common import *
from common import _first
import itertools, warnings; warnings.filterwarnings("ignore")
out = []
def P(*a):
    s = " ".join(str(x) for x in a); print(s, flush=True); out.append(s)
RANGES = (15, 30, 60); CUTS = (90, 150); STOPS = (.25, .5, 1.0); TGTS = (.5, 1, 2, 3); BES = (False, True)
EX = list(itertools.product(STOPS, TGTS, BES))
def entries(D, m, rm, cut, kind):
    """kind: RET (touch break then return to edge), RETC (5-minute close beyond the edge, then return), ORB (stop order at the edge). -> (j, side, e, edge, W) or None"""
    o, h, l, c = D[:4]; ir = int(np.searchsorted(m, rm)); ic = int(np.searchsorted(m, rm + cut))
    if ir < 3 or m[0] != 0 or ir >= len(c) - 5: return None
    H, L = h[:ir].max(), l[:ir].min(); W = H - L
    if W <= 0: return None
    if kind == "RETC":
        ends = np.searchsorted(m, np.arange(rm + 5, rm + cut + 1, 5)) - 1; ends = ends[(ends >= ir) & (ends < len(c))]
        if not len(ends): return None
        cc = c[ends]; up = cc > H; dn = cc < L; iu = _first(up); idn = _first(dn)
        if iu == idn: return None
        s = 1 if iu < idn else -1; k = int(ends[min(iu, idn)])
    else:
        fb = first_break(h, l, o, ir, ic, H, L)
        if not fb: return None
        k, s, e0 = fb
    edge = H if s == 1 else L
    if kind == "ORB": return k, s, e0, edge, W
    seg = (l[k + 1:ic] <= edge) if s == 1 else (h[k + 1:ic] >= edge)
    if not len(seg) or not seg.any(): return None
    j = int(seg.argmax()) + k + 1; e = min(edge, o[j]) if s == 1 else max(edge, o[j]); return j, s, e, edge, W
def grid(S, cost, mode):
    """S: list of (day, m, D). returns dict kind -> (days, matrix[nday, ncell], cell labels)"""
    res = {}
    for kind in ("RET", "RETC", "ORB"):
        cells = [(rm, cut) + ex for rm in RANGES for cut in CUTS for ex in EX]; M = np.full((len(S), len(cells)), np.nan)
        for di, (day, m, D) in enumerate(S):
            ci = 0
            for rm in RANGES:
                for cut in CUTS:
                    en = entries(D, m, rm, cut, kind)
                    if en is None: ci += len(EX); continue
                    j, s, e, edge, W = en
                    for st, tg, be in EX:
                        stop = edge - s * st * W; tgt = edge + s * tg * W
                        if s * (e - stop) > 0 and s * (tgt - e) > 0: M[di, ci] = fast(D, j, s, e, stop, tgt, edge + s * tg / 2 * W if be else None, cost, mode)[0] * 1e4
                        ci += 1
        res[kind] = (M, cells)
    return res
def report(lab, S, cost, mode, extra_cost_note=""):
    days = pd.DatetimeIndex([x[0] for x in S]); yrs = days.year.values; ys = sorted(set(yrs)); half = ys[len(ys) // 2]; a = yrs < half; b = ~a
    res = grid(S, cost, mode)
    for kind, nm in (("RET", "RETURN-TO-EDGE entry (break = any trade beyond the edge)"), ("RETC", "RETURN-TO-EDGE entry (break = a 5-minute close beyond the edge)"), ("ORB", "PLAIN BREAKOUT (stop order at the edge)")):
        M, cells = res[kind]; mean = np.nanmean(M, 0); n = (~np.isnan(M)).sum(0); sd = np.nanstd(M, 0, ddof=1); t = mean / (sd / np.sqrt(n)); h1 = np.nanmean(M[a], 0); h2 = np.nanmean(M[b], 0)
        gross = mean + 2 * cost * 1e4; both = (h1 > 0) & (h2 > 0); yup = np.array([np.mean([np.nansum(M[yrs == y, i]) > 0 for y in ys]) for i in range(len(cells))])
        passed = both & (t >= 2) & (yup >= .6)
        P(f" {lab} | {nm} | {mode}\n    cells {len(cells)} | trades per cell median {int(np.median(n))} | AFTER COST: positive overall {int((mean>0).sum())}, positive in BOTH halves {int(both.sum())}, pass all marks (both halves, t>=2, 60% yrs) {int(passed.sum())}"
          f"\n    after-cost bp per trade: median {np.median(mean):+.2f}, best {mean.max():+.2f} (t {t[mean.argmax()]:+.1f}), worst {mean.min():+.2f}, quartiles {np.percentile(mean,25):+.2f}/{np.percentile(mean,75):+.2f} | t: median {np.median(t):+.2f}, max {t.max():+.2f}, min {t.min():+.2f}"
          f"\n    BEFORE cost: median {np.median(gross):+.2f}, cells positive {int((gross>0).sum())}, positive in both halves {int(((h1+2*cost*1e4>0)&(h2+2*cost*1e4>0)).sum())}")
        df = pd.DataFrame(cells, columns=["range", "cut", "stop", "tgt", "be"]); df["bp"] = mean; df["t"] = t; df["both"] = both
        P("    median after-cost bp by range: " + ", ".join(f"{k}m {v:+.2f}" for k, v in df.groupby("range").bp.median().items()) + " | by stop: " + ", ".join(f"{k} {v:+.2f}" for k, v in df.groupby("stop").bp.median().items()) + " | by target: " + ", ".join(f"{k}x {v:+.2f}" for k, v in df.groupby("tgt").bp.median().items()) + " | breakeven no/yes: " + ", ".join(f"{v:+.2f}" for v in df.groupby("be").bp.median().values) + " | cutoff: " + ", ".join(f"{k} {v:+.2f}" for k, v in df.groupby("cut").bp.median().items()))
        if both.any(): P("    cells positive in both halves: " + "; ".join(f"r{r.range} cut{r.cut} stop{r.stop} tgt{r.tgt} be{int(r.be)}: {r.bp:+.2f} t{r.t:+.1f}" for r in df[df.both].sort_values("bp", ascending=False).head(8).itertuples()))
        df.to_csv(HERE + f"grid_{lab.split()[0]}_{lab.split()[1]}_{kind}_{mode}.csv", index=False)
q = load_alpaca("QQQ"); Q = [(day, m, mkD(o, h, l, c)) for day, m, o, h, l, c, v, ok in days_cash(q) if ok]
sp = load_alpaca("SPY"); SP = [(day, m, mkD(o, h, l, c)) for day, m, o, h, l, c, v, ok in days_cash(sp) if ok]
tk = load_dukas("USATECHIDXUSD")
LON = [(day, m, mkD(o, h, l, c)) for day, m, o, h, l, c in sessions(tk, 180, 385, 0) if day.weekday() < 5 and len(c) >= 300 and m[0] == 0]
ASIA = [(day, m, mkD(o, h, l, c)) for day, m, o, h, l, c in sessions(tk, 1140, 480, 1) if day.weekday() < 5 and len(c) >= 380 and m[0] == 0]
NYD = [(day, m, mkD(o, h, l, c)) for day, m, o, h, l, c in sessions(tk, 570, 390, 0) if day.weekday() < 5 and len(c) >= 370 and m[0] == 0]
P(f"sessions: QQQ NY {len(Q)}, SPY NY {len(SP)}, Dukas Nasdaq London {len(LON)}, Asia {len(ASIA)}, NY {len(NYD)}")
import sys
for mode in ("stopfirst", "neutral"):
    P(f"\n################ fill rule: {mode} ################")
    report("NY QQQ 1m 2016-26, cost 0.87bp/side", Q, C1, mode)
    report("LONDON DukasNasdaq 1m 2020-26, cost 1.74bp/side", LON, 2 * C1, mode)
    report("ASIA DukasNasdaq 1m 2020-26, cost 1.74bp/side", ASIA, 2 * C1, mode)
    if mode == "stopfirst":
        report("NY SPY 1m 2016-26, cost 0.87bp/side", SP, C1, mode)
        report("NYcfd DukasNasdaq 1m 2020-26, cost 0.87bp/side", NYD, C1, mode)
        report("LONDONhalfcost DukasNasdaq 1m, cost 0.87bp/side (as if NY cost)", LON, C1, mode)
        report("ASIAhalfcost DukasNasdaq 1m, cost 0.87bp/side (as if NY cost)", ASIA, C1, mode)
    open(HERE + "out_s3.txt", "w").write("\n".join(out))
