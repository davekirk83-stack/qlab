"""Doc 478 (27 Dec 2026) - do the dip trades pay more when the market is volatile, and should the stake follow?  FIXED BEFORE THE RUN.
One hypothesis, with two earlier sightings: doc 348 (live-form IBS on the US Tech 100: +0.68% a trade when ATR was above its median, +0.20% below) and
doc 477 (Russell IBS pays below its 200-day, nothing above; VIX-high entries a little better). If true everywhere it is a sizing rule, not a filter.
TRADES: the base rules of russell_improve.py (IBS: close in bottom 20% of range; RSI4L: above 200-day and RSI(4) < 35; RSI4: the same with < 25), 2010-26,
after 0.04% spread and 0.025% a night. Markets: SPX, NDX, RUT for IBS; SPX, NDX, DJI, RUT, DAX, GOLD for RSI4L and RSI4 (FTSE left out: its opens are not real).
STATE, known at the signal close: HIGH if ATR(20)/close is above its own median of the previous 252 days, else LOW.
SHOWN per book and market: trades, net a trade and t in each state, both halves (2010-18, 2019-26).
MARK: the hypothesis holds for a book if HIGH beats LOW per trade in both halves on the pooled markets AND on at least two-thirds of the single markets (whole period).
IF IT HOLDS, the sizing rule tested is 1.5 units in HIGH and 0.5 in LOW (same average stake if the states are evenly split): sum of net % a year, worst year and
worst trade against 1 unit always. PASS for a DEMO sizing test: more a year in both halves and a worst year no worse than 1.25x the flat stake's.
Also shown, not judged: the same split by the VIX (above its 252-day median) for the US markets."""
import numpy as np, pandas as pd
src = open("src/research/russell_improve.py").read(); exec(src[src.index("import glob"):src.index("D = {m: prep")])
out = []
def P(*a):
    s = " ".join(str(x) for x in a); print(s); out.append(s)
def run4(d):      # RSI4: as RSI4L with the deeper entry
    return run(d, "RSI4L", "R1")
def tag(d, T, book):
    st = (d.atr / d.close); hi = st > st.rolling(252).median().shift(1); v = VIX.reindex(d.index).ffill(); vhi = v > v.rolling(252).median().shift(1)
    sig = pd.DatetimeIndex(T.t) if book == "IBS" else pd.DatetimeIndex([d.index[d.index.get_loc(x) - 1] for x in T.t])
    T = T.copy(); T["hi"] = hi.reindex(sig).values; T["vhi"] = vhi.reindex(sig).values; return T[T.t >= "2010-01-01"]
f = lambda g: f"n {len(g):4d} {g.net.mean():+.3f}" if len(g) else "n    0      "
tt = lambda g: g.net.mean() / g.net.std() * np.sqrt(len(g)) if len(g) > 5 else np.nan
ALL = {}
for book, mk in (("IBS", ["SPX", "NDX", "RUT"]), ("RSI4L", ["SPX", "NDX", "DJI", "RUT", "DAX", "GOLD"]), ("RSI4", ["SPX", "NDX", "DJI", "RUT", "DAX", "GOLD"])):
    P(f"\n===== {book} =====  (net % a trade)"); P("market   HIGH vol                 LOW vol                  | 2010-18 high / low          | 2019-26 high / low          | VIX high / low (US only)")
    Ts = []; wins = 0
    for m in mk:
        d = prep(raw(m)[lambda x: x.index >= "2008-06-01"]); T = tag(d, run4(d) if book == "RSI4" else run(d, book, "I0" if book == "IBS" else "R0"), book); T = T[T.leg == 0]; T["m"] = m; Ts.append(T)
        H, L = T[T.hi == True], T[T.hi == False]; a = T.t < "2019-01-01"; wins += H.net.mean() > L.net.mean()
        vx = f"{f(T[T.vhi == True])} / {f(T[T.vhi == False])}" if m in ("SPX", "NDX", "DJI", "RUT") else ""
        P(f"{m:8s} {f(H)} (t {tt(H):+.1f})   {f(L)} (t {tt(L):+.1f})   | {f(H[a[H.index]])} / {f(L[a[L.index]])} | {f(H[~a[H.index]])} / {f(L[~a[L.index]])} | {vx}")
    X = pd.concat(Ts).reset_index(drop=True); H, L = X[X.hi == True], X[X.hi == False]; a = X.t < "2019-01-01"
    okh = H[a[H.index]].net.mean() > L[a[L.index]].net.mean() and H[~a[H.index]].net.mean() > L[~a[L.index]].net.mean(); ok = okh and wins >= np.ceil(2 * len(mk) / 3)
    P(f"POOLED   {f(H)} (t {tt(H):+.1f})   {f(L)} (t {tt(L):+.1f})   | {f(H[a[H.index]])} / {f(L[a[L.index]])} | {f(H[~a[H.index]])} / {f(L[~a[L.index]])} | markets where HIGH wins: {wins} of {len(mk)} -> hypothesis {'HOLDS' if ok else 'does not hold'}")
    X["w"] = np.where(X.hi == True, 1.5, 0.5); X["y"] = X.t.dt.year
    for lab, col in (("1 unit always", X.net), ("1.5 in HIGH / 0.5 in LOW", X.net * X.w)):
        y = col.groupby(X.y).sum(); P(f"   sizing {lab:26s}: a year 2010-18 {col[a].sum() / 9:+6.1f}, 2019-26 {col[~a].sum() / 8:+6.1f}; worst year {y.min():+6.1f} ({int(y.idxmin())}); worst trade {col.min():+.1f}; losing years {int((y < 0).sum())} of {len(y)}; average stake {X.w.mean() if 'HIGH' in lab else 1:.2f}")
    ALL[book] = ok
P("\nHolds: " + ", ".join(f"{k} {'yes' if v else 'no'}" for k, v in ALL.items()))
open("runs/research/dip_vol_state.txt", "w").write("\n".join(out) + "\n")
