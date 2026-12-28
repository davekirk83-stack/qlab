"""Doc 490 - the two liquidation-cluster paper books reviewed (DK 28 Dec 07:49 Barbados "Go for it"; follows doc 488). RULES FIXED BEFORE THE RUN.
Engine: src/liq_book.py cluster events (the indicator's levels rebuilt), here on Binance 5-min -> 15-min BTC, 2020 - Nov 2026, NO toxicity filter (the paper
books do not have one either). Revolut X costs: maker 0% on bids/targets, taker 0.09% + 0.05% slip on stops and time exits. R = % of the full budget.
A  LADDER BOOK (src/revx_liq_ladder.py): bids at the cluster, -1%, -2%, -3%; one take-profit +3% over the average; stop 4% under the cluster; 7 days; one ladder
   a day; any regime; CPI blackout. Weights: base 10/20/30/40 ; 20/30/30/20 ; 25x4 ; 40/30/20/10.
   PASS for a change: mean and total above base in BOTH halves, worst fall of the summed curve no deeper than 1.25x base, and not worse than base in the last 24 months.
B  Session of the tap (Asia 00-08, London 08-13, New York 13-21, late 21-24 UTC) for the ladder: the 12 recent paper trades had all 4 stops in London/New York
   hours. Description; a rule only if the same sign holds in both halves with month-clustered t >= 2.
C  SINGLE-LEVEL BOOK (src/revx_liq.py): every tap; half at the cluster, half 1% lower; half off at +1%, rest at +3% over the level; stop 4% under; 3 days.
   C1 gate: only above the 200-day (as built) v any regime.  C2 merge: skip a tap whose cluster is within 1.5% of one already traded in the previous 24h
   (the five 13 Nov stops were five clusters inside 1.2%). Reported per trade and per DAY (sum of the day's trades): mean, total, worst day, worst fall.
   PASS for merge: total/worst-fall better than unmerged in both halves. PASS for dropping the gate: any-regime total and total/worst-fall above gated in both halves."""
import warnings; warnings.filterwarnings("ignore")
import sys, io, contextlib; sys.path.insert(0, "src")
import numpy as np, pandas as pd
with contextlib.redirect_stdout(io.StringIO()): import liq_book as LB
H, L, C, N, IX, BULL = LB.H, LB.L, LB.C, LB.N, LB.IX, LB.BULL; TAKER, SLIP = 0.0009, 0.0005
E = LB.events(cpi=True); U = pd.DatetimeIndex(IX)
def dd(r): cs = r.cumsum(); return (cs - cs.cummax()).min()
def line(nm, R):
    hf = len(R) // 2; y = R.groupby(R.index.year).sum(); l24 = R[R.index >= R.index[-1] - pd.Timedelta(days=730)].sum()
    print(f" {nm:34s} n{len(R):5d} mean {R.mean():+.3f} win {(R > 0).mean():.0%} total {R.sum():+7.1f} halves {R.iloc[:hf].mean():+.3f}/{R.iloc[hf:].mean():+.3f} worst fall {dd(R):+6.1f} tot/fall {R.sum() / -dd(R):4.1f} last24m {l24:+.1f} | " + " ".join(f"{k % 100}:{v:+.0f}" for k, v in y.items()), flush=True)
def ladder(j, lvl, w, tp=0.03, stop_f=0.04, hold=96 * 7):
    rungs = (1.0, 0.99, 0.98, 0.97); stop = lvl * (1 - stop_f); end = min(N - 1, j + hold); qty = cost = 0.0; f = [False] * 4
    for k in range(j, end + 1):
        for r in range(4):
            if not f[r] and L[k] <= lvl * rungs[r] and k <= j + 192: f[r] = True; qty += w[r]; cost += w[r] * lvl * rungs[r]
        if qty == 0:
            if k > j + 192: return None
            continue
        avg = cost / qty
        if L[k] <= stop: return qty * ((stop * (1 - SLIP) * (1 - TAKER)) / avg - 1) * 100, sum(f)
        if k > j and H[k] >= avg * (1 + tp): return qty * tp * 100, sum(f)
    avg = cost / qty; return qty * ((C[end] * (1 - SLIP) * (1 - TAKER)) / avg - 1) * 100, sum(f)
def runA(w):
    rows = []; busy = -1
    for j, lvl, tgt, near in E.values:
        j = int(j)
        if j <= busy: continue
        r = ladder(j, lvl, w)
        if r is None: continue
        rows.append((U[j], r[0], r[1])); busy = j + 96
    return pd.DataFrame(rows, columns=["t", "r", "n"]).set_index("t")
print("A ladder book, weights"); A = {}
for nm, w in (("base 10/20/30/40", (.1, .2, .3, .4)), ("20/30/30/20", (.2, .3, .3, .2)), ("25x4", (.25,) * 4), ("40/30/20/10", (.4, .3, .2, .1))): A[nm] = runA(w); line(nm, A[nm].r)
b = A["base 10/20/30/40"]; print("  base by rungs filled: " + " | ".join(f"{int(k)}: n{len(g)} mean {g.r.mean():+.2f} total {g.r.sum():+.0f}" for k, g in b.groupby("n")))
print("B ladder by session of the tap")
for nm in ("base 10/20/30/40", "20/30/30/20"):
    T = A[nm]; s = pd.cut(T.index.hour, [-1, 7, 12, 20, 23], labels=["Asia", "London", "New York", "late"])
    for k, g in T.groupby(s, observed=True):
        hf = len(g) // 2; m = g.r.groupby(g.index.to_period("M")).mean(); print(f"  {nm:18s} {k:9s} n{len(g):4d} mean {g.r.mean():+.3f} halves {g.r.iloc[:hf].mean():+.3f}/{g.r.iloc[hf:].mean():+.3f} total {g.r.sum():+.1f} full ladders {(g.n == 4).mean():.0%} month-t {m.mean() / m.std() * len(m) ** .5:+.1f}")
def single(j, lvl, hold=288):
    r2 = lvl * 0.99; stop = lvl * 0.96; end = min(N - 1, j + hold); q = 0.5; cost = 0.5 * lvl; got2 = False; pnl = 0.0; part = False
    for k in range(j, end + 1):
        if not got2 and L[k] <= r2: got2 = True; q += 0.5; cost += 0.5 * r2
        if L[k] <= stop: return (pnl + q * stop * (1 - SLIP) * (1 - TAKER) - cost) / lvl * 100
        if k > j:
            if not part and H[k] >= lvl * 1.01: h = q / 2; pnl += h * lvl * 1.01; cost -= 0; q -= h; part = True; cost_part = None
            if H[k] >= lvl * 1.03: return (pnl + q * lvl * 1.03 - cost) / lvl * 100
    return (pnl + q * C[end] * (1 - SLIP) * (1 - TAKER) - cost) / lvl * 100
def runC(gate, merge):
    rows = []; recent = []
    for j, lvl, tgt, near in E.values:
        j = int(j)
        if gate and not BULL[j]: continue
        recent = [(a, x) for a, x in recent if a > j - 96]
        if merge and any(abs(x / lvl - 1) < 0.015 for a, x in recent): continue
        rows.append((U[j], single(j, lvl))); recent.append((j, lvl))
    return pd.Series([x for _, x in rows], index=pd.DatetimeIndex([t for t, _ in rows]))
print("C single-level book (per trade; then per day)")
for nm, g, m in (("gated, all taps (as built)", True, False), ("gated, merged", True, True), ("any regime, all taps", False, False), ("any regime, merged", False, True)):
    R = runC(g, m); line(nm, R); D = R.groupby(R.index.normalize()).sum(); hf = len(D) // 2
    print(f"     per day: days {len(D)} worst day {D.min():+.1f} worst fall {dd(D):+.1f} tot/fall halves {D.iloc[:hf].sum() / -dd(D.iloc[:hf]):.1f} / {D.iloc[hf:].sum() / -dd(D.iloc[hf:]):.1f}")
