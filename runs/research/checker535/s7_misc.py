from common import *
from common import _first
import warnings; warnings.filterwarnings("ignore")
out = []
def P(*a):
    s = " ".join(str(x) for x in a); print(s, flush=True); out.append(s)
def rep(lab, rows):
    df = pd.DataFrame(rows, columns=["day", "bp"]); df["y"] = df.day.dt.year; P(f"  {lab:74s} {fmt(summ(df))}")
q = load_alpaca("QQQ"); Q = [(day, m, mkD(o, h, l, c)) for day, m, o, h, l, c, v, ok in days_cash(q) if ok]
tk = load_dukas("USATECHIDXUSD"); n5 = load_nq5()
LON = [(day, m, mkD(o, h, l, c)) for day, m, o, h, l, c in sessions(tk, 180, 385, 0) if day.weekday() < 5 and len(c) >= 300 and m[0] == 0]
ASIA = [(day, m, mkD(o, h, l, c)) for day, m, o, h, l, c in sessions(tk, 1140, 480, 1) if day.weekday() < 5 and len(c) >= 380 and m[0] == 0]
LON5 = [(day, m, mkD(o, h, l, c)) for day, m, o, h, l, c in sessions(n5, 180, 385, 0) if day.weekday() < 5 and len(c) >= 60]
# ---- (b)/(d) return-to-edge entry diagnostics
def ret_diag(S, rm, cut, cost, lab, by_count_bar=None):
    n_all = n_midskip = n_openinside = 0; A, Bs, Cs, Dd = [], [], [], []
    for day, m, D in S:
        o, h, l, c = D[:4]
        if by_count_bar: ir = rm // by_count_bar; ic = (rm + cut) // by_count_bar
        else: ir = int(np.searchsorted(m, rm)); ic = int(np.searchsorted(m, rm + cut))
        if ir < 2 or ir >= len(c) - 5: continue
        H, L = h[:ir].max(), l[:ir].min(); W = H - L
        if W <= 0: continue
        fb = first_break(h, l, o, ir, ic, H, L)
        if not fb: continue
        k, s, _ = fb; edge = H if s == 1 else L; mid = (H + L) / 2; seg = (l[k + 1:ic] <= edge) if s == 1 else (h[k + 1:ic] >= edge)
        if not len(seg) or not seg.any(): continue
        j = int(seg.argmax()) + k + 1; e = min(edge, o[j]) if s == 1 else max(edge, o[j]); n_all += 1; inside = (o[j] < edge) if s == 1 else (o[j] > edge); n_openinside += inside
        if (s == 1 and e <= mid) or (s == -1 and e >= mid): n_midskip += 1
        else: A.append((day, fast(D, j, s, e, mid, edge + s * W, None, cost)[0] * 1e4))
        Bs.append((day, fast(D, j, s, edge, mid, edge + s * W, None, cost)[0] * 1e4) if not ((s == 1 and l[j] <= mid) or (s == -1 and h[j] >= mid)) or True else None)   # fill AT the edge always (a resting limit order)
        # strict: first later bar that OPENS outside the range and trades back to the edge
        cond = ((o[k + 1:ic] > edge) & (l[k + 1:ic] <= edge)) if s == 1 else ((o[k + 1:ic] < edge) & (h[k + 1:ic] >= edge))
        if len(cond) and cond.any(): j2 = int(cond.argmax()) + k + 1; Cs.append((day, fast(D, j2, s, edge, mid, edge + s * W, None, cost)[0] * 1e4))
        # the vendor's picture read literally: stop 'a little inside' = 0.25 range inside the edge, target 1 range beyond
        Dd.append((day, fast(D, j, s, edge, edge - s * .25 * W, edge + s * W, None, cost)[0] * 1e4))
    P(f" {lab}: return entries {n_all}; dropped by the 'entry beyond the midpoint' rule {n_midskip} ({n_midskip/max(n_all,1):.1%}); entry bar OPENED already back inside the range (filled at the open, better than the edge) {n_openinside} ({n_openinside/max(n_all,1):.0%})")
    rep("   as the proposer coded it (stop mid, target 1x)", A); rep("   fill always AT the edge (resting limit), stop mid, target 1x", Bs); rep("   strict pullback: bar opens outside, then touches the edge", Cs); rep("   stop 0.25 range inside the edge, target 1x (the picture, literally)", Dd)
P("RETURN-TO-EDGE ENTRY: what the code does, and three other readings")
ret_diag(Q, 30, 120, C1, "NY 30m QQQ 1m"); ret_diag(Q, 60, 90, C1, "NY 60m QQQ 1m"); ret_diag(LON, 15, 75, 2 * C1, "London 15m Dukas 1m"); ret_diag(LON5, 15, 75, 2 * C1, "London 15m futures 5m (bar count, as the proposer)", 5); ret_diag(LON, 60, 90, 2 * C1, "London 60m Dukas 1m"); ret_diag(ASIA, 60, 90, 2 * C1, "Asia 60m Dukas 1m")
# ---- DST mismatch weeks (New York on summer time, London not, or the reverse): 03:00 NY is 07:00 London
def lon_split(S):
    a, b = [], []
    for day, m, D in S:
        o, h, l, c = D[:4]; ir = int(np.searchsorted(m, 10)); H, L = h[:ir].max(), l[:ir].min(); fb = first_break(h, l, o, ir, len(c), H, L)
        if not fb or H <= L: continue
        k, s, e = fb; r = fast(D, k, s, e, L if s == 1 else H, None, None, 2 * C1)[0] * 1e4
        t = pd.Timestamp(day).tz_localize(NY) + pd.Timedelta(hours=3); off = t.tz_convert("Europe/London").hour
        (a if off == 8 else b).append((day, r))
    return a, b
a, b = lon_split(LON); P("\nDAYLIGHT-SAVING WEEKS (London 10-minute breakout, stop far side, to 09:25 NY; Dukas 1m)"); rep("normal weeks (03:00 New York = 08:00 London)", a); rep("mismatch weeks (03:00 New York = 07:00 London)", b)
# ---- overnight-range quarter trades on complete 1m data
P("\nOVERNIGHT RANGE (16:00 previous day to 09:29) quarter trades, NY session, cost 0.87bp a side")
for lab, d, minon in (("Dukas Nasdaq 1m (complete nights)", tk, 600), ("futures 5m file (nights with missing hours kept if 100+ bars, as the proposer)", n5, 100)):
    top, bot = [], []
    for day, m, o, h, l, c in sessions(d, 960, 1440, 1):
        if day.weekday() >= 5: continue
        i0 = int(np.searchsorted(m, 1050)); 
        if i0 < minon or len(c) - i0 < (370 if minon == 600 else 70) or m[i0] != 1050: continue
        H, L = h[:i0].max(), l[:i0].min(); W = H - L; D = mkD(o[i0:], h[i0:], l[i0:], c[i0:]); e = o[i0]
        if W <= 0 or not (L <= e <= H): continue
        qq = (e - L) / W
        if qq >= .75 and H > e: top.append((day, fast(D, 0, 1, e, e - (H - e), H, None, C1)[0] * 1e4))
        elif qq <= .25 and e > L: bot.append((day, fast(D, 0, -1, e, e + (e - L), L, None, C1)[0] * 1e4))
    rep(f"open in the TOP quarter: buy to the overnight high 1:1 | {lab}", top); rep(f"open in the BOTTOM quarter: sell to the overnight low 1:1 | {lab}", bot)
P("   [proposer: top -4.3 n517, bottom -5.8 n364]")
# ---- multiple testing
P("\nMULTIPLE TESTING")
S = pd.read_csv(ROOT + "runs/research/maps/edgeful_threads_summary.csv"); ny_ = S[~S.trade.str.contains("Asia|London|ON ")]; oo = S[S.trade.str.contains("Asia|London|ON ")]
P(f"  the 98 lines' own t values: New York lines {len(ny_)}: mean t {ny_.t.mean():+.2f}, sd {ny_.t.std():.2f}, max {ny_.t.max():+.2f}, lines with t>=1.5: {(ny_.t>=1.5).sum()}; London/Asia/overnight lines {len(oo)}: mean t {oo.t.mean():+.2f}, max {oo.t.max():+.2f}")
from math import erf, sqrt
pn = lambda t: .5 * (1 - erf(t / sqrt(2)))
for N in (20, 45, 66, 98, 120):
    P(f"  {N:3d} independent no-edge lines: chance at least one shows t>=2.0: {1-(1-pn(2.0))**N:.0%} (expected {N*pn(2.0):.1f}); at least one t>=1.9: {1-(1-pn(1.9))**N:.0%} (expected {N*pn(1.9):.1f})")
rng = np.random.default_rng(7); K = 20000; ny = 11; npy = 134; hits = 0; hit_t = 0
for _ in range(K // 200):
    x = rng.standard_t(4, size=(200, ny, npy)); tot = x.reshape(200, -1); t = tot.mean(1) / (tot.std(1, ddof=1) / np.sqrt(tot.shape[1])); ys = x.sum(2); h1 = x[:, :5].mean((1, 2)); h2 = x[:, 5:].mean((1, 2))
    ok = (t >= 2) & (h1 > 0) & (h2 > 0) & ((ys > 0).mean(1) >= .6); hits += ok.sum(); hit_t += (t >= 2).sum()
p_all = hits / K; P(f"  simulated no-edge line (11 years x 134 fat-tailed trades): passes ALL the proposer's marks {p_all:.2%} of the time (t>=2 alone {hit_t/K:.2%}). So among {len(ny_)} New York lines with no edge and little cost drag: expected passes {len(ny_)*p_all:.2f}, chance of at least one {1-(1-p_all)**len(ny_):.0%}; among 120: {120*p_all:.1f} expected, {1-(1-p_all)**120:.0%}")
P(f"  t needed for a 5% family-wise error: 45 lines {2.84:.2f}, 120 lines {3.14:.2f} (one-sided Bonferroni). P1 has 2.0, P4 1.9 (1.6 on clock candles).")
P("  P1 was not one of 98 fresh draws: it was picked as the best of 17 splits in doc 534, then re-run in 535 - the same data both times, so its 535 'pass' is not a second test.")
# ---- P4 pooled over the three ETFs by day
import importlib
def candles(S, cost=C1, tm=1.375, sm=1.125):
    rows = []
    for day, m, D in S:
        o, h, l, c = D[:4]; ix = np.searchsorted(m, np.arange(0, 420, 30))
        for b in range(1, 12):
            a0, a1, a2 = ix[b - 1], ix[b], ix[b + 1]
            if a2 >= len(c) or a1 - a0 < 2 or a2 - a1 < 2: continue
            po, pc, co, cc = o[a0], c[a1 - 1], o[a1], c[a2 - 1]; rg = h[a1:a2].max() - l[a1:a2].min(); col = int(np.sign(cc - co))
            if rg <= 0 or col == 0 or col != -np.sign(pc - po) or max(co, cc) < max(po, pc) or min(co, cc) > min(po, pc): continue
            side = 1 if day.weekday() == 0 else -1
            if col != side: continue
            e = o[a2]; rows.append((day, b, rg / co, fast(D, a2, side, e, e - side * sm * rg, e + side * tm * rg, None, cost)[0] * 1e4))
    return pd.DataFrame(rows, columns=["day", "b", "rg", "bp"])
P("\nP4 POOLED: published sides on QQQ, SPY, IWM; range filter 0.5-3% on QQQ and scaled to each ETF's own typical candle; one number per day (average of that day's trades across the three)")
allc = []
for sym, lo in (("QQQ", .005), ("SPY", .0037), ("IWM", .0056)):
    d = load_alpaca(sym) if sym != "QQQ" else q; S_ = [(day, m, mkD(o, h, l, c)) for day, m, o, h, l, c, v, ok in days_cash(d) if ok]; X = candles(S_); X = X[(X.rg >= lo) & (X.rg <= lo * 6)]; X["mk"] = sym; allc.append(X)
A = pd.concat(allc); dm = A.groupby("day").bp.mean().reset_index(); dm["y"] = dm.day.dt.year; P(f"  trades {len(A)}, mean {A.bp.mean():+.2f}bp | day-average: {fmt(summ(dm))}")
P("  by year (day-average): " + " | ".join(f"{y} {g.bp.mean():+.1f} n{len(g)}" for y, g in dm.groupby("y")))
o2 = A[A.mk != "QQQ"]; dm2 = o2.groupby("day").bp.mean().reset_index(); dm2["y"] = dm2.day.dt.year; P(f"  SPY+IWM only (QQQ left out): trades {len(o2)} | day-average: {fmt(summ(dm2))}")
qd = set(A[A.mk == "QQQ"].day); x = dm2[~dm2.day.isin(qd)]; P(f"  SPY/IWM signals on days QQQ had NO signal: {fmt(summ(x))}")
open(HERE + "out_s7.txt", "w").write("\n".join(out))
