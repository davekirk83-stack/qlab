"""Doc 351 - locate AuclairsDad's posted live fills on our true-flow 5-minute NQ bars and read off what the signal bar looked like.
His fills come from DK's screenshots of 5 Dec (docs/auclairsdad/x_2026-12-05/INDEX.md). He signals on bar close and enters at market, so an
entry fill should sit at (or within a point or two of) the OPEN of the bar after the signal bar. For each fill: every 5-minute bar in the
stated window whose open is within TOL points of the fill; the bar before it is the candidate signal bar; its features are printed.
Descriptive only - no pass mark; this is evidence for the rebuild, not a test of a book."""
import numpy as np, pandas as pd
TOL = 2.0
d = pd.read_csv("data_nq_cache/nq_true_delta_5m.csv.gz"); d["ts"] = pd.to_datetime(d.ts_recv, utc=True); d = d.set_index("ts")
d["delta"] = d.buy - d.sell
o, h, l, c = (d[k].values.astype(float) for k in ("open", "high", "low", "close")); S = pd.Series
pc = np.r_[c[0], c[:-1]]; tr = np.maximum(h - l, np.maximum(abs(h - pc), abs(l - pc)))
atr = S(tr).ewm(alpha=1 / 14, adjust=False).mean().values
F = pd.DataFrame(index=d.index)
F["rng_atr"] = tr / np.r_[np.nan, atr[:-1]]
F["cpos"] = np.where(h > l, (c - l) / np.where(h > l, h - l, 1), .5)
F["dratio"] = d.buy.values / np.maximum(d.sell.values, 1)
F["dshare"] = d.delta.values / np.maximum(d.vol.values, 1)
F["vol_x"] = d.vol.values / S(d.vol.values).rolling(20).mean().shift(1).values
hh = S(h).rolling(20).max().shift(1).values; ll = S(l).rolling(20).min().shift(1).values
F["coil_atr"] = (hh - ll) / np.r_[np.nan, atr[:-1]]
F["brk"] = np.where(c > hh, 1, np.where(c < ll, -1, 0))
e20 = S(c).ewm(span=20, adjust=False).mean().values; e50 = S(c).ewm(span=50, adjust=False).mean().values
F["htf"] = np.where((c > e20) & (e20 > e50), 1, np.where((c < e20) & (e20 < e50), -1, 0))
F["body"] = (c - o); F["atr"] = atr; F["close"] = c
# (label, window start UTC, window end UTC, side, price)
FILLS = [
 ("13 Oct eve L1", "2026-10-13 22:00", "2026-10-14 02:10", 1, 30801.00), ("13 Oct eve L1 stop", "2026-10-13 22:00", "2026-10-14 02:10", 0, 30750.50),
 ("13 Oct eve L2", "2026-10-13 22:00", "2026-10-14 02:10", 1, 30786.75), ("13 Oct eve L2 exit", "2026-10-13 22:00", "2026-10-14 02:10", 0, 30822.00),
 ("13 Oct eve L3", "2026-10-13 22:00", "2026-10-14 02:10", 1, 30816.75), ("13 Oct eve L3 exit", "2026-10-13 22:00", "2026-10-14 02:10", 0, 30837.00),
 ("1 Oct S1", "2026-09-30 22:00", "2026-10-01 21:00", -1, 31056.00), ("1 Oct L", "2026-09-30 22:00", "2026-10-01 21:00", 1, 31048.75),
 ("1 Oct stop-buy", "2026-09-30 22:00", "2026-10-01 21:00", 0, 31038.75), ("1 Oct S2", "2026-09-30 22:00", "2026-10-01 21:00", -1, 30827.25),
 ("1 Oct cover", "2026-09-30 22:00", "2026-10-01 21:00", 0, 30784.75),
 ("5 Nov S", "2026-11-04 23:00", "2026-11-05 22:00", -1, 28314.25), ("16 Oct S", "2026-10-15 22:00", "2026-10-16 21:00", -1, 30183.75),
 ("12 Oct L", "2026-10-11 22:00", "2026-10-12 20:00", 1, 30869.50), ("26 Aug L", "2026-08-25 22:00", "2026-08-26 21:00", 1, 29163.75)]
pd.set_option("display.width", 250)
for lab, a, b, side, px in FILLS:
    w = d[(d.index >= a) & (d.index <= b)]
    if side == 0:
        hit = w[(w.low <= px) & (w.high >= px)]
        print(f"\n{lab} @ {px}: traded in {len(hit)} bars; first {hit.index[0] if len(hit) else None}, last {hit.index[-1] if len(hit) else None}"); continue
    idx = np.where((d.index >= a) & (d.index <= b) & (abs(d.open.values - px) <= TOL))[0]
    print(f"\n{lab} {'LONG' if side > 0 else 'SHORT'} @ {px}: {len(idx)} bars open within {TOL} pts")
    for i in idx:
        s = F.iloc[i - 1]; print(f"   entry bar {d.index[i]} open {o[i]:.2f} | signal bar {d.index[i-1].strftime('%H:%M')} close {s.close:.2f} body {s.body:+.1f} rng/ATR {s.rng_atr:.2f} cpos {s.cpos:.2f} "
              f"ask/bid {s.dratio:.2f} dshare {s.dshare:+.3f} vol x{s.vol_x:.2f} coil {s.coil_atr:.1f}ATR brk {int(s.brk):+d} htf {int(s.htf):+d} ATR {s.atr:.1f}")
