"""Doc 511 - MAP (no rule): what happens after a CONFIRMED range break or loss of a range low.
DK 29 Dec 08:29 Barbados: "Most confirmations that traders talk about are confirmed range breaks or losses of range lows".
Ranges: structure scanner v2 on 4-hour bars. CONFIRMED BREAK as the scanner defines it: three 4-hour closes in a row beyond the edge by more than a tenth of
the range's height, or one close beyond by more than a third. Event = that confirming close; direction = the way it broke (up = buy, loss of the low = sell).
18 markets, 2020 - late 2026: BTC ETH SOL XRP BNB DOGE ADA LINK; US Tech 100, US 500, Wall Street, Russell, Germany 40, FTSE; gold, silver, US crude, Brent.
MEASURED from the confirming close, in units of the range's height, signed in the direction of the break:
  move after 1 / 2 / 4 / 8 / 16 days; WIN = 0.3 of the range further before 0.3 back (coin = 50%); FULL = a whole range-height further (the textbook target)
  before price is back at the middle of the old range; FAIL = back at the old middle first; RETEST = price comes back to the broken edge within 5 days, and
  whether the edge then HOLDS (goes on to 0.3 beyond the edge before closing back inside by 0.1).
SPLITS: up-breaks against lost lows; with / against the daily trend (EMA 50 v EMA 200); range age; width; times the broken edge had held; how far the
confirming close already is beyond the edge (late or early); market group; period. No stops, targets or costs."""
import sys, numpy as np, pandas as pd, warnings; warnings.filterwarnings("ignore")
sys.path.insert(0, "src"); sys.path.insert(0, "src/research"); import structure_scanner as S
sys.argv = ["x", "none"]; import range_trade_build as B
MK = {**{k: v for k, v in B.BUILD.items()}, **B.JUDGE}; GRP = lambda n: "crypto" if MK[n] == "crypto" else "index" if MK[n] == "index" else "metals/oil"; rows = []
for name in MK:
    d4, dd = B.load_any(name); d4 = d4[d4.index >= "2019-09-01"]; cl, cur, X = S.walk(d4); H, L, C = X["H"], X["L"], X["C"]; t = d4.index; N = len(C)
    up = (dd.close.ewm(span=50, adjust=False).mean() > dd.close.ewm(span=200, adjust=False).mean()).shift(1).reindex(t.normalize(), method="ffill").fillna(False).values
    for r in cl:
        j = r["end"]; sd = r["exit"]; RH, RL = r["RH"], r["RL"]; w = RH - RL; mid = (RH + RL) / 2; edge = RH if sd == 1 else RL; px = C[j]
        if j + 97 >= N: continue
        f = {m: sd * (C[j + m] - px) / w for m in (6, 12, 24, 48, 96)}; win = full = None; rt = None; hold = None
        for k in range(j + 1, min(j + 241, N)):
            fav = sd * ((H[k] if sd == 1 else L[k]) - px) / w; adv = sd * ((L[k] if sd == 1 else H[k]) - px) / w
            if win is None:
                if adv <= -0.3: win = False
                elif fav >= 0.3: win = True
            if full is None:
                if (L[k] <= mid) if sd == 1 else (H[k] >= mid): full = False
                elif fav >= 1.0: full = True
            if rt is None and k <= j + 30 and ((L[k] <= edge) if sd == 1 else (H[k] >= edge)): rt = k
            if rt is not None and hold is None and k >= rt:
                if sd * (C[k] - edge) < -0.1 * w: hold = False
                elif sd * ((H[k] if sd == 1 else L[k]) - edge) >= 0.3 * w: hold = True
            if win is not None and full is not None and (rt is None and k > j + 30 or hold is not None): break
        z = 0.2 * w; held = r["top"] if sd == 1 else r["bot"]
        rows.append(dict(mkt=name, grp=GRP(name), t=t[j], sd=sd, w=w / px, f6=f[6], f12=f[12], f24=f[24], f48=f[48], f96=f[96], win=win, full=bool(full) if full is not None else False, fail=(full is False),
                         retest=rt is not None, hold=hold, age=j - r["s0"], watr=w / X["A"][j], held=held, ext=sd * (px - edge) / w, with_trend=(sd == 1) == bool(up[j]), RH=RH, RL=RL, px=px))
T = pd.DataFrame(rows); T.to_csv("runs/research/maps/range_breaks.csv", index=False)
def ln(g):
    if len(g) < 20: return f"{len(g):4d} (too few)"
    rt = g[g.retest]; return f"{len(g):4d} | 1d {g.f6.mean():+.2f} 2d {g.f12.mean():+.2f} 4d {g.f24.mean():+.2f} 8d {g.f48.mean():+.2f} 16d {g.f96.mean():+.2f} | WIN {g.win.mean():.0%} | FULL {g.full.mean():.0%} FAIL {g.fail.mean():.0%} | retest {g.retest.mean():.0%}, edge holds {rt.hold.mean():.0%}"
print(f"confirmed breaks {len(T)}; average range height {T.w.mean() * 100:.1f}% of price; the confirming close is on average {T.ext.mean():.2f} of the range beyond the edge\n")
print(f"all                      {ln(T)}"); print(f"broke UP (buy)           {ln(T[T.sd == 1])}"); print(f"LOST THE LOW (sell)      {ln(T[T.sd == -1])}")
print(f"with the daily trend     {ln(T[T.with_trend])}"); print(f"against the daily trend  {ln(T[~T.with_trend])}")
for a, b, lab in ((1, True, "up-break in an uptrend    "), (1, False, "up-break in a downtrend   "), (-1, True, "lost low in a downtrend   "), (-1, False, "lost low in an uptrend    ")): print(f"{lab}{ln(T[(T.sd == a) & (T.with_trend == b)])}")
for g in ("crypto", "index", "metals/oil"):
    x = T[T.grp == g]; print(f"\n{g:10s} all            {ln(x)}\n{'':10s} with trend     {ln(x[x.with_trend])}\n{'':10s} against trend  {ln(x[~x.with_trend])}\n{'':10s} up-breaks      {ln(x[x.sd == 1])}\n{'':10s} lost lows      {ln(x[x.sd == -1])}")
print(); [print(f"{lab:24s} {ln(T[m])}") for lab, m in (("2020-23", T.t < "2024"), ("2024-26", T.t >= "2024"), ("range under 15 days", T.age < 90), ("15-30 days", (T.age >= 90) & (T.age < 180)), ("over 30 days", T.age >= 180),
    ("narrow (under 6 ATR)", T.watr < 6), ("6-10 ATR", (T.watr >= 6) & (T.watr < 10)), ("wide (over 10 ATR)", T.watr >= 10), ("edge had held 2-3 times", T.held <= 3), ("held 4-6", (T.held >= 4) & (T.held <= 6)), ("held 7+", T.held >= 7),
    ("confirmed early (<0.25 beyond)", T.ext < 0.25), ("confirmed late (>0.4 beyond)", T.ext > 0.4))]
w = T[T.with_trend]; print("\nwith the trend, by period and group: " + " ; ".join(f"{g} {'20-23' if e else '24-26'} WIN {x.win.mean():.0%} ({len(x)})" for (g, e), x in w.groupby(["grp", w.t < "2024"])))
print("with the trend, by market (WIN, n): " + ", ".join(f"{m} {x.win.mean():.0%} ({len(x)})" for m, x in w.groupby("mkt")))
rt = T[T.retest & T.with_trend]; print(f"\nRETEST of the broken edge, with the trend: happens in {T[T.with_trend].retest.mean():.0%} of breaks; the edge then holds {rt.hold.mean():.0%} of the time ({len(rt)}); against the trend holds {T[T.retest & ~T.with_trend].hold.mean():.0%}")
print("\nEXAMPLES (BTC, last 8 confirmed breaks):")
for r in T[T.mkt == "BTC"].tail(8).itertuples(): print(f"  {r.t:%d %b %Y}: range {r.RL:,.0f}-{r.RH:,.0f} {'BROKE UP' if r.sd == 1 else 'LOST THE LOW'} at {r.px:,.0f} ({'with' if r.with_trend else 'against'} the daily trend): 2 days {r.f12 * r.w * 100:+.1f}%, 8 days {r.f48 * r.w * 100:+.1f}%, 16 days {r.f96 * r.w * 100:+.1f}% in the break's direction; {'reached a full range-height' if r.full else 'back to the old middle first' if r.fail else 'neither'}; {'retested' if r.retest else 'no retest'}")
