import sys; sys.path.insert(0, "/home/claude/qlab/runs/research/checker523"); sys.dont_write_bytecode = True
from eng import *
A_, B_ = "2024", "2026"; YRS = 2 + 335 / 366
D = {c: to15(load5(c).loc[A_:B_]) for c in COINS}; PP = {c: prep(D[c]) for c in COINS}
def allc(maskf=lambda P: P["g"] >= 0.02, **kw): return pd.concat([run(PP[c], maskf(PP[c]), **kw).assign(coin=c) for c in COINS], ignore_index=True)
def sec(s): print("\n" + "=" * 8 + " " + s, flush=True)
def yr(T): return " ".join(f"{y}:{g.r.mean():+.3f}({len(g)})" for y, g in T.groupby(T.t.dt.year))
J = allc(); print("base judged:", st(J))
sec("4 CONTROLS (2024-26, same bid depth 2.5A under VWAP, same exit)")
ALL = allc(lambda P: np.ones(len(P["C"]), bool)); ALL["hold"] = (ALL.eod / ALL.e - 1 - TAK) * 100
print("  ALL days regardless of gain:", st(ALL), "| per year", yr(ALL))
Z = allc(lambda P: (P["g"] > 0) & (P["g"] < 0.02)); print("  days up 0-2%:               ", st(Z), "| per year", yr(Z))
N = allc(lambda P: P["g"] <= 0); print("  days not up (<=0):          ", st(N), "| per year", yr(N))
print("  days up >=2% (the rule):    ", st(J), "| per year", yr(J))
print("  inside the ALL-days run, by how far the day was up at the signal (one position per coin):")
for lo, hi in ((-99, -2), (-2, 0), (0, 1), (1, 2), (2, 4), (4, 8), (8, 999)):
    g = ALL[(ALL.dayup >= lo) & (ALL.dayup < hi)]; print(f"    day {lo:+d}..{hi:+d}%: {len(g):5d} | rule exit {g.r.mean():+.3f}% | got back to VWAP {(g.why == 'vwap').mean():3.0%} | if simply held to day end {g.hold.mean():+.3f}% | by year (rule exit) {yr(g)}")
print("  plain fact, all bars that fall 2.5A under VWAP (ALL-days run): back to VWAP by day end %.0f%%, mean with rule exit %+.3f%%, held to day end %+.3f%%" % ((ALL.why == "vwap").mean() * 100, ALL.r.mean(), ALL.hold.mean()))
from math import sqrt
def welch(a, b): return (a.mean() - b.mean()) / sqrt(a.var() / len(a) + b.var() / len(b))
print("  up>=2%% minus 0-2%%: %+.3f%% a trade (Welch t %.2f) | up>=2%% minus not-up: %+.3f%% (t %.2f)" % (J.r.mean() - Z.r.mean(), welch(J.r, Z.r), J.r.mean() - N.r.mean(), welch(J.r, N.r)))
for y in (2024, 2025, 2026):
    a, b, c_ = J[J.t.dt.year == y].r, Z[Z.t.dt.year == y].r, N[N.t.dt.year == y].r; print(f"    {y}: up>=2% {a.mean():+.3f} ({len(a)}) | 0-2% {b.mean():+.3f} ({len(b)}) | not up {c_.mean():+.3f} ({len(c_)}) | diff v 0-2% t {welch(a, b):+.2f}, v not-up t {welch(a, c_):+.2f}")
# matched on size of drop (signal close -> bid, in A units) and on volatility
for T, nm in ((J, "up>=2%"), (Z, "0-2%"), (N, "not up")): T["drop"] = (T.Ci / T.bid - 1) / T.A
print("  matched on the size of the one-bar drop needed (signal close to bid, in bar-ranges A):")
for lo, hi in ((0, 1), (1, 2), (2, 3), (3, 99)):
    print(f"    drop {lo}-{hi}A: " + " | ".join(f"{nm} {T[(T['drop'] >= lo) & (T['drop'] < hi)].r.mean():+.3f}% ({((T['drop'] >= lo) & (T['drop'] < hi)).sum()})" for T, nm in ((J, "up>=2%"), (Z, "0-2%"), (N, "not up"))))
U = allc(entry="under"); print("  up>=2% days, buy the close of ANY bar under VWAP (no dip needed, 0 cost entry), same exit:", st(U), "| per year", yr(U))
rs = []
for s in range(30):
    rng = np.random.default_rng(s); T = pd.concat([run(PP[c], PP[c]["g"] >= 0.02, entry="under", rng=rng, p=0.05).assign(coin=c) for c in COINS]); rs.append((len(T), T.r.mean()))
rs = np.array(rs); print("  up>=2%% days, RANDOM bar under VWAP (5%% chance each eligible bar, 30 seeds): mean trades %.0f, mean r %+.3f%% (range %+.3f..%+.3f)" % (rs[:, 0].mean(), rs[:, 1].mean(), rs[:, 1].min(), rs[:, 1].max()))
sec("5 ROBUSTNESS (frozen rule, 2024-26)")
print("  per coin: " + " | ".join(f"{c} {g.r.mean():+.3f}% ({len(g)}, total {g.r.sum():+.0f})" for c, g in J.groupby("coin", sort=False)))
print("  per year: " + " | ".join(f"{y} {g.r.mean():+.3f}% ({len(g)}, total {g.r.sum():+.0f}, won {(g.r > 0).mean():.0%})" for y, g in J.groupby(J.t.dt.year)))
J["half"] = J.t.dt.year.astype(str) + "H" + ((J.t.dt.month > 6) + 1).astype(str); print("  per half-year: " + " | ".join(f"{h} {g.r.sum():+.0f}% ({len(g)}, {g.r.mean():+.2f})" for h, g in J.groupby("half")))
m = J.set_index("t").r.resample("ME").sum(); bm = m.idxmax(); print("  months: %d, positive %d | best month %s %+.0f%% | worst month %s %+.0f%%" % (len(m), (m > 0).sum(), str(bm)[:7], m.max(), str(m.idxmin())[:7], m.min()))
X = J[~((J.t.dt.year == bm.year) & (J.t.dt.month == bm.month))]; print("  leave out the best month:", st(X)); m2 = m.sort_values(ascending=False); print("  top 3 months: " + ", ".join(f"{str(k)[:7]} {v:+.0f}" for k, v in m2.head(3).items()) + " | sum of the other %d months %+.0f%%" % (len(m) - 3, m2.iloc[3:].sum()))
bc = J.groupby("coin").r.sum().idxmax(); print(f"  leave out the best coin ({bc}):", st(J[J.coin != bc])); print("  leave out 2024 (2025-26 only):", st(J[J.t.dt.year > 2024]))
print("  neighbours of the frozen version on 2024-26 (sensitivity only):")
for gain in (0.015, 0.02, 0.03):
    for depth in (2.0, 2.5, 3.0):
        T = allc(lambda P, g=gain: P["g"] >= g, depth=depth); print(f"    up {gain:.1%} depth {depth}: {st(T)} | per year " + " ".join(f"{y}:{g.r.sum():+.0f}" for y, g in T.groupby(T.t.dt.year)), flush=True)
dd = J.groupby(J.t.dt.normalize()).r.agg(["sum", "size", "mean"]); print("  clustering: %d trades on %d distinct days, in %d distinct fill bars; days with 3+ coins filled: %d (carrying %d trades, total %+.0f%%)" % (len(J), len(dd), J.t.nunique(), (dd["size"] >= 3).sum(), dd[dd["size"] >= 3]["size"].sum(), dd[dd["size"] >= 3]["sum"].sum()))
print("    day-level: mean of daily totals %+.3f%%, t over days %.2f | mean of daily means %+.3f%%, t %.2f | days positive %.0f%%" % (dd["sum"].mean(), dd["sum"].mean() / dd["sum"].std() * len(dd) ** .5, dd["mean"].mean(), dd["mean"].mean() / dd["mean"].std() * len(dd) ** .5, (dd["sum"] > 0).mean() * 100))
s_ = dd["sum"].sort_values(ascending=False); print("    best 5 days carry %+.0f%% of the %+.0f%% total; best 10 days %+.0f%%; worst 5 days %+.0f%%: " % (s_.head(5).sum(), s_.sum(), s_.head(10).sum(), s_.tail(5).sum()) + ", ".join(f"{str(k)[:10]} {v:+.0f}({int(dd.loc[k, 'size'])})" for k, v in s_.head(5).items()))
w = J.set_index("t").r.resample("W").agg(["sum", "size"]); rng = np.random.default_rng(7); S, Nn = w["sum"].values, w["size"].values; ix = rng.integers(0, len(w), (20000, len(w))); bm_ = S[ix].sum(1) / np.maximum(Nn[ix].sum(1), 1)
print("  bootstrap by week (20000 draws, %d weeks, %d with trades): mean a trade %+.3f%%, 5%%-95%% range %+.3f..%+.3f, P(mean<=0) = %.3f" % (len(w), (Nn > 0).sum(), J.r.mean(), np.quantile(bm_, .05), np.quantile(bm_, .95), (bm_ <= 0).mean()))
for nm, T in (("2025-26 only", J[J.t.dt.year > 2024]),):
    w = T.set_index("t").r.resample("W").agg(["sum", "size"]); S, Nn = w["sum"].values, w["size"].values; ix = rng.integers(0, len(w), (20000, len(w))); b_ = S[ix].sum(1) / np.maximum(Nn[ix].sum(1), 1); print(f"    {nm}: mean {T.r.mean():+.3f}%, P(mean<=0) = {(b_ <= 0).mean():.3f}")
sec("6 TAIL")
print("  worst 6 trades:\n" + J.sort_values("r").head(6)[["coin", "t", "dayup", "r", "why", "bars"]].to_string(index=False))
print("  worst days, all coins together (sum of trade %; pot at 1/10 each = sum/10):\n" + dd.sort_values("sum").head(5).assign(pot=lambda x: x["sum"] / 10).to_string())
print("  worst months (sum of trade %; pot = /10): " + ", ".join(f"{str(k)[:7]} {v:+.0f}% (pot {v / 10:+.1f}%)" for k, v in m.sort_values().head(4).items()))
for hs in (4, 6, 8, 10):
    for hf in (True, False):
        T = allc(hard=hs, hard_first=hf); print(f"  hard resting stop {hs}A below entry ({'stop first when both in a bar' if hf else 'VWAP first when both in a bar'}): {st(T)} | stops {(T.why == 'hard').sum()} at {T[T.why == 'hard'].r.mean():+.2f}% | worst trade {T.r.min():+.1f}% | worst day {T.groupby(T.t.dt.normalize()).r.sum().min():+.0f}% | by year " + " ".join(f"{y}:{g.r.sum():+.0f}" for y, g in T.groupby(T.t.dt.year)), flush=True)
T = allc(stopk=0); print("  no stop at all:", st(T), "| worst trade %+.1f%%" % T.r.min())
print("  mean stop distance 12A = %.1f%% of price (median %.1f%%); 6A = %.1f%%" % ((J.A * 12 * 100).mean(), (J.A * 12 * 100).median(), (J.A * 600).mean()))
sec("7 ECONOMICS (10% of the pot per position, no compounding inside a day)")
print("  trades a year %.0f (2024 %d, 2025 %d, 2026 to 30 Nov %d) | mean hold %.0f min, median %.0f min | mean %+.3f%% a trade, median %+.3f%%" % (len(J) / YRS, *(int((J.t.dt.year == y).sum()) for y in (2024, 2025, 2026)), J.bars.mean() * 15, J.bars.median() * 15, J.r.mean(), J.r.median()))
pot = dd["sum"] / 10; cum = pot.cumsum(); ddn = (cum - cum.cummax()).min(); eq = (1 + pot / 100).cumprod(); ddc = (eq / eq.cummax() - 1).min() * 100
print("  pot: total %+.1f%% over %.2f years = %+.1f%% a year simple (compounded %+.1f%% a year) | by year " % (pot.sum(), YRS, pot.sum() / YRS, (eq.iloc[-1] ** (1 / YRS) - 1) * 100) + " ".join(f"{y}:{v:+.1f}%" for y, v in pot.groupby(pot.index.year).sum().items()) + " | worst fall peak-to-trough %.1f%% (compounded %.1f%%), from %s to %s | worst day %+.1f%% (%s)" % (ddn, ddc, str(cum[:(cum - cum.cummax()).idxmin()].idxmax())[:10], str((cum - cum.cummax()).idxmin())[:10], pot.min(), str(pot.idxmin())[:10]))
print("  since the peak of the pot curve (%s): %+.1f%%" % (str(cum.idxmax())[:10], cum.iloc[-1] - cum.max()))
# concurrency
ev = []
for r_ in J.itertuples(): ev += [(r_.t, 1), (r_.t + pd.Timedelta(minutes=15 * (r_.bars + 1)), -1)]
ev.sort(); cur = mx = 0
for _, x in ev: cur += x; mx = max(mx, cur)
print("  most positions open at once:", mx, "| time in market per coin about %.1f%%" % (J.bars.add(1).sum() * 15 / (YRS * 365.25 * 1440 * 10) * 100))
# proxy for overlap with dip-bid ladders: 24h low made within 6 hours before/at the fill
k6 = kf = 0
for c in COINS:
    P = PP[c]; L = P["L"]
    for r_ in J[J.coin == c].itertuples():
        j = r_.i + 1; w_ = L[max(0, j - 95): j + 1]; am = len(w_) - 1 - int(np.argmin(w_)); k6 += am <= 24; kf += am == 0
print("  entered within 6 hours of the low of the trailing 24h: %d of %d (%.0f%%) | the fill bar itself made the 24h low: %d (%.0f%%)" % (k6, len(J), k6 / len(J) * 100, kf, kf / len(J) * 100))
