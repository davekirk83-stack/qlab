import sys; sys.path.insert(0, "/home/claude/qlab/runs/research/checker523"); sys.dont_write_bytecode = True
from eng import *
A_, B_ = "2024", "2026"; YRS = 2 + 335 / 366  # 1 Jan 2024 - 30 Nov 2026
D5 = {c: load5(c).loc[A_:B_] for c in COINS}; D = {c: to15(D5[c]) for c in COINS}; PP = {c: prep(D[c]) for c in COINS}
def allc(maskf=lambda P: P["g"] >= 0.02, **kw): return pd.concat([run(PP[c], maskf(PP[c]), **kw).assign(coin=c) for c in COINS], ignore_index=True)
def sec(s): print("\n" + "=" * 8 + " " + s, flush=True)
J = allc(); print("base judged:", st(J))
# ---------------- 2 look-ahead / timing facts
sec("2 TIMING")
print("  fills where the next bar OPENED below the bid (would be a taker fill, charged 0% by owner):", int((J.Oj < J.bid).sum()), "of", len(J), "| mean r of those", round(J[J.Oj < J.bid].r.mean(), 3) if (J.Oj < J.bid).any() else None)
print("  bid below signal close in every trade:", bool((J.bid < J.Ci).all()), "| mean distance signal close -> bid %.2f%%, median %.2f%%" % (((J.Ci / J.bid - 1) * 100).mean(), ((J.Ci / J.bid - 1) * 100).median()), "| mean A %.3f%% | signal close above VWAP in %.0f%% of trades" % (J.A.mean() * 100, (J.Ci > J.vwi).mean() * 100))
# independent recomputation of VWAP/A/gain at random signal bars straight from the 5m data up to the signal close only
rng = np.random.default_rng(1); S = J.sample(40, random_state=1); mx = 0
for r_ in S.itertuples():
    b = D5[r_.coin]; ts = D[r_.coin].index[r_.i]; end = ts + pd.Timedelta(minutes=15); h = b[(b.index < end)]; h15 = to15(h) if False else h.resample("15min").agg({"o": "first", "h": "max", "l": "min", "c": "last", "v": "sum"}).dropna()
    dd = h15[h15.index.normalize() == ts.normalize()]; vw = ((dd.h + dd.l + dd.c) / 3 * dd.v).sum() / dd.v.sum(); a = ((h15.h - h15.l) / h15.c).iloc[-96:].mean(); bid = vw * (1 - 2.5 * a); mx = max(mx, abs(bid / r_.bid - 1))
print("  bid recomputed from data truncated at the signal close, 40 random trades: max relative difference", mx)
# ---------------- 3 fill realism
sec("3a ADVERSE SELECTION AT THE FILL (15m fill bar)")
J["pen"] = (J.bid / J.Lj - 1) * 100; J["crel"] = (J.Cj / J.e - 1) * 100
print("  how far below the bid the fill bar traded: mean %.2f%%, median %.2f%%, 25th pct %.2f%%, 75th %.2f%% | in units of A: median %.2f" % (J.pen.mean(), J.pen.median(), J.pen.quantile(.25), J.pen.quantile(.75), (J.pen / 100 / J.A).median()))
print("  fill bar close v entry: mean %+.2f%%, median %+.2f%% | closed below entry %.0f%% of fills | closed above entry %.0f%%" % (J.crel.mean(), J.crel.median(), (J.crel < 0).mean() * 100, (J.crel > 0).mean() * 100))
for lo, hi in ((0, .05), (.05, .1), (.1, .2), (.2, .3), (.3, .5), (.5, 1), (1, 99)):
    g = J[(J.pen >= lo) & (J.pen < hi)]; print(f"   traded {lo:.2f}-{hi:.2f}% through the bid: {len(g):4d} trades | mean r {g.r.mean():+.3f}% | won {(g.r > 0).mean():3.0%} | total {g.r.sum():+6.1f}%")
sec("3b/3e STRICTER FILL RULES (fill at the bid only if the bar trades X through it)")
for th in (0, .0005, .001, .002, .003, .005):
    T = allc(through=th); print(f"  through {th * 100:.2f}%: {st(T)} | by year " + " ".join(f"{y}:{g.r.sum():+.0f}" for y, g in T.groupby(T.t.dt.year)) + f" | coins up {(T.groupby('coin').r.sum() > 0).sum()}/10", flush=True)
sec("3d EXIT VARIANTS")
T = allc(exit="mkt"); print("  exit at market (taker 0.14%) at the close of the first bar that closes above VWAP:", st(T), "| by year " + " ".join(f"{y}:{g.r.sum():+.0f}" for y, g in T.groupby(T.t.dt.year))); print("     by exit: " + " | ".join(f"{k}: {len(g)} at {g.r.mean():+.2f}%" for k, g in T.groupby("why")))
T3 = allc(exit="mkt", through=.003); print("  market exit AND 0.3% through fill:", st(T3))
# gap-through share of VWAP exits: exit price above the resting level = open above prior VWAP
cnt = 0; tot = 0; one = 0
for c in COINS:
    P = PP[c]; g = J[(J.coin == c) & (J.why == "vwap")]
    for r_ in g.itertuples():
        k = r_.i + 1 + r_.bars; tot += 1; cnt += P["O"][k] > P["vw"][k - 1]; one += r_.bars == 1
print(f"  VWAP exits: {tot}; of which the exit bar OPENED above the resting sell (owner gives the open, 0% fee): {cnt}; exits on the very next bar after the fill: {one}")
# the sell level is the previous bar's VWAP, but in the very next bar after the fill it is vw[fill bar] - check how exit level compares with a FIXED sell at the signal-bar VWAP
