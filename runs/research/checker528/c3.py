"""Checks 2 (backtest context), 3 (loss limit) and 4 (risk, day stop) from the live-faithful backtest trade list + the live trades."""
import pandas as pd, numpy as np, math
rng = np.random.default_rng(528); POT, ACC, FLOOR_ACC, PX = 401.70, 395.38, 292.83, 27900.0
t = pd.read_csv("bt_faithful_v0.csv", parse_dates=["t"]); t["day"] = t.t.dt.tz_convert("America/New_York").dt.date; t["y"] = t.t.dt.year
L = pd.read_csv("/home/claude/qlab/runs/ig_live/score_trades.csv"); lp = L.pts.values; LM = lp.mean()
print("BACKTEST by year: ", {int(y): (len(g), round(g.pts.mean(), 2), round(g.pts.std(), 1), round(g.sd.mean(), 1)) for y, g in t.groupby("y")}, "(n, pts/trade, sd of pts, mean stop distance)")
r33 = t.pts.rolling(33).mean().dropna(); r24 = t[t.y >= 2024].pts.rolling(33).mean().dropna()
print(f"(2) rolling 33-trade mean >= {LM:+.2f}: all 2020-26 {np.mean(r33 >= LM):.1%} of windows; 2024-26 {np.mean(r24 >= LM):.1%}; 2020-25 mean of windows {r33.mean():+.2f}, sd {r33.std():.1f}")
# what happens AFTER a 33-trade window as good as live? next 100 trades
idx = np.flatnonzero((t.pts.rolling(33).mean() >= LM).values); nxt = [t.pts.values[i + 1:i + 101].mean() for i in idx if i + 101 <= len(t)]
print(f"    after such a window, the NEXT 100 trades averaged {np.mean(nxt):+.2f} pts/trade (median {np.median(nxt):+.2f}; n windows {len(nxt)}, overlapping) -> a hot 33 says nothing about the next 100")
d15 = t[(t.t >= "2026-12-15") & (t.t < "2026-12-25")]; print(f"    backtest on Dukascopy 15-24 Dec 2026: n {len(d15)}, pts {d15.pts.sum():+.1f} ({d15.pts.mean() if len(d15) else float('nan'):+.2f}/trade); live 15-24 Dec: n {int((L.opened < '2026-12-25').sum())}, {L.pts[L.opened < '2026-12-25'].sum():+.1f}")
dec = t[(t.t >= "2026-08-01")]; print("    hold-out by month:", {k: (len(g), round(g.pts.sum())) for k, g in dec.groupby(dec.t.dt.strftime("%Y-%m"))})
# (3) worst single loss / stop distance
R = t[t.y >= 2025]
print(f"\n(3) stop distance max(45, 1.5 ATR), points: live 33 trades mean 59.8 max 106.5 | backtest 2025-26: median {R.sd.median():.0f}, 95th {R.sd.quantile(.95):.0f}, 99th {R.sd.quantile(.99):.0f}, max {R.sd.max():.0f} | all years max {t.sd.max():.0f}")
print(f"    worst trade, points: live {lp.min():.1f} | backtest 2025-26 {R.pts.min():.1f} (5 worst {R.pts.nsmallest(5).round(0).tolist()}) | all years {t.pts.min():.1f}; trades losing more than their stop distance + 10 (gaps): {int((t.pts < -(t.sd + 10)).sum())} of {len(t)}")
for st in (0.01, 0.02):
    lim = 0.02 * POT / st
    print(f"    at {st:.2f}/pt: typical loss (live avg loser 42.9) {42.9*st:.2f}; live worst {-lp.min()*st:.2f}; backtest 2025-26 worst {-R.pts.min()*st:.2f}; all-years worst {-t.pts.min()*st:.2f} | 2% of pot = {0.02*POT:.2f} = {lim:.0f} pts: stop distance over that on {np.mean(R.sd > lim):.2%} of 2025-26 trades, {np.mean(t.sd > lim):.2%} of all; LOSS over that on {int((R.pts < -lim).sum())} of {len(R)} (2025-26), {int((t.pts < -lim).sum())} of {len(t)} (all)")
# (4) day stop
dd = t.groupby("day").agg(n=("pts", "size"), pts=("pts", "sum"), nl=("pts", lambda v: (v < 0).sum())); dR = dd[pd.to_datetime(dd.index.astype(str)) >= "2025-01-01"]
ld = L.groupby(L.opened.str[:10]).pts.agg(["size", "sum"])
print(f"\n(4) trades a day: live max {ld['size'].max()}, worst live day {ld['sum'].min():+.1f} pts = {ld['sum'].min()*0.01:+.2f} / {ld['sum'].min()*0.02:+.2f} at 1 / 2 lots")
print(f"    backtest: max trades a day {dd.n.max()} (2025-26: {dR.n.max()}), 95th pct {dd.n.quantile(.95):.0f}; max losers in a day {dd.nl.max()}; worst day all years {dd.pts.min():+.0f} pts, 2025-26 {dR.pts.min():+.0f} pts (5 worst {dR.pts.nsmallest(5).round(0).tolist()})")
for st in (0.01, 0.02):
    g = dR.pts * st; ga = dd.pts * st
    print(f"    at {st:.2f}/pt: worst day 2025-26 {g.min():+.2f} ({g.min()/POT:+.2%} of pot); all years {ga.min():+.2f}; days <= -2% of pot: {int((g <= -0.02*POT).sum())} of {len(g)} (2025-26); days <= -4% ({0.04*POT:.1f}): {int((g <= -0.04*POT).sum())}")
# (3) loss limit: from +5.69 the book stops at closed result <= -15 -> must lose 20.69
GIVE = 5.69 + 15
print(f"\n(3) LOSS LIMIT: live_lost() = sum of CLOSED score entries in book_eq.json log since the start = +5.69 today; limit -15 -> give-back from today {GIVE:.2f} + the overshoot of the last trade")
cum = t.pts.cumsum().values; ddp = cum - np.maximum.accumulate(cum); print(f"    backtest worst peak-to-trough: {ddp.min():.0f} pts all years = {ddp.min()*0.01:.1f} / {ddp.min()*0.02:.1f} at 1 / 2 lots; 2025-26: {(R.pts.cumsum() - R.pts.cumsum().cummax()).min():.0f} pts; worst calendar month 2020-25 -759 pts = 7.6 / 15.2")
tv = t.t.values; pv = t.pts.values
def hist_hit(drop_pts, months):
    hits = 0; n = 0; ends = np.searchsorted(tv, tv + np.timedelta64(int(months * 30.44 * 86400), "s"))
    for i in range(0, len(pv), 5):
        j = ends[i]
        if j >= len(pv): break
        c = np.cumsum(pv[i:j]); n += 1; hits += c.min() <= -drop_pts
    return hits / n
def boot_hit(p, drop_pts, ntr, shift=0.0, n=20000, blk=10):
    v = p + shift; N = len(v)
    if N < 200:   # live sample: iid resample of trades
        c = rng.choice(v, size=(n, ntr)).cumsum(axis=1)
    else:
        nb = ntr // blk + 1; s = rng.integers(0, N - blk, size=(n, nb)); c = v[(s[:, :, None] + np.arange(blk)[None, None, :]).reshape(n, -1)[:, :ntr]].cumsum(axis=1)
    return (c.min(axis=1) <= -drop_pts).mean(), np.median(c[:, -1])
TPY = 18 * 50   # 18 trades a week live
print(f"    P(book reaches its loss limit) from today (needs -{GIVE:.2f}): rows = what the true edge is; history = every start date in the backtest (prices were lower: fewer points per pound-equivalent before 2024)")
for st in (0.01, 0.02):
    need = GIVE / st
    print(f"   {st:.2f}/pt needs -{need:.0f} pts:")
    print(f"      backtest history as it happened, all start dates: 3m {hist_hit(need,3):.1%}, 6m {hist_hit(need,6):.1%}, 12m {hist_hit(need,12):.1%}")
    b24 = t[t.y >= 2024].pts.values
    for lab, p, sh in (("2024-26 backtest trades, as they are (mean %+.2f)" % b24.mean(), b24, 0.0), ("2024-26 trades, true edge 0", b24, -b24.mean()), ("2024-26 trades, true edge +0.3", b24, 0.3 - b24.mean()), ("2024-26 trades, true edge +1.4", b24, 1.4 - b24.mean()), ("2024-26 trades, true edge -1.0", b24, -1.0 - b24.mean()),
                       ("live 33 trades' dispersion, true edge 0", lp, -LM), ("live dispersion, true edge +0.3", lp, 0.3 - LM)):
        o = [boot_hit(p, need, int(TPY * f), sh) for f in (0.25, 0.5, 1.0)]
        print(f"      {lab:48s}: 3m {o[0][0]:5.1%}  6m {o[1][0]:5.1%}  12m {o[2][0]:5.1%} | median 12m result {o[2][1]*st:+.1f} pounds")
print(f"\n    expected gain a year at {TPY} trades: edge +0.3 -> {0.3*TPY*0.01:+.1f} (1 lot) / {0.3*TPY*0.02:+.1f} (2 lots); edge +1.4 -> {1.4*TPY*0.01:+.1f} / {1.4*TPY*0.02:+.1f}; edge +17.2 (live) -> {LM*TPY*0.01:+.0f} / {LM*TPY*0.02:+.0f}")
print(f"    floor: account {ACC} is {ACC-FLOOR_ACC:.1f} above the floor ({FLOOR_ACC}); the give-back {GIVE:.2f} is {GIVE/(ACC-FLOOR_ACC):.0%} of that distance at either size; it arrives about twice as fast at 2 lots")
