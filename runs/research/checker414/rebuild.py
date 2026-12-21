"""Checker 414 job 2: independent rebuild of the RSI4 / RSI4-any / RSI4-below-200-day test (own code; nothing imported from src/research)."""
import numpy as np, pandas as pd, sys
IDX = "AEX ASX CAC DAX DJI FTSE HSI IBEX KOSPI N225 NDX RUT SMI SPX STOXX50 TSX".split(); US = ["SPX", "NDX"]
COST, FIN, YRS = 0.0003, 0.07, 26.9
def load(m):
    d = pd.read_csv(f"/home/claude/qlab/data_daily/{m}.csv", index_col=0); d.index = pd.to_datetime(d.index, utc=True).tz_convert(None).normalize()
    d = d[~d.index.duplicated(keep="last")][["open", "high", "low", "close"]].astype(float).dropna(); return d[d.index >= "2000-01-01"]
def wilder(c, n):
    ch = c.diff(); u = ch.clip(lower=0).ewm(alpha=1 / n, adjust=False).mean(); dn = (-ch.clip(upper=0)).ewm(alpha=1 / n, adjust=False).mean()
    return 100 - 100 / (1 + u / dn.replace(0, np.nan))
def run(m, cond, fill="close", stop=None, reenter_same_day=False):
    """cond: 'up' | 'any' | 'dn'. fill 'close' = in at the signal close, out at the exit-signal close (the test).
    fill 'open' = the runner: signal on the final close, in at the NEXT open; exit decided on a close, sold at the NEXT open.
    stop = k -> stop k x ATR(20, simple; the runner's) below the entry, hit on the day's low, filled at the stop or at the open if it gaps through."""
    d = load(m); c, o, h, l = d.close.values, d.open.values, d.high.values, d.low.values; idx = d.index
    ma = d.close.rolling(200).mean().values; r = wilder(d.close, 4).values
    tr = np.maximum(d.high - d.low, np.maximum((d.high - d.close.shift()).abs(), (d.low - d.close.shift()).abs())); atr = tr.rolling(20).mean().values
    sig = (r < 25) & ~np.isnan(ma) & {"up": c > ma, "any": np.ones(len(c), bool), "dn": c < ma}[cond]
    out = []; i = 0; n = len(c)
    while i < n - 1:
        if not sig[i]: i += 1; continue
        if fill == "close": ei, ep = i, c[i]
        else: ei, ep = i + 1, o[i + 1]
        sl = ep - stop * atr[i] if stop else -np.inf; xi = xp = None; why = ""
        j = ei + 1 if fill == "close" else ei   # first bar on which the stop can be hit (open entry: the entry day itself)
        held = 0
        while j < n:
            if stop and (j > ei or fill == "open") and l[j] <= sl: xi, xp, why = j, (min(o[j], sl) if j > ei else sl), "stop"; break
            if fill == "close":
                held = j - i
                if r[j] > 55 or held >= 10: xi, xp, why = j, c[j], ("rsi" if r[j] > 55 else "time"); break
            else:
                held = j - ei + 1   # final bars since (and including) the entry day = the runner's p['days']
                if r[j] > 55 or held >= 10:
                    if j + 1 >= n: break
                    # exit at the next open, unless the stop is... (the stop cannot trigger between close and open except by a gap: fill at that open either way)
                    xi, xp, why = j + 1, o[j + 1], ("rsi" if r[j] > 55 else "time"); break
            j += 1
        if xi is None: break
        nights = (idx[xi] - idx[ei]).days
        out.append(dict(mkt=m, sig=idx[i], t=idx[ei], x=idx[xi], r=xp / ep - 1 - COST - FIN * nights / 365, nights=nights, why=why, below=bool(c[i] < ma[i])))
        if fill == "close": i = xi if reenter_same_day else xi + 1
        else: i = xi - 1 if why != "stop" else xi   # runner: after an exit at today's open, yesterday's signal can re-enter at the same open
        i = max(i, ei + (0 if fill == "open" else 1)) if False else i
    return out
def per(t): return "2000-09" if t.year <= 2009 else ("2010-17" if t.year <= 2017 else "2018-26")
def stats(T, lab):
    nm = T.mkt.nunique(); eq = T.groupby(T.t.dt.to_period("M")).r.sum() / nm; cum = eq.cumsum(); dd = (cum - np.maximum(cum.cummax(), 0)).min()
    pp = " | ".join(f"{p} {1e4*g.r.mean():+.0f}bp ({len(g)})" for p, g in T.groupby(T.t.map(per)))
    T2 = T.sort_values("t"); run_ = mx = 0; cl = 0.0; mcl = 0.0
    for v in T2.r:
        if v <= 0: run_ += 1; cl += v; mx = max(mx, run_); mcl = min(mcl, cl)
        else: run_ = 0; cl = 0.0
    return f"{lab:34s} {len(T):5d} tr avg {1e4*T.r.mean():+6.1f}bp win {100*(T.r>0).mean():.0f}% | {100*T.r.sum()/nm/YRS:+.2f}%/yr/mkt worst fall {100*dd:.1f}% worst trade {100*T.r.min():.1f}% | {pp} | longest losing run {mx} ({100*mcl:.1f}%)"
if __name__ == "__main__":
    L = []; P = lambda s="": (L.append(s), print(s))
    def book(cond, mk, **k): return pd.DataFrame([t for m in mk for t in run(m, cond, **k)])
    P("A. REPRODUCTION (fills at the close, no stop)")
    for cond, nm in (("up", "RSI4 (above 200d)"), ("any", "RSI4 no 200d condition"), ("dn", "RSI4 below 200d only")):
        P(stats(book(cond, IDX), nm + " all 16")); P(stats(book(cond, US), nm + " S&P+Nasdaq"))
    P(); P("B. RUNNER MECHANICS, S&P+Nasdaq, below-200d book (signal on final close; in and out at the NEXT open; stop k x ATR20 from entry)")
    for lab, k in (("close fills, no stop (test)", dict()), ("next-open fills, no stop", dict(fill="open")), ("next-open fills, 3 ATR stop", dict(fill="open", stop=3)),
                   ("close fills, 3 ATR stop", dict(stop=3)), ("next-open fills, 2 ATR stop", dict(fill="open", stop=2)), ("next-open fills, 5 ATR stop", dict(fill="open", stop=5))):
        T = book("dn", US, **k); P(stats(T, lab) + (f" | stopped {int((T.why=='stop').sum())} avg {1e4*T[T.why=='stop'].r.mean():+.0f}bp" if "stop" in k else ""))
    P("   same, all 16:")
    for lab, k in (("close fills, no stop", dict()), ("next-open fills, 3 ATR stop", dict(fill="open", stop=3))): P(stats(book("dn", IDX, **k), lab))
    P("   live RSI4 (above 200d) S&P+Nasdaq for comparison:")
    for lab, k in (("close fills, no stop", dict()), ("next-open fills, 3 ATR stop", dict(fill="open", stop=3))): P(stats(book("up", US, **k), lab))
    P(); P("C. DEPENDENCE ON THE CRASH YEARS, S&P+Nasdaq below-200d")
    for lab, k in (("close/no stop", dict()), ("runner (open, 3 ATR)", dict(fill="open", stop=3))):
        T = book("dn", US, **k); y = T.t.dt.year
        for nm_, mask in (("all", y > 0), ("2008-09 only", y.isin([2008, 2009])), ("2020 only", y == 2020), ("2022 only", y == 2022), ("2008-09+2020+2022", y.isin([2008, 2009, 2020, 2022])), ("without 2008-09, 2020, 2022", ~y.isin([2008, 2009, 2020, 2022])), ("2000-02 only", y.isin([2000, 2001, 2002])), ("without 2000-02", ~y.isin([2000, 2001, 2002]))):
            g = T[mask]; se = g.r.std() / len(g) ** .5 if len(g) > 1 else np.nan
            P(f"  {lab:22s} {nm_:28s} {len(g):4d} tr avg {1e4*g.r.mean():+6.1f}bp sum {100*g.r.sum():+6.1f}% win {100*(g.r>0).mean():.0f}% t {g.r.mean()/se:+.2f}")
    P(); P("D. YEAR BY YEAR, S&P+Nasdaq below-200d (trades, sum of trade returns %; close/no stop || runner open + 3 ATR stop)")
    A = book("dn", US); B = book("dn", US, fill="open", stop=3)
    ya = A.groupby(A.t.dt.year).r.agg(["count", "sum", "min"]); yb = B.groupby(B.t.dt.year).r.agg(["count", "sum", "min"])
    for y in sorted(set(ya.index) | set(yb.index)):
        a = ya.loc[y] if y in ya.index else None; b = yb.loc[y] if y in yb.index else None
        P(f"  {y}  " + (f"{int(a['count']):3d} tr {100*a['sum']:+6.1f}% worst {100*a['min']:+5.1f}%" if a is not None else " " * 30) + "  ||  " + (f"{int(b['count']):3d} tr {100*b['sum']:+6.1f}% worst {100*b['min']:+5.1f}%" if b is not None else ""))
    P(f"  years with trades {len(ya)}, positive years {(ya['sum']>0).sum()} (close) ; {len(yb)}, {(yb['sum']>0).sum()} (runner)")
    for nm_, m in (("SPX", ["SPX"]), ("NDX", ["NDX"])): P(stats(book("dn", m), f"  {nm_} alone close/no stop")); P(stats(book("dn", m, fill="open", stop=3), f"  {nm_} alone runner"))
    P(); P("E. WORST RUNS, S&P+Nasdaq below-200d (both markets' trades in entry order)")
    for lab, T in (("close/no stop", A), ("runner", B)):
        T = T.sort_values("t").reset_index(drop=True); best = (0, 0, 0, 0.0); s = None
        for i, v in enumerate(T.r):
            if v <= 0:
                s = i if s is None else s
                if i - s + 1 > best[0]: best = (i - s + 1, s, i, T.r[s:i + 1].sum())
            else: s = None
        P(f"  {lab:14s} longest run of losers {best[0]} trades, {T.t[best[1]].date()} to {T.x[best[2]].date()}, sum {100*best[3]:.1f}% | worst 5 trades: " + ", ".join(f"{r.mkt} {r.t.date()} {100*r.r:+.1f}%" for r in T.nsmallest(5, "r").itertuples()))
        cum = T.set_index("x").sort_index().r.cumsum() / 2; dd = cum - cum.cummax(); P(f"  {lab:14s} trade-by-trade equity (each market half weight): worst fall {100*dd.min():.1f}% ending {dd.idxmin().date()}")
    open("/home/claude/qlab/runs/research/checker414/rebuild.txt", "w").write("\n".join(L) + "\n")
