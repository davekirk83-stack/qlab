"""Doc 501 - currencies the other way round (DK 29 Dec 02:26 Barbados: "Go for it"). Checker 500: on ten pairs, 15 years, BUYING breaks of yesterday's
high and trailing them loses before costs; these pairs turn back. So: FADE the break of yesterday's high / low back toward the middle with a FIXED target.
RULES FIXED BEFORE THE RUN. Record read first: doc 392 / 462 (15-minute range ladder on FX loses on two-sided prices; bid-only fills at the 21-23 UTC
rollover are an artefact; three files are stored at 100x the price), doc 394 (4-hour cross-pair range is the one range book that survived, on demo).
DATA  Dukascopy 1-minute BID prices -> 15-minute bars, ten pairs: EURUSD GBPUSD USDJPY AUDUSD USDCHF (2020-26), AUDCAD AUDNZD EURCHF EURGBP NZDCAD (2012-26).
PRICING  two-sided: a buy fills at bid + spread, a sell at bid. IG spreads in pips: EURUSD 0.6, USDJPY 0.7, AUDUSD 0.6, GBPUSD 0.9, EURGBP 0.9, USDCHF 1.5,
  EURCHF 2.0, AUDCAD 2.5, AUDNZD 3.0, NZDCAD 3.5. Prices rescaled where the file is 100x. Flat by 20:30 UTC every day: no rollover, no financing.
  Entries only between 00:00 and 18:00 UTC. ADR = 14-day average daily range (yesterday and before).
ENTRY  E1 first 15-minute close of the UTC day beyond yesterday's high (sell) / low (buy); stop 0.5 ADR beyond the entry.
       E2 failed break: after that close, a close back inside the level within 12 bars; stop 0.05 ADR beyond the extreme reached since the break.
TARGET T1 0.25 ADR back from the level, T2 0.5 ADR back from the level (a resting order). Otherwise out at the 20:30 close.
STATE  ALL days | QUIET (yesterday's range under its 14-day average) | COUNTER (the break is against the 50-day trend) | WITH (the break is with it).
 = 2 x 2 x 4 = 16 versions, both directions pooled, one trade per pair per day.
PROTOCOL  TRAIN ten pairs 2020-23: pick the version with the best total net result (300+ trades). TEST 1 ten pairs 2024-Nov 2026. TEST 2 the five long pairs
2012-19. PASS = that version positive after costs in both tests and month-clustered t >= 2 on the two tests pooled. All 16 are printed in all three samples,
before and after costs, so nothing is hidden. 16 looks: one will look good by luck in train; the tests are what count."""
import warnings; warnings.filterwarnings("ignore")
import glob, itertools, numpy as np, pandas as pd
PIPS = dict(EURUSD=0.6, USDJPY=0.7, AUDUSD=0.6, GBPUSD=0.9, EURGBP=0.9, USDCHF=1.5, EURCHF=2.0, AUDCAD=2.5, AUDNZD=3.0, NZDCAD=3.5); LONGP = ("AUDCAD", "AUDNZD", "EURCHF", "EURGBP", "NZDCAD")
def load(p):
    fs = sorted(glob.glob(f"data_dukas/{p}_20??_1m.csv.gz")) + sorted(glob.glob(f"data_dukas/{p}_fill_1m.csv.gz")); d = pd.concat([pd.read_csv(f, index_col=0, parse_dates=True) for f in fs]); d = d[~d.index.duplicated()].sort_index(); d = d[d.index.dayofweek < 5]
    d = d.resample("15min").agg({"open": "first", "high": "max", "low": "min", "close": "last"}).dropna(); sc = 100.0 if ("JPY" not in p and d.close.median() > 20) else 1.0
    return d / sc, sc
def run(p):
    d, sc = load(p); sp = PIPS[p] * (0.01 if "JPY" in p else 0.0001); O, H, L, C = (d[c].values for c in ("open", "high", "low", "close")); U = d.index; day = U.normalize(); hr = U.hour.values + U.minute.values / 60
    dl = d.resample("1D").agg({"high": "max", "low": "min", "close": "last"}).dropna(); rg = dl.high - dl.low; adr = rg.rolling(14).mean().shift(1).reindex(day).values
    pdh = dl.high.shift(1).reindex(day).values; pdl = dl.low.shift(1).reindex(day).values; quiet = (rg < rg.rolling(14).mean()).shift(1).reindex(day).fillna(False).values; ma = dl.close.rolling(50).mean()
    up = (dl.close > ma).shift(1).reindex(day).fillna(False).values; dn = (dl.close < ma).shift(1).reindex(day).fillna(False).values; starts = np.r_[0, np.nonzero(np.diff(day.asi8))[0] + 1, len(C)]; rows = []
    print(f"  {p}: scale {sc:.0f}, last price {C[-1]:.4f}, spread {sp / C[-1] * 1e4:.2f}bp, average daily range {np.nanmedian(adr / C) * 100:.2f}%, days {len(starts) - 1}", flush=True)
    for a, b in zip(starts[:-1], starts[1:]):
        if b - a < 60 or not np.isfinite(adr[a]) or not np.isfinite(pdh[a]): continue
        A = adr[a]; end = a + np.searchsorted(hr[a:b], 20.5, side="right") - 1
        for sd, lvl in ((-1, pdh[a]), (1, pdl[a])):                      # sd = direction of OUR trade: sell a break of the high, buy a break of the low
            w = np.nonzero((C[a:b] > lvl) if sd == -1 else (C[a:b] < lvl))[0]
            if not len(w): continue
            kb = a + w[0]; ents = {}
            if hr[kb] < 18: ents["E1"] = (kb, C[kb] - sd * 0.5 * A)
            for k in range(kb + 1, min(b, kb + 13)):
                if (C[k] < lvl) if sd == -1 else (C[k] > lvl):
                    if hr[k] < 18: ents["E2"] = (k, (H[kb:k + 1].max() + 0.05 * A) if sd == -1 else (L[kb:k + 1].min() - 0.05 * A))
                    break
            st8 = ["ALL"] + (["QUIET"] if quiet[a] else []) + (["COUNTER"] if ((sd == -1 and dn[a]) or (sd == 1 and up[a])) else []) + (["WITH"] if ((sd == -1 and up[a]) or (sd == 1 and dn[a])) else [])
            for en, (k, stop) in ents.items():
                if k >= end: continue
                for tn, tm in (("T1", 0.25), ("T2", 0.5)):
                    tgt = lvl + sd * tm * A
                    for s_ in (sp, 0.0):
                        e = C[k] + (s_ if sd == 1 else 0.0)
                        if (tgt - e) * sd <= 0 or (e - stop) * sd <= 0: continue
                        x = None
                        for j in range(k + 1, end + 1):
                            if sd == 1:
                                if L[j] <= stop: x = min(stop, O[j]); break
                                if H[j] >= tgt: x = tgt; break
                            else:
                                if H[j] + s_ >= stop: x = max(stop, O[j] + s_); break
                                if L[j] + s_ <= tgt: x = tgt; break
                        if x is None: x = C[end] + (s_ if sd == -1 else 0.0)
                        for st_ in st8: rows.append((p, U[k], en, tn, st_, s_ > 0, sd * (x - e) / e * 1e4, sd * (x - e) / abs(e - stop)))
    return rows
print("loading ten pairs ..."); T = pd.DataFrame([r for p in PIPS for r in run(p)], columns=["pair", "t", "E", "T", "S", "net", "bp", "R"]); T["ym"] = T.t.dt.to_period("M")
SMP = dict(TRAIN=(T.t >= "2020") & (T.t < "2024"), TEST1=T.t >= "2024", TEST2=(T.t < "2020") & T.pair.isin(LONGP))
def st(x):
    if len(x) < 30: return f"{len(x):5d}   n/a"
    m = x.groupby("ym").bp.sum(); return f"{len(x):5d} {x.bp.mean():+5.2f}bp {x.R.mean():+.3f}R win {(x.bp > 0).mean():.0%} t {m.mean() / m.std() * len(m) ** .5:+.1f}"
print("\ncolumns: TRAIN ten pairs 2020-23 | TEST 1 ten pairs 2024-26 | TEST 2 five pairs 2012-19   (trades, net a trade in basis points and in R, win rate, monthly t)"); best = None
for E_, T_, S_ in itertools.product(("E1", "E2"), ("T1", "T2"), ("ALL", "QUIET", "COUNTER", "WITH")):
    v = T[(T.E == E_) & (T["T"] == T_) & (T.S == S_)]; n = v[v.net]; g = v[~v.net]
    print(f"{E_} {T_} {S_:7s} after costs  " + " | ".join(st(n[SMP[k][n.index]]) for k in SMP)); print(f"{'':13s} before costs " + " | ".join(st(g[SMP[k][g.index]]) for k in SMP))
    tr = n[SMP["TRAIN"][n.index]]
    if len(tr) >= 300 and (best is None or tr.bp.sum() > best[0]): best = (tr.bp.sum(), E_, T_, S_)
_, E_, T_, S_ = best; n = T[(T.E == E_) & (T["T"] == T_) & (T.S == S_) & T.net]; t1 = n[SMP["TEST1"][n.index]]; t2 = n[SMP["TEST2"][n.index]]; both = pd.concat([t1, t2]); m = both.groupby("ym").bp.sum(); tt = m.mean() / m.std() * len(m) ** .5
print(f"\nCHOSEN ON TRAIN: {E_} {T_} {S_}\n  TEST 1 {st(t1)}\n  TEST 2 {st(t2)}\n  tests pooled month-t {tt:+.1f}  ->  {'PASS' if t1.bp.mean() > 0 and t2.bp.mean() > 0 and tt >= 2 else 'NOT A PASS'}")
print("  by pair, whole record after costs: " + ", ".join(f"{p} {g.bp.mean():+.1f}bp ({len(g)})" for p, g in n.groupby("pair"))); print("  by year: " + ", ".join(f"{y} {g.bp.mean():+.1f}" for y, g in n.groupby(n.t.dt.year)))
print("  by direction: " + ", ".join(f"{'buy the low break' if 0 else ''}{k} {g.bp.mean():+.2f}bp ({len(g)})" for k, g in n.groupby(np.where(n.R * n.bp >= 0, 'all', 'all'))))
