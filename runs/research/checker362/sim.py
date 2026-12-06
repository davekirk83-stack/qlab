import numpy as np, pandas as pd, pickle, math
OUT = "/tmp/claude-0/-home-claude/6103913e-5d93-5930-ba67-b97312457994/scratchpad/checker362/"
PREP = pickle.load(open(OUT + "prep.pkl", "rb")); DAYS = PREP["days"]
R_EXACT = 2.896142586990191

def sim(exit_mode="live", path="1m", order="adv", R=R_EXACT, arm=0.94, trail=0.55, spread_bp=0.87, stop_slip_bp=0.0,
        engine_lag=False, brake=True, atr_col=6, eq0=100000.0, keep_live=False, entry_bar_stop=True):
    """exit_mode: 'live' (B0) or 'ad' (A1; keep_live=True -> A2).  path: '1m' or '5m' bars for the resting stop.
    order: 'adv' adverse extreme first | 'fav' favourable first | 'olhc' up-bar O-L-H-C, down-bar O-H-L-C.
    engine_lag=True reproduces the repo engine: stop/trail set at bar END, effective next bar, no stop on the entry bar, no close check."""
    hsf = spread_bp / 1e4 / 2; eq = eq0; trades = []; daily = []
    ad = exit_mode == "ad"; live = (exit_mode == "live") or keep_live
    for D in DAYS:
        if not D["ok"] or (brake and D["brake"]) or not D["dec"]:
            daily.append((D["day"], eq)); continue
        O, H, L, C, mend, mb = D["p1"] if path == "1m" else D["p5"]
        n = len(O); od = D["o"]
        decs = {}
        for (m0, m, cl, ub, lb, tw, a_all, a_rth) in D["dec"]: decs[m0] = (m, cl, ub, lb, tw, a_all if atr_col == 6 else a_rth)
        # decision bar index on the path = last path bar of the decision bucket
        dec_at = {}
        for i in range(n):
            b = int(mb[i])
            if b in decs: dec_at[b] = i
        dec_idx = {i: decs[b] for b, i in dec_at.items()}
        start = min(dec_idx)
        side = 0; pend = 0; pend_close = False; pend_atr = None; pend_size = 0.0
        for i in range(start, n):
            o = O[i]; h = H[i]; l = L[i]; c = C[i]
            if pend_close and side != 0:
                px = o * (1 - side * hsf); trades.append((D["day"], side, entry, px, size, "reverse", ei, i)); eq += side * (px - entry) * size; side = 0
            pend_close = False
            if pend != 0 and side == 0:
                side = pend; entry = o * (1 + side * hsf); size = pend_size; ei = i; stop = None; S = None
                if ad and pend_atr is not None and np.isfinite(pend_atr) and pend_atr > 0:
                    S = R * pend_atr; best = entry
                    if not engine_lag: stop = entry - side * S
                pend = 0
            elif pend != 0: pend = 0
            if side != 0 and S is not None:
                fav = h if side > 0 else l; adv = l if side > 0 else h; fill = None
                if engine_lag:
                    if stop is not None:
                        if side * (adv - stop) <= 0: fill = min(o, stop) if side > 0 else max(o, stop)
                    else: stop = entry - side * S       # set at the end of the entry bar
                    if fill is None:
                        if side * (fav - best) > 0: best = fav
                        if side * (best - entry) >= arm * S:
                            new = best - side * trail * S
                            if side * (new - stop) > 0: stop = new
                else:
                    if i == ei and not entry_bar_stop: pass
                    if side * (o - stop) <= 0: fill = o                       # gapped through at this bar's open
                    else:
                        if order == "adv": first_adv = True
                        elif order == "fav": first_adv = False
                        else: first_adv = (c >= o) == (side > 0)              # up-bar: low first (adverse for a long)
                        if first_adv and side * (adv - stop) <= 0: fill = stop
                        else:
                            if side * (fav - best) > 0: best = fav
                            if side * (best - entry) >= arm * S:
                                new = best - side * trail * S
                                if side * (new - stop) > 0: stop = new
                            # after the favourable extreme: adverse extreme (if it comes second) or the close
                            later = c if first_adv else adv
                            if side * (later - stop) <= 0: fill = stop
                if fill is not None:
                    px = fill * (1 - side * hsf) * (1 - side * stop_slip_bp / 1e4)
                    trades.append((D["day"], side, entry, px, size, "stop_gap" if fill == o and fill != stop else ("trail" if side * (stop - entry) > -S + 1e-12 else "hard"), ei, i)); eq += side * (px - entry) * size; side = 0
            dd = dec_idx.get(i)
            if dd is not None and i < n - 1:
                m, cl, ub, lb, tw, a = dd
                sg = 1 if cl > ub else -1 if cl < lb else 0; cur = side; stopped = 0
                if cur != 0 and live:
                    lvl = max(ub, tw) if cur > 0 else min(lb, tw)
                    if (cur > 0 and cl < lvl) or (cur < 0 and cl > lvl): pend_close = True; stopped = cur; cur = 0
                if sg != 0 and sg != cur and sg != stopped:
                    if cur != 0: pend_close = True
                    pend = sg; pend_size = eq / od; pend_atr = a
            if i == n - 1 and side != 0:
                px = c * (1 - side * hsf); trades.append((D["day"], side, entry, px, size, "eod", ei, i)); eq += side * (px - entry) * size; side = 0
        # fix label for band stop (pend_close without reversal is recorded as 'reverse'); harmless for stats
        daily.append((D["day"], eq))
    T = pd.DataFrame(trades, columns=["day", "side", "entry", "exit", "size", "why", "ei", "xi"]); T["ret"] = T.side * (T.exit - T.entry) / T.entry
    d = pd.Series([e for _, e in daily], index=pd.DatetimeIndex([dd for dd, _ in daily])); r = d.pct_change().dropna()
    return T, r

def st(T, r, a=None, b=None):
    if a is not None: r = r[(r.index >= a) & (r.index < b)]; T = T[(T.day >= a) & (T.day < b)]
    e = (1 + r).cumprod(); mo = r.groupby(r.index.to_period("M")).sum()
    return dict(trades=len(T), win=round(100 * (T.ret > 0).mean(), 1), bp=round(T.ret.mean() * 1e4, 2), ann=round(100 * r.mean() * 252, 2), sharpe=round(r.mean() / r.std() * math.sqrt(252), 2),
                worst_mo=round(100 * mo.min(), 2), maxdd=round(100 * (e / e.cummax() - 1).min(), 2))
def full(T, r):
    return {"all": st(T, r), "2016-20": st(T, r, "2016-01-01", "2021-01-01"), "2021-26": st(T, r, "2021-01-01", "2027-01-01"), "May24+": st(T, r, "2024-05-01", "2027-01-01")}
def show(lab, T, r):
    f = full(T, r); print(f"{lab:42s} " + " | ".join(f"{k}: " + " ".join(f"{kk}={vv}" for kk, vv in v.items()) for k, v in f.items()), flush=True)
