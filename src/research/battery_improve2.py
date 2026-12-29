"""Doc 500 - round 2 on the 19 card setups: a fix aimed at EACH setup's own weakness (DK 28 Dec 22:12 Barbados: "I want you to find ways to improve the 19
techniques from earlier"). Round 1 (doc 498) put the same seven levers on all of them; checker 498: that is one effect (trend + trail), and the resting-order
lever was only the fee. RULES FIXED BEFORE THE RUN.
BASE for every setup (from round 1, honest version): only with the daily trend and the 4-hour swing direction, wide stop (at least 0.35 of the average daily
range), MARKET entry at the signal close paying 0.14% each way, no target, stop trailed on 4-hour swings once 1R up, 30 days, one position per coin per setup.
CONTROL: one random bar a day per coin drawn by fixed hash from bars in the same trend state, stop 1 ATR (widened the same way), same exit: longs and shorts.
REFINEMENTS (from what practitioners and the published tests say about each pattern; each is the BASE plus one thing):
 01 opening range   a) 'in play': first-hour volume >= 1.5x its 14-day average (Zarattini, Barbon, Aziz 2024: opening range only on stocks in play)
                    b) only the 3 of 10 coins with the highest first-hour relative volume that day   c) only in the direction the first hour itself closed
 02 round number    a) the break is a new 24-hour high   b) the break bar's range is 1.5x ATR or more (decisive)
 03 VWAP reclaim    a) 16+ closes under VWAP before the reclaim (not 8)   b) wait one bar: enter only if the next bar also closes above VWAP
 04 prior-day high  a) hold: enter after four more closes all above the level   b) yesterday was a narrow day (range under its 14-day average)
 05 pivot R1        a) hold four closes above R1   b) yesterday narrow
 06 breakout retest a) the retest comes at least an hour after the break   b) the retest bar closes in its top half
 07 failed breakout a) fast failure: back under within 4 bars (short)   b) the mirror as a LONG: close under yesterday's low, back above within 12 bars, stop under the low
 08 volume climax   a) after a fall of 3%+ from the 24-hour high   b) after a fall of 5%+
 09 NR7 hour        a) the NR7 hour is also an inside bar (signal in both 09 and 16)   b) volume contracted before the break (last 6 bars under the 12 before)
 11 Bollinger sq.   a) bands inside the Keltner channel in the last 4 bars (the TTM definition)   b) break bar volume above its 20-bar average and price up on 3 bars
 12 bull flag       a) volume contracted in the flag
 13 VWAP stretch    a) stretched 5%+ above VWAP, not 3% (short)
 14 head+shoulders  a) neckline break bar range 1.5x ATR or more (short)
 15 asc. triangle   a) decisive break bar   b) volume contracted before   c) the break is a new 24-hour high
 16 inside bar 1h   a) = 09a   b) volume contracted before
 17 US open range   a) pre-open 2h volume >= 1.5x its 14-day average   b) only in the direction of the UTC day so far (price against the day's open)
 18 support->resist a) the retest comes at least an hour after the break (short)
 19 higher-low pb   a) the third low sits within 0.5% of a rising 20-hour average
 20 swing-high brk  a) the break is a new 24-hour high   b) decisive break bar
IMPROVED = the refinement beats its BASE in net R a trade in all four of: 4 main coins 2020-23, same coins 2024-26, six unseen coins whole period, unseen
2024-26, with 40+ trades in each and positive in each. 34 refinements: two or three will pass by luck; passes go to the independent checker."""
import warnings; warnings.filterwarnings("ignore")
import numpy as np, pandas as pd, hashlib
from numba import njit
exec(open("src/research/crypto_jargon_battery.py").read().split("COINS = (")[0])
exec(("CST = 0.0014\n@njit\ndef sim_all" + open("src/research/battery_improve.py").read().split("def sim_all")[1].split("MAIN = (")[0]).replace("@njit(cache=True)", "@njit"))
MAIN = ("BTCUSDT", "ETHUSDT", "SOLUSDT", "XRPUSDT"); UNSEEN = ("ADAUSDT", "AVAXUSDT", "BNBUSDT", "DOGEUSDT", "LINKUSDT", "LTCUSDT"); mid = np.datetime64("2024-01-01")
def build(sym):
    d = load(sym); P, S = signals(d); O, H, L, C, U, N = (P[k] for k in ("O", "H", "L", "C", "U", "N")); V = d.vol.values; day = U.normalize(); cs, hs, ls, vs = pd.Series(C), pd.Series(H), pd.Series(L), pd.Series(V)
    pc = np.r_[C[0], C[:-1]]; trs = pd.Series(np.maximum(H - L, np.maximum(abs(H - pc), abs(L - pc)))); ATR = trs.rolling(14).mean().values
    dl = d.resample("1D").agg({"open": "first", "high": "max", "low": "min", "close": "last"}).dropna(); p = dl.close.shift(); tr = np.maximum(dl.high - dl.low, np.maximum((dl.high - p).abs(), (dl.low - p).abs()))
    datr = (tr.rolling(14).mean() / dl.close).shift(1).reindex(day).values; ma = dl.close.rolling(50).mean(); up = (dl.close > ma).shift(1).reindex(day).fillna(False).values.astype(bool); dn = (dl.close < ma).shift(1).reindex(day).fillna(False).values.astype(bool)
    g = d.resample("4h").agg({"high": "max", "low": "min"}).dropna(); h1 = g.high.where(g.high == g.high.rolling(5, center=True).max()).shift(3).ffill(); l1 = g.low.where(g.low == g.low.rolling(5, center=True).min()).shift(3).ffill()
    def prev(s): x = s.dropna(); ch = x[x != x.shift()]; return ch.shift(1).reindex(s.index, method="ffill")
    bull = ((h1 > prev(h1)) & (l1 > prev(l1))).reindex(U, method="ffill").fillna(False).values.astype(bool); bear = ((h1 < prev(h1)) & (l1 < prev(l1))).reindex(U, method="ffill").fillna(False).values.astype(bool)
    PDH = dl.high.shift(1).reindex(day).values; PDL = dl.low.shift(1).reindex(day).values; PP = ((dl.high + dl.low + dl.close) / 3).shift(1).reindex(day).values; R1 = 2 * PP - PDL
    tp = (H + L + C) / 3; VW = (pd.Series(tp * V).groupby(day.values).cumsum() / vs.groupby(day.values).cumsum().replace(0, np.nan)).values
    dr = dl.high - dl.low; narrow = (dr < dr.rolling(14).mean()).shift(1).reindex(day).fillna(False).values.astype(bool); dopen = dl.open.reindex(day).values
    m0 = U.hour == 0; ov = vs[m0].groupby(day[m0].values).sum(); orv_d = ov / ov.rolling(14).mean().shift(1); ORV = orv_d.reindex(day.values).values
    fo = pd.Series(O[m0 & (U.minute == 0)], index=day[m0 & (U.minute == 0)]); fc = pd.Series(C[m0 & (U.minute == 45)], index=day[m0 & (U.minute == 45)]); ORD = np.sign((fc - fo).reindex(day)).fillna(0).values
    starts = np.r_[0, np.nonzero(np.diff(day.asi8))[0] + 1, N]; KBH = np.full(N, -1); KBL = np.full(N, -1); s03a, s07b = [], []
    for a, b in zip(starts[:-1], starts[1:]):
        if b - a < 90: continue
        if np.isfinite(PDH[a]):
            w = np.nonzero(C[a:b] > PDH[a])[0]
            if len(w): KBH[a + w[0]:b] = a + w[0]
            w = np.nonzero(C[a:b] < PDL[a])[0]
            if len(w):
                kb = a + w[0]; KBL[kb:b] = kb
                for k in range(kb + 1, min(b, kb + 13)):
                    if C[k] > PDL[a]: s07b.append((k, 1, L[kb:k + 1].min() * 0.999)); break
        run = 0; lowrun = np.inf
        for k in range(a + 1, b):
            if not np.isfinite(VW[k]): continue
            if C[k] < VW[k]: run += 1; lowrun = min(lowrun, L[k])
            else:
                if run >= 16: s03a.append((k, 1, lowrun * 0.999)); break
                run = 0; lowrun = np.inf
    m = cs.rolling(20).mean(); sd = cs.rolling(20).std(); e20 = cs.ewm(span=20).mean(); a20 = trs.rolling(20).mean(); sqz = ((m + 2 * sd) < (e20 + 1.5 * a20)) & ((m - 2 * sd) > (e20 - 1.5 * a20))
    e80 = cs.ewm(span=80).mean(); ny = U.tz_convert("America/New_York"); nyd = ny.normalize(); op = np.nonzero((ny.hour == 9) & (ny.minute == 30) & (ny.dayofweek < 5))[0]; op = op[op >= 10]
    pv = pd.Series([V[k - 8:k].sum() for k in op], index=nyd[op]); prv = (pv / pv.rolling(14).mean().shift(1)); USRV = prv[~prv.index.duplicated()].reindex(nyd).values
    F = dict(orv=np.nan_to_num(ORV) >= 1.5, ordir=ORD, narrow=narrow, late_h=(KBH >= 0) & (np.arange(N) - KBH >= 4), late_l=(KBL >= 0) & (np.arange(N) - KBL >= 4), fast_h=(KBH >= 0) & (np.arange(N) - KBH <= 4),
             bullbar=(C - L) >= 0.5 * (H - L), decl=C / hs.rolling(96).max().values - 1, contract=(vs.rolling(6).mean().shift(1) < vs.rolling(12).mean().shift(7)).values, exp=(H - L) >= 1.5 * np.r_[np.nan, ATR[:-1]],
             new24=(C > hs.rolling(96).max().shift(1).values), kc=(sqz.rolling(4).max().shift(1).fillna(0).values > 0), roc3=np.sign(C - cs.shift(3).values), volavg=(V > vs.rolling(20).mean().shift(1).values),
             ema=np.r_[False, False, ((ls / e80 - 1).abs() <= 0.005).values[:-2]] & (e80 > e80.shift(16)).values, vw5=(pd.Series(H / VW).groupby(day.values).cummax().values >= 1.05), usrv=np.nan_to_num(USRV) >= 1.5, dayside=np.sign(C - dopen))
    S["03a"] = s03a; S["07b failed breakdown (long)"] = s07b
    S["03b"] = [(k + 1, sd_, st) for k, sd_, st in S["03 VWAP reclaim"] if k + 1 < N and C[k + 1] > VW[k + 1]]
    S["04a"] = [(k + 4, sd_, st) for k, sd_, st in S["04 prior-day high"] if k + 4 < N and C[k + 1:k + 5].min() > PDH[k]]
    S["05a"] = [(k + 4, sd_, st) for k, sd_, st in S["05 pivot R1"] if k + 4 < N and C[k + 1:k + 5].min() > R1[k]]
    k9 = {(k, s_) for k, s_, _ in S["09 NR7 hour"]}; S["09a"] = [x for x in S["16 inside bar 1h"] if (x[0], x[1]) in k9]
    ok = up & bull & np.isfinite(ATR) & np.isfinite(datr); okd = dn & bear & np.isfinite(ATR) & np.isfinite(datr); cl, cs_ = [], []
    for a, b in zip(starts[:-1], starts[1:]):
        hsh = int(hashlib.sha256(f"{sym}{day[a].date()}".encode()).hexdigest(), 16)
        i = np.nonzero(ok[a:b])[0]; j = np.nonzero(okd[a:b])[0]
        if len(i): k = a + i[hsh % len(i)]; cl.append((k, 1, C[k] - ATR[k]))
        if len(j): k = a + j[hsh % len(j)]; cs_.append((k, -1, C[k] + ATR[k]))
    S["control long"] = cl; S["control short"] = cs_; tt = U.values.astype("datetime64[ns]"); out = {}
    for nm, sg in S.items():
        if not sg: continue
        sg = sorted(sg); K = np.array([s[0] for s in sg], np.int64); SD = np.array([s[1] for s in sg], np.int64); ST = np.array([s[2] for s in sg], float); e = C[K]
        wide = e - SD * np.maximum(np.abs(e - ST), 0.35 * np.nan_to_num(datr[K], nan=0.0) * e); R, KX, KE = sim_all(O, H, L, C, P["t4l"], P["t4h"], K, SD, wide, False, 1)
        out[nm] = dict(K=K, KX=KX, SD=SD, R=R, t=tt[K], base=np.where(SD == 1, bull[K] & up[K], bear[K] & dn[K]) & ~np.isnan(R), F={f: v[K] for f, v in F.items()}, day=day.values[K])
    return out, orv_d
print("building 10 coins ...", flush=True); D = {}; ORVD = {}
for c in MAIN + UNSEEN: D[c], ORVD[c] = build(c)
rk = pd.DataFrame(ORVD).rank(axis=1, ascending=False)
for c in D:
    x = D[c].get("01 opening range")
    if x: x["F"]["top3"] = (rk[c].reindex(pd.DatetimeIndex(x["day"]).tz_localize(None) if rk.index.tz is None else pd.DatetimeIndex(x["day"]).tz_localize("UTC")).values <= 3)
def tr(coins, nm, fn=None):
    Rs, ts = [], []
    for c in coins:
        x = D[c].get(nm)
        if x is None: continue
        ok = x["base"].copy()
        if fn is not None: ok &= fn(x["F"], x["SD"])
        kp = greedy(x["K"], x["KX"], ok); Rs.append(x["R"][kp]); ts.append(x["t"][kp])
    return (np.concatenate(Rs), np.concatenate(ts)) if Rs else (np.array([]), np.array([], "datetime64[ns]"))
def four(nm, fn=None):
    R, t = tr(MAIN, nm, fn); Ru, tu = tr(UNSEEN, nm, fn); return [R[t < mid], R[t >= mid], Ru, Ru[tu >= mid]]
def show(x): return " | ".join(f"{len(r):5d} {r.mean():+.2f}R" if len(r) else "    0   n/a" for r in x)
SPEC = [("01 opening range", [("a in play (first-hour volume 1.5x)", None, lambda F, s: F["orv"]), ("b top 3 coins by first-hour volume", None, lambda F, s: F["top3"]), ("c with the first hour's direction", None, lambda F, s: F["ordir"] == s)]),
 ("02 round number", [("a new 24h high", None, lambda F, s: F["new24"]), ("b decisive bar", None, lambda F, s: F["exp"])]),
 ("03 VWAP reclaim", [("a 16+ bars under first", "03a", None), ("b next bar holds", "03b", None)]),
 ("04 prior-day high", [("a hold four closes", "04a", None), ("b narrow yesterday", None, lambda F, s: F["narrow"])]),
 ("05 pivot R1", [("a hold four closes", "05a", None), ("b narrow yesterday", None, lambda F, s: F["narrow"])]),
 ("06 breakout retest", [("a retest an hour+ later", None, lambda F, s: F["late_h"]), ("b retest bar closes top half", None, lambda F, s: F["bullbar"])]),
 ("07 failed breakout", [("a fast failure (4 bars)", None, lambda F, s: F["fast_h"]), ("b mirror: failed breakdown LONG", "07b failed breakdown (long)", None)]),
 ("08 volume climax", [("a after a 3% fall", None, lambda F, s: F["decl"] <= -0.03), ("b after a 5% fall", None, lambda F, s: F["decl"] <= -0.05)]),
 ("09 NR7 hour", [("a NR7 + inside bar", "09a", None), ("b volume contracted before", None, lambda F, s: F["contract"])]),
 ("11 Bollinger squeeze", [("a inside Keltner", None, lambda F, s: F["kc"]), ("b volume + 3-bar momentum", None, lambda F, s: F["volavg"] & (F["roc3"] == s))]),
 ("12 bull flag", [("a volume contracted in flag", None, lambda F, s: F["contract"])]),
 ("13 VWAP stretch (short)", [("a 5% stretch", None, lambda F, s: F["vw5"])]),
 ("14 head and shoulders", [("a decisive neckline break", None, lambda F, s: F["exp"])]),
 ("15 ascending triangle", [("a decisive bar", None, lambda F, s: F["exp"]), ("b volume contracted before", None, lambda F, s: F["contract"]), ("c new 24h high", None, lambda F, s: F["new24"])]),
 ("16 inside bar 1h", [("a NR7 + inside bar", "09a", None), ("b volume contracted before", None, lambda F, s: F["contract"])]),
 ("17 US open range", [("a pre-open volume 1.5x", None, lambda F, s: F["usrv"]), ("b with the day so far", None, lambda F, s: F["dayside"] == s)]),
 ("18 support turns resistance", [("a retest an hour+ later", None, lambda F, s: F["late_l"])]),
 ("19 higher-low pullback", [("a third low at rising 20-hour average", None, lambda F, s: F["ema"])]),
 ("20 swing-high break, ATR stop", [("a new 24h high", None, lambda F, s: F["new24"]), ("b decisive bar", None, lambda F, s: F["exp"])])]
print("\ncolumns: main coins 2020-23 | main coins 2024-26 | unseen coins all | unseen 2024-26   (trades, net R a trade at market, both fees)")
print(f"{'CONTROL random long, same trend state':46s} {show(four('control long'))}"); print(f"{'CONTROL random short, same trend state':46s} {show(four('control short'))}")
wins = []
for nm, refs in SPEC:
    b = four(nm); print(f"\n{nm}\n  {'BASE':44s} {show(b)}")
    for lab_, alt, fn in refs:
        r = four(alt or nm, fn); ok = all(len(x) >= 40 and x.mean() > 0 for x in r) and all(x.mean() > y.mean() for x, y in zip(r, b) if len(y))
        print(f"  {lab_:44s} {show(r)} {'<== IMPROVED' if ok else ''}")
        if ok: wins.append((nm, lab_, r))
print("\nIMPROVED:"); [print(f"  {n} / {l}: all ten coins {np.concatenate([r[0], r[1], r[2]]).mean():+.2f}R over {len(r[0]) + len(r[1]) + len(r[2])} trades; 2024-26 {np.concatenate([r[1], r[3]]).mean():+.2f}R over {len(r[1]) + len(r[3])}") for n, l, r in wins]
