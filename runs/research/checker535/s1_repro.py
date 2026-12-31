from common import *
import warnings; warnings.filterwarnings("ignore")
out = []
def P(*a):
    s = " ".join(str(x) for x in a); print(s, flush=True); out.append(s)
def rep(lab, rows, prop=""):
    df = pd.DataFrame(rows, columns=["day", "bp"]); df["y"] = df.day.dt.year; P(f"  {lab:62s} {fmt(summ(df))}" + (f"   [proposer: {prop}]" if prop else "")); return df
# ---------- QQQ cash sessions
q = load_alpaca("QQQ"); Q = [(day, m, mkD(o, h, l, c), v) for day, m, o, h, l, c, v, ok in days_cash(q) if ok]
P(f"QQQ full sessions: {len(Q)} (proposer 2718)")
def ret_fam(D, m, ir, icut, cost, mode="stopfirst", need_mid=True):
    o, h, l, c = D[:4]; H, L = h[:ir].max(), l[:ir].min(); W = H - L
    if W <= 0 or ir >= len(c) - 5: return None
    fb = first_break(h, l, o, ir, icut, H, L)
    if not fb: return None
    k, s, _ = fb; edge = H if s == 1 else L; seg = (l[k + 1:icut] <= edge) if s == 1 else (h[k + 1:icut] >= edge)
    if not len(seg) or not seg.any(): return None
    j = int(seg.argmax()) + k + 1; e = min(edge, o[j]) if s == 1 else max(edge, o[j]); mid = (H + L) / 2; far = L if s == 1 else H
    if need_mid and ((s == 1 and e <= mid) or (s == -1 and e >= mid)): return None
    return [fast(D, j, s, e, st, tg, be, cost, mode)[0] * 1e4 for st, tg, be in ((mid, edge + s * W, None), (far, edge + s * W, None), (mid, edge + s * 2 * W, None), (mid, edge + s * W, edge + s * .5 * W))]
def orb_fam(D, m, ir, cost, mode="stopfirst"):
    o, h, l, c = D[:4]; H, L = h[:ir].max(), l[:ir].min(); W = H - L
    if W <= 0 or ir >= len(c) - 5: return None
    fb = first_break(h, l, o, ir, len(c), H, L)
    if not fb: return None
    k, s, e = fb; edge = H if s == 1 else L; far = L if s == 1 else H
    return k, s, e, W, [fast(D, k, s, e, far, None, None, cost, mode)[0] * 1e4, fast(D, k, s, e, far, edge + s * .5 * W, None, cost, mode)[0] * 1e4]
RN = ["1 stop mid, target 1x", "2 stop far, target 1x", "3 stop mid, target 2x", "4 stop mid, tgt 1x, BE at .5x"]
PR = {"NY 30m": ["-2.2 n2493", "-1.4", "-1.6", "-1.6"], "NY 60m": ["-0.7 n2095", "-0.5", "-0.2", "-1.1"], "London 15m": ["-4.3 n1202", "-4.4", "-3.9", "-4.0"], "London 60m": ["-4.2 n1042", "-5.9", "-3.8", "-4.1"], "Asia 60m": ["-3.2 n955", "-3.3", "-3.2", "-3.0"]}
for mode in ("stopfirst", "neutral"):
    P(f"\n=== NEW YORK, QQQ 1-minute, fill rule: {mode} ===")
    p1w, p1a, allb, orb = [], [], [], {15: [[], []], 30: [[], []], 60: [[], []]}; ret = {30: [[] for _ in range(4)], 60: [[] for _ in range(4)]}
    for day, m, D, v in Q:
        o, h, l, c = D[:4]; ix = lambda x: int(np.searchsorted(m, x)); i15 = ix(15); f15 = np.sign(c[i15 - 1] - o[0])
        for rm in (30, 60):
            r = ret_fam(D, m, ix(rm), ix(150), C1, mode)
            if r:
                for a in range(4): ret[rm][a].append((day, r[a]))
        for rm in (15, 30, 60):
            r = orb_fam(D, m, ix(rm), C1, mode)
            if r:
                k, s, e, W, rr = r; orb[rm][0].append((day, rr[0])); orb[rm][1].append((day, rr[1]))
                if rm == 60:
                    allb.append((day, rr[0], s, f15, e, W / o[0], m[k]))
                    if f15 == s: p1w.append((day, rr[0]))
                    elif f15 == -s: p1a.append((day, rr[0]))
    a = rep("P1 first-hour break WITH first 15 minutes, stop far side, to close", p1w, "+4.2 n1472 t2.0 halves +1.4/+6.5 8/11")
    rep("   AGAINST the first 15 minutes", p1a, "-2.8 n1126 t-1.3")
    P("   P1 by year: " + " | ".join(f"{y} {g.bp.mean():+.1f} n{len(g)}" for y, g in a.groupby("y")))
    for rm, pr in ((15, ("+0.6", "-1.4")), (30, ("+0.9", "+0.1")), (60, ("+1.4", "+1.1"))):
        rep(f"ORB NY {rm}m | stop far, to the end", orb[rm][0], pr[0]); rep(f"ORB NY {rm}m | stop far, target 0.5x", orb[rm][1], pr[1])
    for rm in (30, 60):
        for a in range(4): rep(f"RET NY {rm}m | {RN[a]}", ret[rm][a], PR[f"NY {rm}m"][a])
    if mode == "stopfirst":
        B = pd.DataFrame(allb, columns=["day", "bp", "side", "f15", "entry", "Wp", "m_break"]); B.to_csv(HERE + "p1_qqq_breaks.csv", index=False)
# V10
rows = {1: [], -1: []}
for day, m, D, v in Q:
    o, h, l, c = D[:4]; tp = (h + l + c) / 3; v = v.astype(float); cv = np.maximum(np.cumsum(v), 1); vw = np.cumsum(tp * v) / cv; i30 = int(np.searchsorted(m, 30)); e = o[i30]; dist = e / vw[i30 - 1] - 1
    if abs(dist) < .001: continue
    s = -int(np.sign(dist)); stop = e * (1 + dist); r = None
    for k in range(i30, len(c)):
        if (l[k] <= stop) if s == 1 else (h[k] >= stop): px = stop if k == i30 else (min(stop, o[k]) if s == 1 else max(stop, o[k])); r = s * (px / e - 1); break
        if k > i30 and ((h[k] >= vw[k]) if s == 1 else (l[k] <= vw[k])): t_ = max(vw[k], e) if s == 1 else min(vw[k], e); r = s * (t_ / e - 1); break
    if r is None: r = s * (c[-1] / e - 1)
    rows[-s].append((day, (r - 2 * C1) * 1e4))
P("\n=== VWAP reversion 10:00 (stop first; target = VWAP as it moves, NB uses the same bar's VWAP) ===")
rep("V10 back to VWAP from above", rows[1], "-3.7 n893"); rep("V10 back to VWAP from below", rows[-1], "-3.6 n750")
# ---------- futures 5m: London / Asia, the proposer's way (bar counts) and by the clock
n5 = load_nq5(); C2 = 2 * C1
def run_sess(d, start, length, shift, specs, by_clock, minbars, mode, bar=5, need_full=False):
    res = {}
    for day, m, o, h, l, c in sessions(d, start, length, shift):
        if day.weekday() >= 5 or len(c) < minbars: continue
        D = mkD(o, h, l, c)
        for kind, rmin, cutmin in specs:
            if by_clock:
                ir = int(np.searchsorted(m, rmin)); ic = int(np.searchsorted(m, cutmin)) if cutmin else None
                if need_full and (m[0] != 0 or ir < rmin // bar * .9): continue
            else: ir = rmin // bar; ic = cutmin // bar if cutmin else None
            if kind == "RET":
                r = ret_fam(D, m, ir, ic, C2, mode)
                if r:
                    for a in range(4): res.setdefault(("RET", rmin, a), []).append((day, r[a]))
            else:
                r = orb_fam(D, m, ir, C2, mode)
                if r:
                    for a in range(2): res.setdefault(("ORB", rmin, a), []).append((day, r[4][a]))
    return res
tk = load_dukas("USATECHIDXUSD")
flat = ((tk.high == tk.low)).groupby(tk.index.hour).mean(); P("\nDukas Nasdaq 1m: share of flat (high=low) bars by NY hour:", {k: round(v, 2) for k, v in flat.items()})
for mode in ("stopfirst", "neutral"):
    for lab, d, by_clock, bar, need in (("futures 5m file, proposer's bar-count indexing", n5, False, 5, False), ("futures 5m file, by the clock, complete range only", n5, True, 5, True), ("Dukascopy Nasdaq 1-minute, by the clock", tk, True, 1, True)):
        P(f"\n=== LONDON / ASIA on {lab}; fill rule {mode}; cost 1.74bp a side ===")
        L_ = run_sess(d, 180, 385, 0, [("RET", 15, 90), ("RET", 60, 150), ("ORB", 10, None)], by_clock, 60 if bar == 5 else 300, mode, bar, need)
        A_ = run_sess(d, 1140, 480, 1, [("RET", 60, 150), ("ORB", 15, None)], by_clock, 80 if bar == 5 else 380, mode, bar, need)
        for rm in (15, 60):
            for a in range(4): rep(f"RET London {rm}m | {RN[a]}", L_.get(("RET", rm, a), []), PR[f"London {rm}m"][a] if mode == "stopfirst" else "")
        for a in range(4): rep(f"RET Asia 60m | {RN[a]}", A_.get(("RET", 60, a), []), PR["Asia 60m"][a] if mode == "stopfirst" else "")
        rep("ORB London 10m | stop far, to the end", L_.get(("ORB", 10, 0), []), "-3.5 n1369"); rep("ORB London 10m | stop far, target 0.5x", L_.get(("ORB", 10, 1), []), "-3.6")
        rep("ORB Asia 15m | stop far, to the end", A_.get(("ORB", 15, 0), []), "-2.5 n1152"); rep("ORB Asia 15m | stop far, target 0.5x", A_.get(("ORB", 15, 1), []), "-3.4")
# ---------- ENG Asia 30m (19:00-04:00) by the clock on Dukas 1m and 5m
def eng(d, start, length, shift, cost, rng_lo=None, rng_hi=None, mults=(1.0, 1.0), mode="stopfirst", lastb=None):
    rows = []
    for day, m, o, h, l, c in sessions(d, start, length, shift):
        if day.weekday() >= 5 or len(c) < length * .6 / (m[1] - m[0] if len(m) > 1 else 1) * 0 + 30: continue
        D = mkD(o, h, l, c); nb = length // 30; ix = np.searchsorted(m, np.arange(0, length + 30, 30))
        for b in range(1, nb - 1):
            a0, a1, a2 = ix[b - 1], ix[b], ix[b + 1]
            if a1 - a0 < 2 or a2 - a1 < 2 or a2 >= len(c) or m[a0] >= 30 * b or m[a1] >= 30 * (b + 1): continue
            po, pc, co, cc = o[a0], c[a1 - 1], o[a1], c[a2 - 1]; rg = h[a1:a2].max() - l[a1:a2].min()
            if rg <= 0 or np.sign(cc - co) != -np.sign(pc - po) or cc == co or max(co, cc) < max(po, pc) or min(co, cc) > min(po, pc): continue
            if rng_lo is not None and not (rng_lo <= rg / co <= rng_hi): continue
            s = int(np.sign(cc - co)); e = o[a2]; r = fast(D, a2, s, e, e - s * mults[1] * rg, e + s * mults[0] * rg, None, cost, mode)[0] * 1e4
            rows.append((day, r, s, b, rg / co))
    return rows
P("\n=== ENGULFING ===")
for lab, d in (("futures 5m by clock", n5), ("Dukas 1m by clock", tk)):
    for mode in ("stopfirst", "neutral"):
        r = eng(d, 1140, 540, 1, C2, None, None, (1.0, 1.0), mode); rep(f"ENG Asia 30m, target 1 range, stop 1 range | {lab} | {mode}", [x[:2] for x in r], "-3.1 n2067 t-6.7" if mode == "stopfirst" else "")
for mode in ("stopfirst", "neutral"):
    r = eng(q, 570, 390, 0, C1, .005, .03, (1.375, 1.125), mode); E = pd.DataFrame(r, columns=["day", "bp", "side", "b", "rg"])
    rep(f"P4 NQ engulfing 30m NY both sides | QQQ | {mode}", [x[:2] for x in r], "+2.2 n1125 t0.9")
    w = E[((E.day.dt.weekday == 0) & (E.side == 1)) | ((E.day.dt.weekday > 0) & (E.side == -1))]; a = rep(f"P4 published weekday sides | QQQ | {mode}", list(zip(w.day, w.bp)), "+6.3 n582 t1.9 halves +8.6/+4.9 7/11")
    if mode == "stopfirst": E.to_csv(HERE + "p4_qqq_engulf.csv", index=False); P("   P4 by year: " + " | ".join(f"{y} {g.bp.mean():+.1f} n{len(g)}" for y, g in a.groupby("y")))
open(HERE + "out_s1.txt", "w").write("\n".join(out))
