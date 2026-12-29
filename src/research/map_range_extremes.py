"""Doc 507 - MAP, not a rule (method of doc 503b). What price does at the extremes of an ESTABLISHED range, against the middle.
Ranges are the structure scanner's (src/structure_scanner.py, definition in doc 506), found walking forward on 4-hour bars, so every event uses only what
was known at the time. Markets: BTC, ETH (Binance), US Tech 100, US 500, gold, US crude (Dukascopy), 2020 - late 2026.
EVENTS, each side (top of range -> the trade would be a SELL toward the middle; bottom -> a BUY):
  EXTREME   first 4h close into the outer fifth of the range, coming from the middle. Price = that close.
  EDGE      first bar to touch the edge itself. Price = the edge (a resting order there).
  DEVIATION first 4h close BEYOND the edge. Price = that close (fading it straight away).
  SWEEP     a bar that trades beyond the edge and closes back inside (the same bar). Price = that close.
  RECLAIM   after a close beyond the edge, the first close back inside. Price = that close.
  MIDDLE    control: a close crossing the midpoint; direction = the way it is travelling.
MEASURED from the event price, in units of the range's height, signed toward the middle (MIDDLE: in the direction of travel):
  move after 6 / 12 / 24 / 48 bars (1, 2, 4, 8 days); WIN = price moves 0.3 of the range our way before 0.3 against (a coin gives 50%);
  FAR = reaches the opposite edge before going 0.3 against; HEAT = on the wins, the median worst move against before it worked.
SPLITS: times that edge had already held; range age; width; how price arrived (spike = more than 0.35 of the range in the previous day); and whether the
trade agrees with the daily trend (EMA 50 against EMA 200). One event of each kind per side per two days. No stops, targets or costs: this is the picture."""
import sys, numpy as np, pandas as pd, warnings; warnings.filterwarnings("ignore")
sys.path.insert(0, "src"); import structure_scanner as S
rows = []; EX = []
for name in S.MARKETS:
    d4, dd, src = S.load(name); d4 = d4[d4.index >= "2019-09-01"]; cl, cur, X = S.walk(d4); H, L, C, A = X["H"], X["L"], X["C"], X["A"]; t = d4.index; N = len(C)
    e50 = dd.close.ewm(span=50, adjust=False).mean(); e200 = dd.close.ewm(span=200, adjust=False).mean(); up = (e50 > e200).shift(1).reindex(t.normalize(), method="ffill").fillna(False).values
    print(f"{name}: {len(cl)} ranges, {src}, {t[0]:%Y-%m-%d} to {t[-1]:%Y-%m-%d}", flush=True)
    for r in cl + ([cur] if cur else []):
        RH, RL = r["RH"], r["RL"]; w = RH - RL; mid = (RH + RL) / 2; end = r.get("end", N - 1); last = {}; beyond = {1: False, -1: False}
        for j in range(r["det"] + 1, end + 1):
            ev = []
            for side, edge in ((1, RH), (-1, RL)):              # side 1 = top of the range
                pos = (C[j] - RL) / w; pp = (C[j - 1] - RL) / w; out = (C[j] > RH) if side == 1 else (C[j] < RL); outp = (C[j - 1] > RH) if side == 1 else (C[j - 1] < RL)
                wick = (H[j] > RH) if side == 1 else (L[j] < RL); wickp = (H[j - 1] >= RH) if side == 1 else (L[j - 1] <= RL); touch = (H[j] >= RH) if side == 1 else (L[j] <= RL)
                inext = (pos >= 0.8) if side == 1 else (pos <= 0.2); inextp = (pp >= 0.8) if side == 1 else (pp <= 0.2)
                if inext and not inextp and not out: ev.append(("EXTREME", side, C[j]))
                if touch and not wickp: ev.append(("EDGE", side, edge))
                if out and not outp: ev.append(("DEVIATION", side, C[j]))
                if wick and not out and not outp: ev.append(("SWEEP", side, C[j]))
                if outp and not out: ev.append(("RECLAIM", side, C[j]))
            if (C[j] - mid) * (C[j - 1] - mid) < 0: ev.append(("MIDDLE", -1 if C[j] > mid else 1, C[j]))     # travelling up -> 'direction' up = side -1 convention (buy)
            for kind, side, px in ev:
                if j - last.get((kind, side), -99) < 12 or j + 49 >= N: continue
                last[(kind, side)] = j; sd = -side                                                               # trade direction: sell at the top, buy at the bottom
                f = {m: sd * (C[j + m] - px) / w for m in (6, 12, 24, 48)}; win = far = None; heat = 0.0; faredge = RL if side == 1 else RH
                for k in range(j + 1, min(j + 121, N)):
                    adv = (sd * (L[k] - px) if sd == 1 else sd * (H[k] - px)) / w; fav = (sd * (H[k] - px) if sd == 1 else sd * (L[k] - px)) / w
                    if adv <= -0.3:
                        if win is None: win = False
                        if far is None: far = False
                    if win is None:
                        heat = min(heat, adv)
                        if fav >= 0.3: win = True
                    if far is None and ((L[k] <= faredge) if sd == -1 else (H[k] >= faredge)): far = True
                    if win is not None and far is not None: break
                z = 0.2 * w; held = int(((H[X["shi"]] >= RH - z) & (X["shi"] >= r["s0"]) & (X["shi"] + S.PIV <= j)).sum()) if side == 1 else int(((L[X["sli"]] <= RL + z) & (X["sli"] >= r["s0"]) & (X["sli"] + S.PIV <= j)).sum())
                rows.append(dict(mkt=name, grp="crypto" if name in ("BTC", "ETH") else "index" if "US " in name and name != "US crude" else "gold/oil", t=t[j], kind=kind, side=side, px=px, w=w / px, f6=f[6], f12=f[12], f24=f[24], f48=f[48],
                                 win=bool(win) if win is not None else np.nan, far=bool(far) if far is not None else False, heat=heat, held=held, age=j - r["s0"], watr=w / A[j], spike=abs(C[j] - C[j - 6]) / w > 0.35,
                                 with_trend=(sd == 1) == bool(up[j]), RH=RH, RL=RL, s0=t[r["s0"]], det=t[r["det"]]))
T = pd.DataFrame(rows); T.to_csv("runs/research/maps/range_extremes.csv", index=False)
def ln(g):
    if len(g) < 25: return f"{len(g):5d}  (too few)"
    return f"{len(g):5d} | 1d {g.f6.mean():+.3f} | 2d {g.f12.mean():+.3f} | 4d {g.f24.mean():+.3f} | 8d {g.f48.mean():+.3f} | WIN {g.win.mean():.0%} | FAR {g.far.mean():.0%} | heat {g[g.win == True].heat.median():+.2f}"
print(f"\nevents {len(T)}; average range height {T.w.mean() * 100:.1f}% of price (crypto {T[T.grp == 'crypto'].w.mean() * 100:.1f}%, index {T[T.grp == 'index'].w.mean() * 100:.1f}%, gold/oil {T[T.grp == 'gold/oil'].w.mean() * 100:.1f}%)")
print("moves in units of the range's height, toward the middle. WIN = 0.3 of the range our way before 0.3 against (coin = 50%).\n")
K = ("MIDDLE", "EXTREME", "EDGE", "DEVIATION", "SWEEP", "RECLAIM")
for k in K: print(f"{k:10s} all     {ln(T[T.kind == k])}")
for grp in ("crypto", "index", "gold/oil"):
    print(); [print(f"{k:10s} {grp:8s}{ln(T[(T.kind == k) & (T.grp == grp)])}") for k in K]
print(); [print(f"{k:10s} 2020-23 {ln(T[(T.kind == k) & (T.t < '2024')])}\n{'':10s} 2024-26 {ln(T[(T.kind == k) & (T.t >= '2024')])}") for k in K]
print("\nby side (top = sell, bottom = buy):"); [print(f"{k:10s} {'top   ' if s == 1 else 'bottom'}  {ln(T[(T.kind == k) & (T.side == s)])}") for k in K[1:] for s in (1, -1)]
for k in ("EXTREME", "EDGE", "SWEEP", "RECLAIM", "DEVIATION"):
    g = T[T.kind == k]; print(f"\n== {k}: where is it concentrated?")
    for lab, m in (("edge held 2 times", g.held <= 2), ("edge held 3", g.held == 3), ("edge held 4+", g.held >= 4), ("range under 10 days old", g.age < 60), ("10-25 days", (g.age >= 60) & (g.age < 150)), ("over 25 days", g.age >= 150),
                   ("narrow (under 6 ATR)", g.watr < 6), ("6-10 ATR", (g.watr >= 6) & (g.watr < 10)), ("wide (over 10 ATR)", g.watr >= 10), ("arrived on a spike", g.spike), ("arrived slowly", ~g.spike), ("with the daily trend", g.with_trend), ("against the daily trend", ~g.with_trend)):
        print(f"  {lab:24s} {ln(g[m])}")
    print("  by market: " + ", ".join(f"{m} {x.win.mean():.0%} ({len(x)})" for m, x in g.groupby("mkt")))
print("\nEXAMPLES (BTC, the five longest ranges): each event, and what followed")
b = T[T.mkt == "BTC"]; top5 = b.groupby(["s0", "RL", "RH"]).age.max().sort_values(ascending=False).head(5)
for (s0, RL, RH), _ in top5.items():
    g = b[(b.s0 == s0) & (b.RL == RL) & (b.kind != "MIDDLE")].sort_values("t"); print(f" range {RL:,.0f} - {RH:,.0f}, from {s0:%d %b %Y}, found {g.det.iloc[0]:%d %b %Y}")
    for r in g.itertuples(): print(f"   {r.t:%d %b %Y %H:%M} {r.kind:9s} at the {'top' if r.side == 1 else 'bottom'} {r.px:>9,.0f}: 2 days later {r.f12 * r.w * 100:+5.1f}% our way, 8 days {r.f48 * r.w * 100:+5.1f}%; {'WON' if r.win == True else 'LOST' if r.win == False else 'open'}{', reached the far edge' if r.far else ''}; worst against first {r.heat * r.w * 100:+.1f}%")
