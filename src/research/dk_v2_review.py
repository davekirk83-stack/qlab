"""Doc 488 - review of the crypto paper books on their recent trades (DK 27 Dec 22:59 Barbados: "review the strategy, and the associated books, and find ways
to refine and improve them based on the recent trades"). RULES FIXED BEFORE THE RUN. Engine = dk_v2_improve.run with ny=True (the paper book's rules), BTC 15-min 2021-26.
What the recent paper trades show (runs/revx_dkv2_dry/trades.csv, 9 campaigns): 5 filled only the first 10% rung and made 0.25% of the budget each; the one full
ladder was the stop (-3.25%). And the job meant to run every 15 minutes has been running every 4-7 hours, so the paper record is a candle replay, not what a live
order placed by that job would have got. Tests:
 W  rung weights: base 10/20/30/40; even 25x4; front 40/30/20/10; first-two 50/50/0/0. (More money where the fills actually happen.)
 X  execution as the job really runs. X1 bids placed H hours late (H = 1, 2, 4): rungs can only fill after that; a rung already under water at placement is
    bought at that bar's close. X2 stop only seen every H hours (exit at that bar's close, taker) instead of a resting stop; target stays a resting limit.
    X3 both.
 Reported: mean % of ladder budget per campaign, halves, total, worst drawdown of the summed curve, share of campaigns by rungs filled.
 PASS for a weight change: mean and total above base in BOTH halves and worst drawdown no deeper than 1.25x base. Lateness results are a measurement, no pass mark."""
import warnings; warnings.filterwarnings("ignore")
import os, sys, re, numpy as np, pandas as pd
class A:                                                                      # standalone loader (the 15-min parquet is not in this container): Binance 5-min -> 15-min
    @staticmethod
    def coin(sym):
        b = pd.read_csv(f"data_binance/{sym}_5m.csv.gz"); b.index = pd.to_datetime(b.t, unit="ms", utc=True)
        return b.resample("15min").agg({"o": "first", "h": "max", "l": "min", "c": "last"}).dropna().rename(columns={"o": "open", "h": "high", "l": "low", "c": "close"}).loc["2021":]
    CPI_T = pd.DatetimeIndex(sorted(pd.Timestamp(x + " 08:30", tz="America/New_York").tz_convert("UTC") for x in open("data_cpi_dates.txt").read().split()))
def run(d, wts=(0.1, 0.2, 0.3, 0.4), late=0, stopchk=1):
    O, H, L, C = d.open.values, d.high.values, d.low.values, d.close.values; U = d.index; N = len(C)
    dl = pd.DataFrame({"h": d.high.resample("1D").max(), "l": d.low.resample("1D").min(), "c": d.close.resample("1D").last()}).dropna()
    tr = np.maximum(dl.h - dl.l, np.maximum((dl.h - dl.c.shift()).abs(), (dl.l - dl.c.shift()).abs())); day = U.floor("1D")
    ATRP = (tr.rolling(14).mean() / dl.c).shift(1).reindex(day).values
    UP = ((dl.c > dl.c.rolling(50).mean()) & (dl.c > dl.c.rolling(200, min_periods=120).mean())).shift(1).reindex(day).fillna(False).values
    HI20 = dl.h.rolling(20).max().shift(1).reindex(day).values; cpi = np.searchsorted(U.values, A.CPI_T.values); taker = 0.0014
    starts = np.where(np.isin(U.hour, (7, 13)) & (U.minute == 0))[0]; out = []; busy = -1
    for j in starts:
        if j < 96 * 30 or j >= N - 96 * 8 or j <= busy or not np.isfinite(ATRP[j]) or not np.isfinite(HI20[j]): continue
        a = ATRP[j]; lvl = L[j - 96:j].min() * 0.997
        if C[j - 1] > lvl * 1.03 or not (C[j - 1] <= HI20[j] * 0.85 or UP[j]): continue
        step = float(np.clip(0.3 * a, 0.006, 0.03)); rungs = [lvl * (1 - step * r) for r in range(4)]; stop = rungs[-1] * (1 - step)
        nc = cpi[np.searchsorted(cpi, j + 1)] if np.searchsorted(cpi, j + 1) < len(cpi) else 10 ** 9
        qty = cost = pnl = 0.0; part = False; done = [False] * 4; k1 = None; res = None; kend = min(N - 1, j + 96 * 7); p = j + late
        for k in range(p, kend + 1):
            for r in range(4):
                if wts[r] > 0 and not done[r] and k <= j + 192:
                    if k == p and late and C[k - 1] <= rungs[r]: done[r] = True; qty += wts[r]; cost += wts[r] * C[k - 1] * 1.0009; k1 = k1 if k1 is not None else k   # already through: bought at market
                    elif L[k] <= rungs[r]: done[r] = True; qty += wts[r]; cost += wts[r] * rungs[r]; k1 = k1 if k1 is not None else k
            if qty <= 0:
                if k > j + 192: break
                continue
            avg = cost / qty
            if stopchk == 1:
                if L[k] <= stop: res = pnl + qty * (stop * (1 - taker) - avg); break
            elif (k - p) % stopchk == stopchk - 1 and C[k] <= stop: res = pnl + qty * (C[k] * (1 - taker) - avg); break
            if k >= nc - 1: res = pnl + qty * (C[k] * (1 - taker) - avg); break
            if not part and k > k1 and H[k] >= avg * 1.015: q = qty / 3; pnl += q * avg * 0.015; qty -= q; cost = avg * qty; part = True
            if k > k1 and H[k] >= avg * 1.03: res = pnl + qty * avg * 0.03; break
        if qty <= 0 and res is None: continue
        if res is None: avg = cost / qty; res = pnl + qty * (C[kend] * (1 - taker) - avg); k = kend
        out.append((U[j], res / lvl * 100, sum(done), U[k1].hour if k1 is not None else -1)); busy = max(k, j + 96)
    return pd.DataFrame(out, columns=["t", "r", "n", "fh"]).set_index("t")
d = A.coin("BTCUSDT")
def show(lab, T):
    r = T.r; h = len(r) // 2; cs = r.cumsum(); dd = (cs - cs.cummax()).min(); sh = T.n.value_counts(normalize=True).sort_index()
    print(f"{lab:34s} n{len(r):4d} mean {r.mean():+.3f} halves {r[:h].mean():+.3f}/{r[h:].mean():+.3f} total {r.sum():+6.1f} worst fall {dd:+.1f} last12m {r[r.index >= r.index[-1] - pd.Timedelta(days=365)].sum():+.1f} | rungs filled " + " ".join(f"{int(k)}:{v:.0%}" for k, v in sh.items()), flush=True)
    return T
B = show("base 10/20/30/40", run(d)); print("  base by rungs filled: " + " | ".join(f"{int(k)} rungs: n{len(g)} mean {g.r.mean():+.2f} total {g.r.sum():+.1f}" for k, g in B.groupby("n")))
for lab, w in (("W even 25x4", (.25,) * 4), ("W front 40/30/20/10", (.4, .3, .2, .1)), ("W first two 50/50", (.5, .5, 0, 0)), ("W 20/30/30/20", (.2, .3, .3, .2))): show(lab, run(d, wts=w))
for H in (1, 2, 4):
    show(f"X1 bids {H}h late", run(d, late=4 * H)); show(f"X2 stop seen every {H}h", run(d, stopchk=4 * H)); show(f"X3 both {H}h", run(d, late=4 * H, stopchk=4 * H))
print("S  by session (base rules). Ladder set at 07:00 v 13:00 UTC, and by the session of the FIRST fill (Asia 00-08, London 08-13, New York 13-21, late 21-24 UTC)")
for hh, g in B.groupby(B.index.hour): h = len(g) // 2; print(f"  set {hh:02d}:00  n{len(g):4d} mean {g.r.mean():+.3f} halves {g.r[:h].mean():+.3f}/{g.r[h:].mean():+.3f} total {g.r.sum():+.1f} full ladders {(g.n == 4).mean():.0%}")
ses = pd.cut(B.fh, [-1, 7, 12, 20, 23], labels=["Asia", "London", "New York", "late"])
for nm, g in B.groupby(ses, observed=True): h = len(g) // 2; print(f"  first fill {nm:9s} n{len(g):4d} mean {g.r.mean():+.3f} halves {g.r[:h].mean():+.3f}/{g.r[h:].mean():+.3f} total {g.r.sum():+.1f} win {(g.r > 0).mean():.0%} full ladders {(g.n == 4).mean():.0%}")
