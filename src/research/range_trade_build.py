"""Doc 508 - the range-extreme trade, BUILT from the map (docs 503b, 507, 507a), then judged once on markets never looked at.
ENTRY (from the map, fixed): an established range (scanner v2). At the edge the daily trend supports (EMA 50 above EMA 200 -> buy the bottom; below -> sell
the top), with that edge held three times or fewer: a 4-hour bar that trades beyond the edge and closes back inside (sweep), or the first close back inside
after a close beyond (reclaim). Enter at that close. One position per market. One entry per side per two days.
BUILD (six mapped markets only: BTC ETH US Tech 100 US 500 gold US crude): choose the stop and the exit from this grid, nothing else:
  stop    A = just beyond the furthest point of the excursion (+0.05 of the range)   B = 0.15 of the range beyond it   C = a fixed 0.3 of the range from entry
  exit    1 = all out at the middle   2 = all out at the far edge   3 = half at the middle then stop to entry, rest at the far edge
  20-day time limit. Skip if the stop would be more than half the range away.
COSTS each side: crypto 0.14% (Revolut X taker + slip); indices and gold 0.01%; silver and oil 0.03%; plus 0.018% of position a day outside crypto.
JUDGE (one run, rule frozen in FROZEN below before it): SOL XRP BNB DOGE ADA LINK; Germany 40, FTSE, Wall Street, Russell 2000; silver, Brent.
Usage: python src/research/range_trade_build.py build | judge"""
import sys, glob, numpy as np, pandas as pd, warnings; warnings.filterwarnings("ignore")
sys.path.insert(0, "src"); import structure_scanner as S
COST = {"crypto": (0.0014, 0.0), "index": (0.0001, 0.00018), "gold": (0.0001, 0.00018), "soft": (0.0003, 0.00018)}
BUILD = {"BTC": "crypto", "ETH": "crypto", "US Tech 100": "index", "US 500": "index", "Gold": "gold", "US crude": "soft"}
JUDGE = {"SOLUSDT": "crypto", "XRPUSDT": "crypto", "BNBUSDT": "crypto", "DOGEUSDT": "crypto", "ADAUSDT": "crypto", "LINKUSDT": "crypto",
         "DEUIDXEUR": "index", "GBRIDXGBP": "index", "USA30IDXUSD": "index", "USSC2000IDXUSD": "index", "XAGUSD": "soft", "BRENTCMDUSD": "soft"}
FROZEN = ("C", 3)        # frozen 29 Dec 2026 after the build (runs/research/maps/range_trade_build.txt): stop a fixed 0.3 of the range from entry; half out at the middle then stop to entry, rest at the far edge. Build: 98 trades, 51% won, +0.15R, both periods positive. Tight stops just beyond the sweep (A) lost.
def load_any(name):
    if name in S.MARKETS: a, b, _ = S.load(name); return a[a.index >= "2019-09-01"], b
    if name.endswith("USDT"):
        b = pd.read_csv(f"data_binance/{name}_5m.csv.gz"); b.index = pd.to_datetime(b.t.round().astype("int64"), unit="ms", utc=True); b = b[~b.index.duplicated()].sort_index()
        b = b.rename(columns={"o": "open", "h": "high", "l": "low", "c": "close", "v": "vol"})[["open", "high", "low", "close", "vol"]]; return b.resample("4h").agg(S.AGG).dropna(), b.resample("1D").agg(S.AGG).dropna()
    return S.dukas(name)
def entries(name):
    d4, dd = load_any(name); cl, cur, X = S.walk(d4); H, L, C, O = X["H"], X["L"], X["C"], d4.open.values; t = d4.index; N = len(C)
    up = (dd.close.ewm(span=50, adjust=False).mean() > dd.close.ewm(span=200, adjust=False).mean()).shift(1).reindex(t.normalize(), method="ffill").fillna(False).values; out = []
    for r in cl + ([cur] if cur else []):
        RH, RL = r["RH"], r["RL"]; w = RH - RL; end = r.get("end", N - 1); last = {}
        for j in range(r["det"] + 1, end + 1):
            for side in (1, -1):
                if (side == 1) == bool(up[j]): continue                                             # top is sold only in a downtrend, bottom bought only in an uptrend
                o_ = (C[j] > RH) if side == 1 else (C[j] < RL); op = (C[j - 1] > RH) if side == 1 else (C[j - 1] < RL); wick = (H[j] > RH) if side == 1 else (L[j] < RL)
                kind = "SWEEP" if (wick and not o_ and not op) else "RECLAIM" if (op and not o_) else None
                if not kind or j - last.get(side, -99) < 12: continue
                z = 0.2 * w; held = int(((H[X["shi"]] >= RH - z) & (X["shi"] >= r["s0"]) & (X["shi"] + S.PIV <= j)).sum()) if side == 1 else int(((L[X["sli"]] <= RL + z) & (X["sli"] >= r["s0"]) & (X["sli"] + S.PIV <= j)).sum())
                if held > 3: continue
                last[side] = j; ext = H[max(j - 12, r["det"]):j + 1].max() if side == 1 else L[max(j - 12, r["det"]):j + 1].min()
                out.append(dict(j=j, sd=-side, kind=kind, e=C[j], ext=ext, RH=RH, RL=RL, w=w))
    return out, dict(H=H, L=L, C=C, O=O, t=t, N=N)
def sim(en, X, stopk, exitk, cost, fin):
    H, L, C, O, t, N = X["H"], X["L"], X["C"], X["O"], X["t"], X["N"]; res = []; busy = -1
    for q in en:
        j, sd, e, w = q["j"], q["sd"], q["e"], q["w"]
        if j <= busy or j + 2 >= N: continue
        stop = (q["ext"] - sd * 0.05 * w) if stopk == "A" else (q["ext"] - sd * 0.15 * w) if stopk == "B" else (e - sd * 0.3 * w); risk = (e - stop) * sd
        if risk <= 0 or risk > 0.5 * w: continue
        mid = (q["RH"] + q["RL"]) / 2; far = q["RL"] if sd == -1 else q["RH"]
        if (mid - e) * sd <= 0: continue
        pos = 1.0; pnl = 0.0; st = stop; half = False; kx = j
        for kx in range(j + 1, min(j + 121, N)):
            lo, hi, op = L[kx], H[kx], O[kx]
            hit_stop = (lo <= st) if sd == 1 else (hi >= st)
            if hit_stop: px = (min(st, op) if sd == 1 else max(st, op)); pnl += pos * sd * (px - e); pos = 0; break
            tm = (hi >= mid) if sd == 1 else (lo <= mid); tf = (hi >= far) if sd == 1 else (lo <= far)
            if exitk == 1 and tm: pnl += pos * sd * (mid - e); pos = 0; break
            if exitk == 2 and tf: pnl += pos * sd * (far - e); pos = 0; break
            if exitk == 3:
                if not half and tm: pnl += 0.5 * sd * (mid - e); pos = 0.5; half = True; st = e
                if half and tf: pnl += pos * sd * (far - e); pos = 0; break
        if pos > 0: pnl += pos * sd * (C[kx] - e)
        days = (t[kx] - t[j]).total_seconds() / 86400; net = pnl / e - 2 * cost - fin * days; busy = kx
        res.append(dict(t=t[j], tx=t[kx], sd=sd, kind=q["kind"], e=e, stop=stop, mid=mid, far=far, pct=net * 100, R=net * e / risk, days=days))
    return res
def summ(T):
    if not len(T): return "0 trades"
    m = T.groupby(T.t.dt.to_period("M")).R.sum(); cum = T.sort_values("t").R.cumsum(); dd = (cum - cum.cummax()).min()
    return f"{len(T):4d} trades | won {(T.R > 0).mean():.0%} | {T.R.mean():+.2f}R ({T.pct.mean():+.2f}% of position) | total {T.R.sum():+.1f}R | worst fall {dd:+.1f}R | 2020-23 {T[T.t < '2024'].R.mean():+.2f} ({(T.t < '2024').sum()}) 2024-26 {T[T.t >= '2024'].R.mean():+.2f} ({(T.t >= '2024').sum()}) | hold {T.days.median():.1f}d"
if __name__ == "__main__":
    mode = sys.argv[1]; SET = BUILD if mode == "build" else JUDGE; E = {}
    for n in SET:
        try: E[n] = entries(n); print(f"{n}: {len(E[n][0])} set-ups", flush=True)
        except Exception as ex: print(n, "no data", str(ex)[:80])
    if mode == "build":
        for sk in "ABC":
            for ek in (1, 2, 3):
                T = pd.DataFrame([dict(r, mkt=n, grp=SET[n]) for n in E for r in sim(E[n][0], E[n][1], sk, ek, *COST[SET[n]])]); print(f"stop {sk} exit {ek}: {summ(T)}")
                print("    " + " ; ".join(f"{g} {x.R.mean():+.2f}R ({len(x)})" for g, x in T.groupby("grp")))
    else:
        sk, ek = FROZEN; T = pd.DataFrame([dict(r, mkt=n, grp=SET[n]) for n in E for r in sim(E[n][0], E[n][1], sk, ek, *COST[SET[n]])]); T.to_csv("runs/research/maps/range_trade_judged.csv", index=False)
        print(f"\nJUDGED RUN, frozen rule stop {sk} exit {ek}, unseen markets:\n  ALL      {summ(T)}")
        for g, x in T.groupby("grp"): print(f"  {g:8s} {summ(x)}")
        for g, x in T.groupby("mkt"): print(f"    {g:15s} {summ(x)}")
        print("  by year: " + ", ".join(f"{y} {x.R.sum():+.1f}R ({len(x)})" for y, x in T.groupby(T.t.dt.year)))
        print("  buys " + summ(T[T.sd == 1])); print("  sells " + summ(T[T.sd == -1])); print("  sweep " + summ(T[T.kind == 'SWEEP'])); print("  reclaim " + summ(T[T.kind == 'RECLAIM']))
        print("\nEXAMPLES (first, middle and last two trades):"); ex = T.sort_values("t"); ix = [0, 1, len(ex) // 2, len(ex) // 2 + 1, len(ex) - 2, len(ex) - 1]
        for r in ex.iloc[ix].itertuples(): print(f"  {r.mkt} {r.t:%d %b %Y %H:%M} {'BUY ' if r.sd == 1 else 'SELL'} {r.e:.6g} ({r.kind.lower()}), stop {r.stop:.6g}, middle {r.mid:.6g}, far edge {r.far:.6g}; out {r.tx:%d %b %H:%M} after {r.days:.1f} days: {r.pct:+.2f}% ({r.R:+.2f}R)")
