"""Doc 322 - DK's STAGGERED BUYING AND SELLING on the US index dip book (DK 4 Dec 09:21: "I've been telling you about staggered buying and selling from the outset ... Building a position").
Signal (unchanged, doc 306 IBS book): close in the bottom 20% of the day's range -> long. Base exit: first close above the prior day's high, or after 5 sessions.
Four versions, same signal, same max size (1.0x notional when fully built):
  A all-in / all-out      : 100% at the signal close; all out at the base exit.
  B ladder-in / all-out   : 25% at the signal close + resting bids of 25% each at -0.75%, -1.5%, -2.25% under the signal close, live while the position is open
                            (filled when a later session's low trades there; a gap-down open through a rung fills at the open). All out at the base exit.
  C all-in / staggered-out: 100% at the close; HALF out at the first close above the previous close (first up close), the rest at the base exit.
  D ladder-in / staggered-out: B's entries + C's exits (the half-out applies to whatever is held).
Daily mark-to-market at the close. Costs: 1bp round trip per unit traded (0.5bp per fill) + funding 1.9bp per night on the held notional. One position episode at a time.
NDX and SPX daily, 2000-Nov 2026. Train 2000-2015 is shown; VERDICT on hold-out 2016-Nov 2026.
PASS for the staggered method (fixed now): on the hold-out, on BOTH indices, version D's return / worst drawdown (Calmar) is >= 20% above A's AND D's Sharpe >= A's.
Also reported: each version scaled to A's average exposure (so idle capital is not counted against the ladder)."""
import numpy as np, pandas as pd
RUNGS = (0.0075, 0.015, 0.0225); FUND = 1.9e-4; HALF = 0.5e-4
def load(f):
    d = pd.read_csv(f"data_daily/{f}.csv", index_col=0); d.index = pd.to_datetime(d.index, utc=True); d = d.astype(float).dropna(); return d[d.high > d.low]
def run(d, ladder, stag):
    o, h, l, c = d.open.values, d.high.values, d.low.values, d.close.values; n = len(d); ibs = (c - l) / (h - l)
    ret = np.zeros(n); expo = np.zeros(n); pos = 0.0; i = 1; trades = []
    while i < n - 1:
        if pos == 0 and ibs[i] < 0.2:
            sig = c[i]; pos = 0.25 if ladder else 1.0; cost_in = pos * HALF; left = list(RUNGS) if ladder else []; halved = False; t0 = i; pnl = -cost_in; ret[i] -= cost_in
            j = i + 1
            while j < n:
                r = pos * (c[j] / c[j - 1] - 1) - pos * FUND                                  # held from the prior close
                for g in list(left):                                                          # rungs filled today
                    lvl = sig * (1 - g)
                    if l[j] <= lvl:
                        fill = min(lvl, o[j]); r += 0.25 * (c[j] / fill - 1) - 0.25 * HALF; pos += 0.25; left.remove(g)
                ret[j] += r; pnl += r; expo[j] = pos
                done = (c[j] > h[j - 1]) or (j - t0 >= 5)
                if stag and not halved and not done and c[j] > c[j - 1]:
                    ret[j] -= pos * 0.5 * HALF; pnl -= pos * 0.5 * HALF; pos *= 0.5; halved = True; left = []      # half out, cancel unfilled bids
                if done:
                    ret[j] -= pos * HALF; pnl -= pos * HALF; trades.append(pnl); pos = 0.0; break
                j += 1
            i = j
        i += 1
    return pd.Series(ret, index=d.index), pd.Series(expo, index=d.index), np.array(trades)
def st(s):
    eq = (1 + s).cumprod(); dd = (eq / eq.cummax() - 1).min(); cagr = eq.iloc[-1] ** (252 / len(s)) - 1; sh = s.mean() / s.std() * np.sqrt(252); return cagr, dd, sh
res = {}
for nm in ("NDX", "SPX"):
    d = load(nm); print(f"\n== {nm}")
    for key, (lad, stg) in dict(A=(0, 0), B=(1, 0), C=(0, 1), D=(1, 1)).items():
        s, e, t = run(d, lad, stg)
        for lab, m in (("train 2000-15", s.index < "2016-01-01"), ("HOLD-OUT 2016-26", s.index >= "2016-01-01")):
            cagr, dd, sh = st(s[m]); avg = e[m].mean(); res[(nm, key, lab)] = (cagr, dd, sh, avg)
            print(f"{key} {lab:17s} CAGR {cagr*100:5.1f}%  maxDD {dd*100:6.1f}%  Sharpe {sh:4.2f}  Calmar {cagr/abs(dd):4.2f}  avg exposure {avg:.3f}  trades {len(t)} win {np.mean(t>0)*100:.0f}% worst trade {t.min()*100:.1f}%")
print("\nScaled to A's average exposure (hold-out):")
ok = True
for nm in ("NDX", "SPX"):
    a = res[(nm, "A", "HOLD-OUT 2016-26")]
    for key in "BCD":
        x = res[(nm, key, "HOLD-OUT 2016-26")]; k = a[3] / x[3]; print(f"{nm} {key}: x{k:.2f} size -> CAGR ~{x[0]*k*100:.1f}% maxDD ~{x[1]*k*100:.1f}% (A: {a[0]*100:.1f}% / {a[1]*100:.1f}%)")
    dv = res[(nm, "D", "HOLD-OUT 2016-26")]; ok &= (dv[0] / abs(dv[1]) >= 1.2 * a[0] / abs(a[1])) and (dv[2] >= a[2])
print("\nPRE-REGISTERED VERDICT (D vs A, both indices, hold-out):", "PASS" if ok else "FAIL")
