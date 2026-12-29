"""Doc 512 - the confirmed range-break trade, BUILT from the map (doc 511), then judged once on markets not used.
DK 29 Dec 08:29: "Most confirmations that traders talk about are confirmed range breaks or losses of range lows".
ENTRY (from the map): an established range (scanner v2, 4-hour bars) breaks UP and is confirmed (three closes in a row beyond the top by a tenth of the
range's height, or one close beyond by a third). Buy that confirming close. One position per market.
BUILD on the 18 mapped markets, choosing only from this grid:
  stop   S1 back inside the range by a tenth of its height | S2 the old middle | S3 a fixed 0.3 of the range under entry
  exit   X1 target one full range-height above entry | X2 no target: once 1R up, trail under each confirmed 4-hour swing low | X3 half out at +0.5 of the
         range and stop to entry, the rest trailed as X2.   30-day limit.
  filter F0 every confirmed up-break | F1 only ranges under 30 days old and not wider than 10 ATR (the map: young and narrow break best)
  Also measured, not part of the choice: only in a daily uptrend; entry on a resting bid at the broken edge instead (retest) for the chosen stop and exit.
CONTROL for the chosen rule: 300 portfolios of random buys at any time in the same market's record, same stop distance, same exit.
SEPARATE SMALL LINE: lost range low, sold, only in a daily downtrend, crypto only, mirror of the chosen rule.
COSTS each side: crypto 0.14%; indices and gold 0.01%; silver and oil 0.03%; FX 0.005%; financing 0.018% a day outside crypto (FX 0.005%).
JUDGE once, rule in FROZEN: AVAX, LTC; France 40, Japan 225, Australia 200, Hong Kong; and ten currency pairs as a third group (said beforehand: currencies
are the hard case; the record says they do not trend at this scale).   Usage: python src/research/range_break_build.py build | judge"""
import sys, numpy as np, pandas as pd, warnings; warnings.filterwarnings("ignore")
sys.path.insert(0, "src"); sys.path.insert(0, "src/research"); import structure_scanner as S
_a = sys.argv[:]; sys.argv = ["x", "none"]; import range_trade_build as B; sys.argv = _a
COST = {**B.COST, "fx": (0.00005, 0.00005)}
BUILD = {**B.BUILD, **B.JUDGE}
JUDGE = {"AVAXUSDT": "crypto", "LTCUSDT": "crypto", "FRAIDXEUR": "index", "JPNIDXJPY": "index", "AUSIDXAUD": "index", "HKGIDXHKD": "index",
         **{p: "fx" for p in ("EURUSD", "GBPUSD", "USDJPY", "AUDUSD", "USDCHF", "USDCAD", "NZDUSD", "EURJPY", "GBPJPY", "EURGBP")}}
FROZEN = (1, 2, False)     # frozen 29 Dec 2026 after the build (runs/research/maps/range_break_build.txt): stop back inside the range by a tenth; no target, trail under 4h swing lows once 1R up; every confirmed up-break (the young/narrow filter did not help). Build: 626 trades, 41% won, +0.38R, +0.39 then +0.37.
def prep(name):
    d4, dd = B.load_any(name); d4 = d4[d4.index >= "2019-09-01"]; cl, cur, X = S.walk(d4); t = d4.index
    up = (dd.close.ewm(span=50, adjust=False).mean() > dd.close.ewm(span=200, adjust=False).mean()).shift(1).reindex(t.normalize(), method="ffill").fillna(False).values
    sl = np.zeros(len(t)); last = np.nan; ci = set(int(i) + S.PIV for i in X["sli"]); conf = {int(i) + S.PIV: X["L"][int(i)] for i in X["sli"]}
    for k in range(len(t)):
        if k in conf: last = conf[k]
        sl[k] = last
    ev = [dict(j=r["end"], sd=r["exit"], RH=r["RH"], RL=r["RL"], w=r["RH"] - r["RL"], age=r["end"] - r["s0"], watr=(r["RH"] - r["RL"]) / X["A"][r["end"]], up=bool(up[r["end"]])) for r in cl]
    return ev, dict(H=X["H"], L=X["L"], C=X["C"], O=d4.open.values, t=t, N=len(t), sl=sl, sh=None)
def one(X, j, e, sd, w, stop, xk):
    H, L, C, O, N, SL = X["H"], X["L"], X["C"], X["O"], X["N"], X["sl"]; risk = (e - stop) * sd
    if risk <= 0: return None
    pos = 1.0; pnl = 0.0; st = stop; armed = False; half = False; kx = j
    for kx in range(j + 1, min(j + 181, N)):
        lo, hi = (L[kx], H[kx]) if sd == 1 else (-H[kx], -L[kx]); s_ = st * sd; op = O[kx] * sd
        if lo <= s_: px = min(s_, op) * sd; pnl += pos * sd * (px - e); pos = 0; break
        if xk == 1 and hi >= (e + sd * w) * sd: pnl += pos * w; pos = 0; break
        if xk == 3 and not half and hi >= (e + sd * 0.5 * w) * sd: pnl += 0.5 * 0.5 * w; pos = 0.5; half = True; st = e if sd == 1 else e
        if xk in (2, 3) and sd == 1:
            if not armed and hi >= e + risk: armed = True
            if armed and np.isfinite(SL[kx]) and SL[kx] * 0.999 > st and SL[kx] * 0.999 < C[kx]: st = SL[kx] * 0.999
        if xk in (2, 3) and sd == -1:                                            # shorts: trail above the highest high of the last 30 bars once 1R down (no swing-high array kept)
            if not armed and -lo >= 0 and (e - L[kx]) >= risk: armed = True
            if armed: hh = H[max(kx - 30, j):kx + 1].max() * 1.001; st = min(st, hh) if hh > C[kx] else st
    if pos > 0: pnl += pos * sd * (C[kx] - e)
    return pnl, kx, risk
def run(ev, X, cost, fin, sk, xk, f1, sd=1, uponly=None, retest=False):
    out = []; busy = -1; t = X["t"]
    for q in ev:
        j, w = q["j"], q["w"]
        if q["sd"] != sd or j <= busy or j + 2 >= X["N"]: continue
        if f1 and not (q["age"] < 180 and q["watr"] <= 10): continue
        if uponly is not None and q["up"] != uponly: continue
        edge = q["RH"] if sd == 1 else q["RL"]; mid = (q["RH"] + q["RL"]) / 2; e = X["C"][j]; j0 = j
        if retest:
            hit = [k for k in range(j + 1, min(j + 31, X["N"])) if ((X["L"][k] <= edge) if sd == 1 else (X["H"][k] >= edge))]
            if not hit: continue
            j0 = hit[0]; e = edge
        stop = (edge - sd * 0.1 * w) if sk == 1 else mid if sk == 2 else (e - sd * 0.3 * w)
        r = one(X, j0, e, sd, w, stop, xk)
        if r is None: continue
        pnl, kx, risk = r; days = (t[kx] - t[j0]).total_seconds() / 86400; net = pnl / e - 2 * cost - fin * days; busy = kx
        out.append(dict(t=t[j0], tx=t[kx], j=j0, e=e, stop=stop, w=w, sd=sd, pct=net * 100, R=net * e / risk, days=days, RH=q["RH"], RL=q["RL"]))
    return out
def summ(T):
    if not len(T): return "0 trades"
    cum = T.sort_values("t").R.cumsum(); dd = (cum - cum.cummax()).min(); m = T.groupby(T.t.dt.to_period("M")).R.sum()
    return f"{len(T):4d} trades | won {(T.R > 0).mean():.0%} | {T.R.mean():+.2f}R ({T.pct.mean():+.2f}% of position) | total {T.R.sum():+6.1f}R | worst fall {dd:+5.1f}R | 2020-23 {T[T.t < '2024'].R.mean():+.2f} ({(T.t < '2024').sum()}) 2024-26 {T[T.t >= '2024'].R.mean():+.2f} ({(T.t >= '2024').sum()}) | months up {(m > 0).mean():.0%} | hold {T.days.median():.1f}d"
def allm(P, SET, **kw): return pd.DataFrame([dict(r, mkt=n, grp=SET[n]) for n in P for r in run(P[n][0], P[n][1], *COST[SET[n]], **kw)])
def control(P, SET, T, sk, xk, n=300, seed=7):
    rng = np.random.default_rng(seed); means = []
    for _ in range(n):
        rs = []
        for r in T.itertuples():
            X = P[r.mkt][1]; j = int(rng.integers(200, X["N"] - 200)); e = X["C"][j]      # corrected 29 Dec: a buy at ANY time in that market's record. The first version drew within 15 days either side of the real entry, which let the control buy BEFORE the break and collect the break itself; stop = e - (r.e - r.stop) / r.e * e
            o = one(X, j, e, 1, r.w / r.e * e, stop, xk)
            if o is None: continue
            c, f = COST[SET[r.mkt]]; days = (X["t"][o[1]] - X["t"][j]).total_seconds() / 86400; rs.append((o[0] / e - 2 * c - f * days) * e / o[2])
        means.append(np.mean(rs))
    return np.array(means)
if __name__ == "__main__":
    mode = sys.argv[1]; SET = BUILD if mode == "build" else JUDGE; P = {}
    for n in SET:
        try: P[n] = prep(n); print(f"{n}: {sum(1 for q in P[n][0] if q['sd'] == 1)} up-breaks, {sum(1 for q in P[n][0] if q['sd'] == -1)} lost lows", flush=True)
        except Exception as ex: print(n, "no data", str(ex)[:90])
    if mode == "build":
        for f1 in (False, True):
            for sk in (1, 2, 3):
                for xk in (1, 2, 3):
                    T = allm(P, SET, sk=sk, xk=xk, f1=f1); print(f"{'F1' if f1 else 'F0'} stop S{sk} exit X{xk}: {summ(T)}\n      " + " ; ".join(f"{g} {x.R.mean():+.2f}R ({len(x)})" for g, x in T.groupby("grp")))
    else:
        sk, xk, f1 = FROZEN; T = allm(P, SET, sk=sk, xk=xk, f1=f1); T.to_csv("runs/research/maps/range_break_judged.csv", index=False)
        print(f"\nJUDGED RUN, frozen rule S{sk} X{xk} {'F1' if f1 else 'F0'}, unseen markets:\n  ALL       {summ(T)}")
        for g, x in T.groupby("grp"): print(f"  {g:9s} {summ(x)}")
        for g, x in T.groupby("mkt"): print(f"     {g:10s} {len(x):3d} trades {x.R.mean():+.2f}R, won {(x.R > 0).mean():.0%}")
        nf = T[T.grp != "fx"]; print(f"  coins and indices only {summ(nf)}"); print("  by year (coins and indices): " + ", ".join(f"{y} {x.R.sum():+.1f}R ({len(x)})" for y, x in nf.groupby(nf.t.dt.year)))
        for g in ("crypto", "index", "fx"):
            x = T[T.grp == g]
            if len(x): c = control(P, SET, x, sk, xk); print(f"  control {g}: random buys at any time average {c.mean():+.2f}R; the real {x.R.mean():+.2f}R beats {(c < x.R.mean()).mean():.0%} of them")
        print("\nEXAMPLES:"); ex = nf.sort_values("t"); ix = [0, len(ex) // 4, len(ex) // 2, 3 * len(ex) // 4, len(ex) - 2, len(ex) - 1]
        for r in ex.iloc[ix].itertuples(): print(f"  {r.mkt} range {r.RL:.6g}-{r.RH:.6g} broke up; BUY {r.e:.6g} on {r.t:%d %b %Y %H:%M}, stop {r.stop:.6g}; out {r.tx:%d %b %Y} after {r.days:.0f} days: {r.pct:+.1f}% ({r.R:+.2f}R)")
