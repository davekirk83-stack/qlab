from common import *
import warnings; warnings.filterwarnings("ignore")
out = []
def P(*a):
    s = " ".join(str(x) for x in a); print(s, flush=True); out.append(s)
def candles(S, cost=C1, tm=1.375, sm=1.125, by_count=False, bar=1):
    rows = []; per = 30 // bar
    for day, m, D in S:
        o, h, l, c = D[:4]
        if by_count: nb = len(c) // per; ix = np.arange(0, (nb + 1) * per, per)
        else: nb = 13; ix = np.searchsorted(m, np.arange(0, 420, 30))
        for b in range(1, nb - 1):
            a0, a1, a2 = ix[b - 1], ix[b], ix[b + 1]
            if a2 >= len(c) or a1 - a0 < 2 or a2 - a1 < 2: continue
            po, pc, co, cc = o[a0], c[a1 - 1], o[a1], c[a2 - 1]; rg = h[a1:a2].max() - l[a1:a2].min()
            if rg <= 0: continue
            col = int(np.sign(cc - co)); eng = col != 0 and col == -np.sign(pc - po) and max(co, cc) >= max(po, pc) and min(co, cc) <= min(po, pc); e = o[a2]
            rl = fast(D, a2, 1, e, e - sm * rg, e + tm * rg, None, cost)[0] * 1e4; rs = fast(D, a2, -1, e, e + sm * rg, e - tm * rg, None, cost)[0] * 1e4
            rows.append((day, day.year, day.weekday(), b, rg / co, col, eng, rl, rs, (c[-1] / e - 1) * 1e4))
    X = pd.DataFrame(rows, columns=["day", "y", "wd", "b", "rg", "col", "eng", "rl", "rs", "toclose"]); X["with_"] = np.where(X.col == 1, X.rl, X.rs); X["wdside"] = np.where(X.wd == 0, 1, -1); X["wdret"] = np.where(X.wd == 0, X.rl, X.rs); return X
def ln(lab, df, col): 
    d = df.rename(columns={col: "bp"}); P(f"  {lab:64s} {fmt(summ(d))}")
q = load_alpaca("QQQ"); Q = [(day, m, mkD(o, h, l, c)) for day, m, o, h, l, c, v, ok in days_cash(q) if ok]
X = candles(Q); F = (X.rg >= .005) & (X.rg <= .03); E = X[X.eng & F]; pub = E[E.col == E.wdside]
P("P4 on QQQ, my code (30-minute candles on the clock):"); ln("engulfing, range 0.5-3%, both sides", E, "with_"); ln("engulfing, published weekday sides (Mon long, Tue-Fri short)", pub, "with_")
Xc = candles(Q, by_count=True); Ec = Xc[Xc.eng & (Xc.rg >= .005) & (Xc.rg <= .03)]; pc_ = Ec[Ec.col == Ec.wdside]
ln("same but candles cut by BAR COUNT as the proposer did", pc_, "with_")
nfull = sum(1 for d_, m, D in Q if len(D[0]) == 390); P(f"  (sessions with all 390 one-minute bars: {nfull} of {len(Q)}; on the rest, bar-count candles drift off the clock)")
m1 = pub.set_index(["day", "b"]).with_; m2 = pc_.set_index(["day", "b"]).with_; common = m1.index.intersection(m2.index)
P(f"  trades in both lists {len(common)}; only on-the-clock {len(m1)-len(common)} (mean {m1.drop(common).mean():+.1f}bp); only bar-count {len(m2)-len(common)} (mean {m2.drop(common).mean():+.1f}bp); same-trade mean {m1[common].mean():+.2f} vs {m2[common].mean():+.2f}")
P("\n by weekday and side (engulfing, range 0.5-3%, QQQ, on the clock): n, bp per trade, t")
for wd, nm in enumerate(["Mon", "Tue", "Wed", "Thu", "Fri"]):
    g = E[E.wd == wd]; a = g[g.col == 1].with_; b = g[g.col == -1].with_
    P(f"   {nm}: long (bullish engulfing) n {len(a):3d} {a.mean():+6.1f}bp t {tstat(a):+.1f} | short (bearish engulfing) n {len(b):3d} {b.mean():+6.1f}bp t {tstat(b):+.1f}")
ln("all bullish engulfing (long), any day", E[E.col == 1], "with_"); ln("all bearish engulfing (short), any day", E[E.col == -1], "with_")
ln("OPPOSITE of the published sides (Mon short, Tue-Fri long)", E[E.col == -E.wdside], "with_")
ln("published sides, Monday longs only", pub[pub.wd == 0], "with_"); ln("published sides, Tue-Fri shorts only", pub[pub.wd > 0], "with_")
ln("published sides, NO range filter", X[X.eng & (X.col == X.wdside)], "with_"); ln("published sides, range under 0.5% only", X[X.eng & (X.col == X.wdside) & (X.rg < .005)], "with_"); ln("published sides, range 0.3-3%", X[X.eng & (X.col == X.wdside) & (X.rg >= .003) & (X.rg <= .03)], "with_"); ln("published sides, range 0.4-3%", X[X.eng & (X.col == X.wdside) & (X.rg >= .004) & (X.rg <= .03)], "with_"); ln("published sides, range 0.6-3%", X[X.eng & (X.col == X.wdside) & (X.rg >= .006) & (X.rg <= .03)], "with_")
P("  by year (published sides): " + " | ".join(f"{y} {g.with_.mean():+.1f} n{len(g)}" for y, g in pub.groupby("y")))
ln("published sides excluding 2022", pub[pub.y != 2022], "with_"); ln("published sides, 2022 only", pub[pub.y == 2022], "with_")
ln("published sides, candles ending by 12:00", pub[pub.b <= 4], "with_"); ln("published sides, candles ending after 12:00", pub[pub.b > 4], "with_")
bs = np.array([pub.with_.sample(len(pub), replace=True, random_state=i).mean() for i in range(2000)]); P(f"  bootstrap 95% interval for the published-sides mean: {np.percentile(bs,2.5):+.1f} to {np.percentile(bs,97.5):+.1f}bp")
# clustering: several signals on one day
dd = pub.groupby("day").with_.sum().reset_index(); dd["y"] = dd.day.dt.year; P(f"  days with a trade {len(dd)} (trades {len(pub)}); t on daily sums {tstat(dd.with_):+.2f}")
# ---------- placebo
P("\n PLACEBO (QQQ): is it the engulfing pattern?")
pool_all = X[F & ~X.eng]; ln("ANY non-engulfing candle of range 0.5-3%, traded in the weekday side", pool_all, "wdret")
pool_col = X[F & ~X.eng & (X.col == X.wdside)]; ln("non-engulfing candle 0.5-3% whose COLOUR matches the weekday side", pool_col, "wdret")
ln("non-engulfing 0.5-3%, Tue-Fri shorts after ANY candle", pool_all[pool_all.wd > 0], "wdret"); ln("non-engulfing 0.5-3%, Monday longs after ANY candle", pool_all[pool_all.wd == 0], "wdret")
ln("ALL 0.5-3% candles: trade WITH the candle colour (momentum)", X[F & (X.col != 0)], "with_"); ln("ALL 0.5-3% candles Tue-Fri: short regardless", X[F & (X.wd > 0)], "rs"); ln("ALL 0.5-3% candles Monday: long regardless", X[F & (X.wd == 0)], "rl")
rng = np.random.default_rng(535); real = pub.with_.mean()
for lab, pool in (("random non-engulfing candles of range 0.5-3%, same weekday side, matched by year and Mon / Tue-Fri", pool_all), ("same, and the candle's colour must match the side (down candles Tue-Fri, up candles Mon)", pool_col)):
    key = lambda d: d.y.astype(str) + "_" + (d.wd == 0).astype(str); gp = {k: g.wdret.values for k, g in pool.groupby(key(pool))}; need = pub.groupby(key(pub)).size(); ms = []
    for _ in range(500):
        x = np.concatenate([rng.choice(gp[k], size=n_, replace=len(gp.get(k, [])) < n_) for k, n_ in need.items() if k in gp]); ms.append(x.mean())
    ms = np.array(ms); P(f"  {lab}:\n     real {real:+.2f}bp; placebo mean {ms.mean():+.2f}, sd {ms.std():.2f}, 95th pct {np.percentile(ms,95):+.2f}; share of 500 placebos >= real {(ms>=real).mean():.3f}")
# ---------- other markets
P("\n OTHER MARKETS (published weekday sides, range 0.5-3%, same target/stop; also range scaled to the market's own volatility):")
qmed = X.rg.median()
def other(lab, S):
    Y = candles(S); sc = Y.rg.median() / qmed
    for nm, lo, hi in (("0.5-3%", .005, .03), (f"scaled {.005*sc:.2%}-{.03*sc:.2%}", .005 * sc, .03 * sc)):
        e = Y[Y.eng & (Y.rg >= lo) & (Y.rg <= hi)]; ln(f"{lab} | {nm} | published sides", e[e.col == e.wdside], "with_"); ln(f"{lab} | {nm} | both sides", e, "with_")
for sym in ("SPY", "IWM"):
    d = load_alpaca(sym); other(f"{sym} 1m 2016-26", [(day, m, mkD(o, h, l, c)) for day, m, o, h, l, c, v, ok in days_cash(d) if ok])
for sym, lab in (("USATECHIDXUSD", "Dukas Nasdaq CFD 2020-26 (same index)"), ("USA500IDXUSD", "Dukas S&P CFD 2020-26"), ("USA30IDXUSD", "Dukas Dow CFD 2020-26"), ("USSC2000IDXUSD", "Dukas Russell CFD 2020-26")):
    d = load_dukas(sym); other(lab, [(day, m, mkD(o, h, l, c)) for day, m, o, h, l, c in sessions(d, 570, 390, 0) if day.weekday() < 5 and len(c) >= 370 and m[0] == 0])
ln("QQQ 2020-26 only, published sides (for comparison with the CFDs)", pub[pub.y >= 2020], "with_")
# neighbours of target/stop
P("\n neighbours of the exit (QQQ, published sides, range 0.5-3%): target x stop multiples of the candle range")
for tm, sm in ((1.0, 1.0), (1.375, 1.125), (1.5, 1.0), (2.0, 1.0), (1.0, 1.5), (0.75, 0.75)):
    Z = candles(Q, tm=tm, sm=sm); z = Z[Z.eng & (Z.rg >= .005) & (Z.rg <= .03)]; ln(f"target {tm} / stop {sm}", z[z.col == z.wdside], "with_")
z = pub.copy(); z["tc"] = z.wdside * z.toclose - 2 * C1 * 1e4; ln("no target or stop: hold to the close", z, "tc")
open(HERE + "out_s6.txt", "w").write("\n".join(out))
