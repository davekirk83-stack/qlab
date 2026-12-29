"""Doc 501 part 2 - the same fade one scale up, registered after part 1 (src/research/fx_level_fade.py) showed: fading the break of YESTERDAY's high/low
earns about +0.7 to +1.0bp a trade before costs (t about 2 in two of three samples) and IG's spread (0.4 to 4.5bp) takes all of it. A bigger move per trade
is needed, so: fade the break of LAST WEEK's high / low. RULES FIXED BEFORE THE RUN.
DATA, PRICING as part 1 (bid prices, buys pay the spread, files rescaled). 15-minute bars. Weeks are Monday-Friday UTC. AWR = average range of the previous
4 weeks. Financing 0.005% of position per night held. Stops and targets are NOT checked on bars between 21:00 and 23:00 UTC (the rollover, where a bid-only
file shows prices nobody could deal at; doc 392); a stop passed during those hours is filled at the 23:00 open.
ENTRY  E1 first 1-hour close (bars ending on the hour) of the week beyond last week's high (sell) / low (buy), Monday 00:00 to Thursday 18:00 UTC; stop 0.5 AWR beyond entry.
       E2 failed break: after that close, an hourly close back inside the level within 24 hours; stop 0.05 AWR beyond the extreme since the break.
TARGET T1 0.25 AWR back from the level, T2 0.5 AWR back. Otherwise out at Friday 20:30 UTC.
STATE  ALL | QUIET (last week's range under the 4-week average) | COUNTER (break against the 50-day trend) | WITH.   16 versions, one trade per pair, side and week.
PROTOCOL and PASS exactly as part 1: chosen on ten pairs 2020-23; judged on ten pairs 2024-26 and five pairs 2012-19; both positive, pooled month-t >= 2."""
import warnings; warnings.filterwarnings("ignore")
import itertools, numpy as np, pandas as pd
exec(open("src/research/fx_level_fade.py").read().split("def run(p):")[0])
def run(p):
    d, sc = load(p); sp = PIPS[p] * (0.01 if "JPY" in p else 0.0001); O, H, L, C = (d[c].values for c in ("open", "high", "low", "close")); U = d.index; hr = U.hour.values + U.minute.values / 60; N = len(C)
    wk = (U - pd.to_timedelta(U.dayofweek, unit="D")).normalize(); wl = d.groupby(wk).agg({"high": "max", "low": "min"}); rg = wl.high - wl.low; awr_ = rg.rolling(4).mean().shift(1)
    pwh = wl.high.shift(1).reindex(wk).values; pwl = wl.low.shift(1).reindex(wk).values; awr = awr_.reindex(wk).values; quiet = (rg < rg.rolling(4).mean()).shift(1).reindex(wk).fillna(False).values
    dl = d.close.resample("1D").last().dropna(); ma = dl.rolling(50).mean(); day = U.normalize(); up = (dl > ma).shift(1).reindex(day).fillna(False).values; dn = (dl < ma).shift(1).reindex(day).fillna(False).values
    starts = np.r_[0, np.nonzero(np.diff(wk.asi8))[0] + 1, N]; roll = (hr >= 21) & (hr < 23); hourend = U.minute.values == 45; dow = U.dayofweek.values; rows = []
    for a, b in zip(starts[:-1], starts[1:]):
        if b - a < 300 or not np.isfinite(awr[a]) or not np.isfinite(pwh[a]): continue
        A = awr[a]; fri = np.nonzero((dow[a:b] == 4) & (hr[a:b] <= 20.25))[0]
        if not len(fri): continue
        end = a + fri[-1]; okent = hourend[a:b] & ((dow[a:b] < 3) | ((dow[a:b] == 3) & (hr[a:b] < 18)))
        for sd, lvl in ((-1, pwh[a]), (1, pwl[a])):
            w = np.nonzero(okent & ((C[a:b] > lvl) if sd == -1 else (C[a:b] < lvl)))[0]
            if not len(w): continue
            kb = a + w[0]; ents = {"E1": (kb, C[kb] - sd * 0.5 * A)}
            for k in range(kb + 4, min(end, kb + 97), 4):
                if (C[k] < lvl) if sd == -1 else (C[k] > lvl): ents["E2"] = (k, (H[kb:k + 1].max() + 0.05 * A) if sd == -1 else (L[kb:k + 1].min() - 0.05 * A)); break
            st8 = ["ALL"] + (["QUIET"] if quiet[a] else []) + (["COUNTER"] if ((sd == -1 and dn[kb]) or (sd == 1 and up[kb])) else []) + (["WITH"] if ((sd == -1 and up[kb]) or (sd == 1 and dn[kb])) else [])
            for en, (k, stop) in ents.items():
                if k >= end: continue
                for tn, tm in (("T1", 0.25), ("T2", 0.5)):
                    tgt = lvl + sd * tm * A
                    for s_ in (sp, 0.0):
                        e = C[k] + (s_ if sd == 1 else 0.0)
                        if (tgt - e) * sd <= 0 or (e - stop) * sd <= 0: continue
                        x = None
                        for j in range(k + 1, end + 1):
                            if roll[j]: continue
                            if sd == 1:
                                if L[j] <= stop: x = min(stop, O[j]); break
                                if H[j] >= tgt: x = tgt; break
                            else:
                                if H[j] + s_ >= stop: x = max(stop, O[j] + s_); break
                                if L[j] + s_ <= tgt: x = tgt; break
                        else: j = end
                        if x is None: x = C[end] + (s_ if sd == -1 else 0.0)
                        nights = (U[j].normalize() - U[k].normalize()).days; fin = (0.5 * nights) if s_ > 0 else 0.0
                        for st_ in st8: rows.append((p, U[k], en, tn, st_, s_ > 0, sd * (x - e) / e * 1e4 - fin, (sd * (x - e) - fin * 1e-4 * e) / abs(e - stop)))
    return rows
print("loading ten pairs ..."); T = pd.DataFrame([r for p in PIPS for r in run(p)], columns=["pair", "t", "E", "T", "S", "net", "bp", "R"]); T["ym"] = T.t.dt.to_period("M")
SMP = dict(TRAIN=(T.t >= "2020") & (T.t < "2024"), TEST1=T.t >= "2024", TEST2=(T.t < "2020") & T.pair.isin(LONGP))
def st(x):
    if len(x) < 30: return f"{len(x):5d}   n/a"
    m = x.groupby("ym").bp.sum(); return f"{len(x):5d} {x.bp.mean():+6.1f}bp {x.R.mean():+.3f}R win {(x.bp > 0).mean():.0%} t {m.mean() / m.std() * len(m) ** .5:+.1f}"
print("\ncolumns: TRAIN ten pairs 2020-23 | TEST 1 ten pairs 2024-26 | TEST 2 five pairs 2012-19   (trades, net a trade in basis points and in R, win rate, monthly t)"); best = None
for E_, T_, S_ in itertools.product(("E1", "E2"), ("T1", "T2"), ("ALL", "QUIET", "COUNTER", "WITH")):
    v = T[(T.E == E_) & (T["T"] == T_) & (T.S == S_)]; n = v[v.net]; g = v[~v.net]
    print(f"{E_} {T_} {S_:7s} after costs  " + " | ".join(st(n[SMP[k][n.index]]) for k in SMP)); print(f"{'':13s} before costs " + " | ".join(st(g[SMP[k][g.index]]) for k in SMP))
    tr = n[SMP["TRAIN"][n.index]]
    if len(tr) >= 300 and (best is None or tr.bp.sum() > best[0]): best = (tr.bp.sum(), E_, T_, S_)
_, E_, T_, S_ = best; n = T[(T.E == E_) & (T["T"] == T_) & (T.S == S_) & T.net]; t1 = n[SMP["TEST1"][n.index]]; t2 = n[SMP["TEST2"][n.index]]; both = pd.concat([t1, t2]); m = both.groupby("ym").bp.sum(); tt = m.mean() / m.std() * len(m) ** .5
print(f"\nCHOSEN ON TRAIN: {E_} {T_} {S_}\n  TEST 1 {st(t1)}\n  TEST 2 {st(t2)}\n  tests pooled month-t {tt:+.1f}  ->  {'PASS' if t1.bp.mean() > 0 and t2.bp.mean() > 0 and tt >= 2 else 'NOT A PASS'}")
print("  by pair, whole record after costs: " + ", ".join(f"{p} {g.bp.mean():+.1f}bp ({len(g)})" for p, g in n.groupby("pair"))); print("  by year: " + ", ".join(f"{y} {g.bp.mean():+.1f}" for y, g in n.groupby(n.t.dt.year)))
