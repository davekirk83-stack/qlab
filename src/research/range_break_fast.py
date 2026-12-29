"""Doc 514 - the range-break trade on a FAST confirmation (DK 29 Dec 08:48: "Most breaks don't wait 4 hours to confirm - more like 15 minutes or an hour
I feel" / "Otherwise you'll have missed a lot of the pump"). Map: doc 513 (a 1-hour close is as good a confirmation as a 4-hour one and gets in a quarter of
the range earlier, with more false breaks).
ENTRY: an established range (scanner v2, 4-hour bars). While it is alive, the first 1-HOUR close above its top (the hour before closed at or under it): buy
that close. If stopped, one more entry is allowed on the next such close from the same range. One position per market. Simulated on 15-minute bars.
BUILD on the 18 mapped markets, choosing only from:
  stop  S1 back inside by a tenth of the range | S2 the old middle | S3 a fixed 0.3 of the range under entry
  exit  X2 no target; once 1R up trail under each confirmed 4-hour swing low | X3 half out at +0.5 of the range and stop to entry, rest trailed.  30-day limit.
  Shown beside: only when the daily EMA 50 is above the EMA 200. Compared with the slow version of doc 512 (626 trades, +0.38R, total +240R, worst fall -46R).
CONTROL for the chosen rule: random buys at any time in the same market's record, same stop distance, same exit (200 portfolios).
COSTS each side: crypto 0.14%; indices and gold 0.01%; silver and oil 0.03%; financing 0.018% a day outside crypto.
JUDGE once (rule in FROZEN): AVAX, LTC; France, Japan, Australia, Hong Kong. These six were already used once for the slow version (doc 512), so this is a
comparison of the two entries on the same unseen markets, not a first look.   Usage: python src/research/range_break_fast.py build | judge"""
import sys, glob, numpy as np, pandas as pd, warnings; warnings.filterwarnings("ignore")
sys.path.insert(0, "src"); import structure_scanner as S
exec(open("src/research/map_break_confirmation_speed.py").read().split("rows = []")[0].split("import structure_scanner as S")[1])       # M (18 markets) and m15()
COST = {"crypto": (0.0014, 0.0), "index": (0.0001, 0.00018), "metals/oil": (0.0003, 0.00018)}; GOLD = (0.0001, 0.00018)
JUDGE = {"AVAXUSDT": "crypto", "LTCUSDT": "crypto", "FRAIDXEUR": "index", "JPNIDXJPY": "index", "AUSIDXAUD": "index", "HKGIDXHKD": "index"}
FROZEN = (3, 2, False)     # frozen 29 Dec 2026 after the build: stop a fixed 0.3 of the range under entry; no target, trail under 4h swing lows once 1R up; all trends. Build: 916 trades, 36% won, +0.29R in both periods, total +262R, worst fall -54.5R.
def prep(name):
    d = m15(name); d4 = d.resample("4h").agg(S.AGG).dropna(); dd = d.resample("1D").agg(S.AGG).dropna(); cl, cur, X = S.walk(d4); t4 = d4.index; t = d.index
    up = (dd.close.ewm(span=50, adjust=False).mean() > dd.close.ewm(span=200, adjust=False).mean()).shift(1).reindex(t.normalize(), method="ffill").fillna(False).values
    s = pd.Series({t4[int(i) + S.PIV] + pd.Timedelta(hours=4): X["L"][int(i)] for i in X["sli"] if int(i) + S.PIV < len(t4)}).sort_index(); sl = s[~s.index.duplicated()].reindex(t, method="ffill").values
    rg = [(t.searchsorted(t4[r["det"]] + pd.Timedelta(hours=4)), min(t.searchsorted(t4[r["end"]] + pd.Timedelta(hours=4)), len(t) - 1) if "end" in r else len(t) - 1, r["RH"], r["RL"]) for r in cl + ([cur] if cur else [])]
    return dict(O=d.open.values, H=d.high.values, L=d.low.values, C=d.close.values, t=t, N=len(t), up=up, sl=sl, rg=rg, e1=(t.minute.values == 45))
def one(X, k, e, w, stop, xk):
    O, H, L, C, N, SL = X["O"], X["H"], X["L"], X["C"], X["N"], X["sl"]; risk = e - stop
    if risk <= 0: return None
    pos = 1.0; pnl = 0.0; st = stop; armed = False; half = False; kx = k
    for kx in range(k + 1, min(k + 2881, N)):
        if L[kx] <= st: pnl += pos * (min(st, O[kx]) - e); pos = 0; break
        if xk == 3 and not half and H[kx] >= e + 0.5 * w: pnl += 0.5 * 0.5 * w; pos = 0.5; half = True; st = max(st, e)
        if not armed and H[kx] >= e + risk: armed = True
        if armed and np.isfinite(SL[kx]) and st < SL[kx] * 0.999 < C[kx]: st = SL[kx] * 0.999
    if pos > 0: pnl += pos * (C[kx] - e)
    return pnl, kx, risk
def run(X, cost, fin, sk, xk, uponly=False):
    C, t = X["C"], X["t"]; out = []; busy = -1
    for a, b, RH, RL in X["rg"]:
        w = RH - RL; mid = (RH + RL) / 2; n = 0
        for k in range(max(a, 8), b + 1):
            if not X["e1"][k] or k <= busy or n >= 2 or not (C[k] > RH and C[k - 4] <= RH) or (uponly and not X["up"][k]): continue
            e = C[k]; stop = (RH - 0.1 * w) if sk == 1 else mid if sk == 2 else (e - 0.3 * w); r = one(X, k, e, w, stop, xk)
            if r is None: continue
            pnl, kx, risk = r; days = (t[kx] - t[k]).total_seconds() / 86400; net = pnl / e - 2 * cost - fin * days; busy = kx; n += 1
            out.append(dict(t=t[k], tx=t[kx], k=k, e=e, stop=stop, w=w, RH=RH, RL=RL, pct=net * 100, R=net * e / risk, days=days, up=bool(X["up"][k]), ext=(e - RH) / w))
    return out
def summ(T):
    if not len(T): return "0 trades"
    cum = T.sort_values("t").R.cumsum(); dd = (cum - cum.cummax()).min(); m = T.groupby(T.t.dt.to_period("M")).R.sum()
    return f"{len(T):4d} trades | won {(T.R > 0).mean():.0%} | {T.R.mean():+.2f}R ({T.pct.mean():+.2f}% of position) | total {T.R.sum():+6.1f}R | worst fall {dd:+5.1f}R | 2020-23 {T[T.t < '2024'].R.mean():+.2f} ({(T.t < '2024').sum()}) 2024-26 {T[T.t >= '2024'].R.mean():+.2f} ({(T.t >= '2024').sum()}) | months up {(m > 0).mean():.0%} | hold {T.days.median():.1f}d"
def cst(n, SET): return GOLD if n == "XAUUSD" else COST[SET[n]]
def allm(P, SET, **kw): return pd.DataFrame([dict(r, mkt=n, grp=SET[n]) for n in P for r in run(P[n], *cst(n, SET), **kw)])
def control(P, SET, T, xk, n=200, seed=11):
    rng = np.random.default_rng(seed); out = []
    for _ in range(n):
        rs = []
        for r in T.itertuples():
            X = P[r.mkt]; k = int(rng.integers(3000, X["N"] - 3000)); e = X["C"][k]; o = one(X, k, e, r.w / r.e * e, e - (r.e - r.stop) / r.e * e, xk)
            if o is None: continue
            c, f = cst(r.mkt, SET); days = (X["t"][o[1]] - X["t"][k]).total_seconds() / 86400; rs.append((o[0] / e - 2 * c - f * days) * e / o[2])
        out.append(np.mean(rs))
    return np.array(out)
if __name__ == "__main__":
    mode = sys.argv[1]; SET = M if mode == "build" else JUDGE; P = {}
    for n in SET: P[n] = prep(n); print(f"{n}: {len(P[n]['rg'])} ranges", flush=True)
    if mode == "build":
        for sk in (1, 2, 3):
            for xk in (2, 3):
                T = allm(P, SET, sk=sk, xk=xk); print(f"stop S{sk} exit X{xk}: {summ(T)}\n      " + " ; ".join(f"{g} {x.R.mean():+.2f}R ({len(x)})" for g, x in T.groupby("grp")) + f" | entry on average {T.ext.mean():+.2f} of the range beyond the top")
                U = T[T.up]; print(f"      in a daily uptrend only: {summ(U)}")
    else:
        sk, xk, uo = FROZEN; T = allm(P, SET, sk=sk, xk=xk, uponly=uo); T.to_csv("runs/research/maps/range_break_fast_judged.csv", index=False)
        print(f"\nJUDGED, frozen fast rule S{sk} X{xk}{' uptrend only' if uo else ''}:\n  ALL    {summ(T)}")
        for g, x in T.groupby("grp"): print(f"  {g:6s} {summ(x)}")
        for g, x in T.groupby("mkt"): print(f"     {g:10s} {len(x):3d} trades {x.R.mean():+.2f}R, won {(x.R > 0).mean():.0%}, total {x.R.sum():+.1f}R")
        print("  by year: " + ", ".join(f"{y} {x.R.sum():+.1f}R ({len(x)})" for y, x in T.groupby(T.t.dt.year)))
        for g, x in T.groupby("grp"): c = control(P, SET, x, xk); print(f"  control {g}: random buys at any time {c.mean():+.2f}R; the real {x.R.mean():+.2f}R beats {(c < x.R.mean()).mean():.0%} of them")
        print("\nEXAMPLES:"); ex = T.sort_values("t"); ix = [0, len(ex) // 4, len(ex) // 2, 3 * len(ex) // 4, len(ex) - 2, len(ex) - 1]
        for r in ex.iloc[ix].itertuples(): print(f"  {r.mkt} range {r.RL:.6g}-{r.RH:.6g}; hourly close above it {r.t:%d %b %Y %H:%M}, BUY {r.e:.6g}, stop {r.stop:.6g}; out {r.tx:%d %b %Y %H:%M} after {r.days:.1f} days: {r.pct:+.1f}% ({r.R:+.2f}R)")
