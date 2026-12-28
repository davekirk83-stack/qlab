"""Doc 498 - ways to improve each of the 19 card setups (DK 28 Dec 19:29 Barbados: "Keep going, and assess ways to improve each of those 19 techniques";
19:28: "many traders can be profitable with a 35% success rate if they are disciplined in preventing losses and pursue profits aggressively").
RULES FIXED BEFORE THE RUN. Same 19 signal definitions as doc 497 (src/research/crypto_jargon_battery.py), 15-minute bars, Revolut X costs.
LEVERS (each one a thing a disciplined trader does; each on or off):
  BIAS   only with the 4-hour swing direction (longs when the last two 4h swing highs and lows are rising; shorts the mirror).
  TREND  only with the daily trend (longs above the 50-day average, shorts below).
  VOL    only if the signal bar's volume is at least 1.5x its 24-hour average.
  SESS   only between 12:00 and 20:00 UTC (London afternoon / New York).
  WIDE   stop at least 0.35 x the 14-day average daily range away (cuts the cost per unit of risk; fewer stop-outs on noise).
  MAKER  enter with a resting order at the signal close for the next hour, not at market (no entry cost; misses the ones that never come back).
  EXIT   2R target (3 days)  or  RUN (no target; once 1R up the stop follows each new 4-hour swing low / high; 30 days).
 = 16 filter sets x 2 stops x 2 entries x 2 exits = 128 versions of each setup.
PROTOCOL (so the 'improvement' is not just the best of 128 by luck):
  TRAIN  = BTC, ETH, SOL, XRP, 2020-2023: for each setup pick the version with the highest total net R with at least 150 trades.
  TEST 1 = the same four coins, 2024 - Nov 2026, that version only.
  TEST 2 = six coins never used to choose anything (ADA, AVAX, BNB, DOGE, LINK, LTC), whole period and 2024-26.
  A setup is IMPROVED TO A CANDIDATE only if its chosen version is positive after costs in TRAIN, TEST 1 and TEST 2 (both spans). Candidates go to the
  independent checker with a random-entry control before anything is said to work.
Also printed: what each lever does on average across all 19 setups (so we learn which disciplines help in general), and the base (card as written, RUN exit)."""
import warnings; warnings.filterwarnings("ignore")
import itertools, numpy as np, pandas as pd
from numba import njit
src = open("src/research/crypto_jargon_battery.py").read().split("COINS = (")[0]; exec(src)
CST = 0.0014
@njit(cache=True)
def sim_all(O, H, L, C, t4l, t4h, K, SD, STOP, maker, mode):
    n = len(K); N = len(C); R = np.full(n, np.nan); KX = np.zeros(n, np.int64); KE = np.zeros(n, np.int64)
    for i in range(n):
        k = K[i]; sd = SD[i]; stop = STOP[i]; e = C[k]; ke = k
        if k >= N - 2900: continue
        risk = (e - stop) * sd
        if not (risk / e >= 0.003 and risk / e <= 0.06): continue
        cin = CST * e / risk
        if maker:
            ke = -1
            for q in range(k + 1, k + 5):
                if (sd == 1 and L[q] <= e) or (sd == -1 and H[q] >= e): ke = q; break
            if ke < 0: continue
            cin = 0.0
            if (sd == 1 and L[ke] <= stop) or (sd == -1 and H[ke] >= stop): R[i] = -1.0 - CST * e / risk; KX[i] = ke; KE[i] = ke; continue
        tgt = e + sd * 2 * risk; lim = ke + (288 if mode == 0 else 2880); up1 = False; res = np.nan; kx = ke
        for kx in range(ke + 1, lim + 1):
            if (sd == 1 and L[kx] <= stop) or (sd == -1 and H[kx] >= stop):
                px = min(stop, O[kx]) if sd == 1 else max(stop, O[kx]); res = sd * (px - e) / risk - CST * e / risk; break
            if mode == 0:
                if (sd == 1 and H[kx] >= tgt) or (sd == -1 and L[kx] <= tgt): res = 2.0; break
            else:
                if not up1 and ((sd == 1 and H[kx] >= e + risk) or (sd == -1 and L[kx] <= e - risk)): up1 = True
                if up1:
                    if sd == 1 and t4l[kx] == t4l[kx] and t4l[kx] * 0.999 < C[kx] and t4l[kx] * 0.999 > stop: stop = t4l[kx] * 0.999
                    if sd == -1 and t4h[kx] == t4h[kx] and t4h[kx] * 1.001 > C[kx] and t4h[kx] * 1.001 < stop: stop = t4h[kx] * 1.001
        if res != res: res = sd * (C[kx] - e) / risk - CST * e / risk
        R[i] = res - cin; KX[i] = kx; KE[i] = ke
    return R, KX, KE
@njit(cache=True)
def greedy(K, KX, ok):
    keep = np.zeros(len(K), np.bool_); busy = -1
    for i in range(len(K)):
        if ok[i] and K[i] > busy: keep[i] = True; busy = KX[i]
    return keep
MAIN = ("BTCUSDT", "ETHUSDT", "SOLUSDT", "XRPUSDT"); UNSEEN = ("ADAUSDT", "AVAXUSDT", "BNBUSDT", "DOGEUSDT", "LINKUSDT", "LTCUSDT"); mid = np.datetime64("2024-01-01")
def build(sym):
    d = load(sym); P, S = signals(d); U = P["U"]; C = P["C"]; H = P["H"]; L = P["L"]; V = d.vol.values
    vr = V / pd.Series(V).rolling(96).mean().shift(1).values
    dl = d.resample("1D").agg({"high": "max", "low": "min", "close": "last"}).dropna(); pc = dl.close.shift()
    tr = np.maximum(dl.high - dl.low, np.maximum((dl.high - pc).abs(), (dl.low - pc).abs())); day = U.normalize()
    datr = (tr.rolling(14).mean() / dl.close).shift(1).reindex(day).values; up = (dl.close > dl.close.rolling(50).mean()).shift(1).reindex(day).fillna(False).values.astype(bool); dn = (dl.close < dl.close.rolling(50).mean()).shift(1).reindex(day).fillna(False).values.astype(bool)
    g = d.resample("4h").agg({"high": "max", "low": "min"}).dropna(); h1 = g.high.where(g.high == g.high.rolling(5, center=True).max()).shift(3).ffill(); l1 = g.low.where(g.low == g.low.rolling(5, center=True).min()).shift(3).ffill()
    def prev(s): x = s.dropna(); ch = x[x != x.shift()]; return ch.shift(1).reindex(s.index, method="ffill")
    bull = ((h1 > prev(h1)) & (l1 > prev(l1))).reindex(U, method="ffill").fillna(False).values.astype(bool); bear = ((h1 < prev(h1)) & (l1 < prev(l1))).reindex(U, method="ffill").fillna(False).values.astype(bool)
    hr = U.hour.values; tt = U.values.astype("datetime64[ns]"); out = {}
    for nm, sg in S.items():
        if not sg: continue
        sg = sorted(sg); K = np.array([s[0] for s in sg], np.int64); SD = np.array([s[1] for s in sg], np.int64); ST = np.array([s[2] for s in sg], float)
        e = C[K]; wide = e - SD * np.maximum(np.abs(e - ST), 0.35 * np.nan_to_num(datr[K], nan=0.0) * e)
        F = dict(BIAS=np.where(SD == 1, bull[K], bear[K]), TREND=np.where(SD == 1, up[K], dn[K]), VOL=np.nan_to_num(vr[K]) >= 1.5, SESS=(hr[K] >= 12) & (hr[K] < 20)); res = {}
        for wd in (0, 1):
            for mk in (0, 1):
                for md in (0, 1): res[(wd, mk, md)] = sim_all(P["O"], H, L, C, P["t4l"], P["t4h"], K, SD, wide if wd else ST, bool(mk), md)
        out[nm] = dict(K=K, t=tt[K], F=F, res=res)
    return out
print("building signals and outcomes for 10 coins ...", flush=True); D = {c: build(c) for c in MAIN + UNSEEN}
FN = ("BIAS", "TREND", "VOL", "SESS"); COMBOS = [(fs, wd, mk, md) for r in range(5) for fs in itertools.combinations(FN, r) for wd in (0, 1) for mk in (0, 1) for md in (0, 1)]
def trades(coins, nm, combo):
    fs, wd, mk, md = combo; Rs, ts = [], []
    for c in coins:
        if nm not in D[c]: continue
        x = D[c][nm]; R, KX, KE = x["res"][(wd, mk, md)]; ok = ~np.isnan(R)
        for f in fs: ok &= x["F"][f]
        kp = greedy(x["K"], KX, ok); Rs.append(R[kp]); ts.append(x["t"][kp])
    return (np.concatenate(Rs), np.concatenate(ts)) if Rs else (np.array([]), np.array([], "datetime64[ns]"))
def lab(c): return (" + ".join(c[0]) if c[0] else "no filter") + (", WIDE stop" if c[1] else ", card stop") + (", MAKER" if c[2] else ", market") + (", RUN" if c[3] else ", 2R")
def st(R): return f"n{len(R):5d} {R.mean():+.3f}R tot {R.sum():+6.0f}" if len(R) else "n0"
BASE = ((), 0, 0, 1); names = sorted(D["BTCUSDT"]); marg = {k: [] for k in FN + ("WIDE", "MAKER", "RUN")}; cands = []
print("\nPER SETUP: card as written (market entry, card stop, RUN) -> version chosen on 2020-23 (4 coins) -> how that version did where it was NOT chosen")
for nm in names:
    R0, t0 = trades(MAIN, nm, BASE); best = None
    for c in COMBOS:
        R, t = trades(MAIN, nm, c); tr = R[t < mid]
        if len(tr) >= 150 and (best is None or tr.sum() > best[0]): best = (tr.sum(), c)
    for key, c in (("BIAS", (("BIAS",), 0, 0, 1)), ("TREND", (("TREND",), 0, 0, 1)), ("VOL", (("VOL",), 0, 0, 1)), ("SESS", (("SESS",), 0, 0, 1)), ("WIDE", ((), 1, 0, 1)), ("MAKER", ((), 0, 1, 1))):
        R, t = trades(MAIN + UNSEEN, nm, c); Rb, tb = trades(MAIN + UNSEEN, nm, BASE); marg[key].append((R.mean() - Rb.mean(), R[t >= mid].mean() - Rb[tb >= mid].mean()) if len(R) > 50 else (np.nan, np.nan))
    R2, t2 = trades(MAIN + UNSEEN, nm, ((), 0, 0, 0)); Rb, tb = trades(MAIN + UNSEEN, nm, BASE); marg["RUN"].append((Rb.mean() - R2.mean(), Rb[tb >= mid].mean() - R2[t2 >= mid].mean()))
    print(f" {nm}\n    as written : 2020-23 {st(R0[t0 < mid])} | 2024-26 {st(R0[t0 >= mid])}")
    if best is None: print("    no version with 150+ trades in 2020-23"); continue
    c = best[1]; R, t = trades(MAIN, nm, c); Ru, tu = trades(UNSEEN, nm, c); a, b, u, u2 = R[t < mid], R[t >= mid], Ru, Ru[tu >= mid]
    ok = len(b) > 20 and len(u2) > 20 and a.sum() > 0 and b.sum() > 0 and u.sum() > 0 and u2.sum() > 0
    print(f"    chosen     : {lab(c)}\n                 2020-23 {st(a)} | TEST 2024-26 {st(b)} win {(b > 0).mean():.0%} | UNSEEN COINS all {st(u)} / 2024-26 {st(u2)}  {'<== CANDIDATE' if ok else ''}", flush=True)
    if ok: cands.append((nm, c))
print("\nWHAT EACH LEVER DOES ON AVERAGE across the 19 setups, all ten coins (change in net R a trade against the card as written with the RUN exit; whole period / 2024-26; setups helped)")
for k, v in marg.items():
    a = np.array(v, float); print(f"  {k:6s} {np.nanmean(a[:, 0]):+.3f}R / {np.nanmean(a[:, 1]):+.3f}R   helped {int(np.nansum(a[:, 0] > 0))} of {int(np.sum(~np.isnan(a[:, 0])))} whole period, {int(np.nansum(a[:, 1] > 0))} in 2024-26")
print("\nALL LEVERS ON TOGETHER, no picking (BIAS + TREND, WIDE stop, MAKER, RUN), every setup, all ten coins")
for nm in names:
    R, t = trades(MAIN + UNSEEN, nm, (("BIAS", "TREND"), 1, 1, 1))
    if len(R) > 30: m = pd.Series(R, index=pd.DatetimeIndex(t)).groupby(pd.DatetimeIndex(t).to_period("M")).sum(); print(f"  {nm:30s} {st(R)} win {(R > 0).mean():.0%} | 2020-23 {R[t < mid].sum():+6.0f} | 2024-26 {R[t >= mid].sum():+6.0f} ({R[t >= mid].mean():+.3f}R) | month-t {m.mean() / m.std() * len(m) ** .5:+.1f}")
print("\ncandidates:", [(n, lab(c)) for n, c in cands])
