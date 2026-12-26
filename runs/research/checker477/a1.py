# checker 477 part A: own code, per-share calendars
import glob, os, sys, numpy as np, pandas as pd
sys.dont_write_bytecode = True
R = "/home/claude/qlab/"; O = R + "runs/research/checker477/"
rows = []; bigmoves = []; meta = []
for f in sorted(glob.glob(R + "data_stocks/*.csv.gz")):
    s = os.path.basename(f)[:-7]; d = pd.read_csv(f, index_col=0, parse_dates=True); d.columns = [c.lower() for c in d.columns]
    d = d[d.close > 0]; d = d[~d.index.duplicated()]
    meta.append((s, len(d), d.index[0], d.index[-1], d.close.iloc[-1], (d.volume <= 0).mean(), (d.close == d.close.shift(1)).mean()))
    if len(d) < 600: continue
    c, h, l, v, o = d.close.values, d.high.values, d.low.values, d.volume.values, d.open.values; n = len(c); S = pd.Series
    r1 = np.r_[np.nan, c[1:] / c[:-1] - 1]
    for i in np.where(np.abs(r1) > 0.35)[0]: bigmoves.append((s, d.index[i], r1[i], c[i - 1], c[i], r1[i + 1] if i + 1 < n else np.nan, v[i]))
    cs = S(c); ma = cs.rolling(200).mean().values
    hi252p = cs.rolling(252).max().shift(1).values; lo252p = cs.rolling(252).min().shift(1).values
    rngp = (S(h).rolling(126).max() / S(l).rolling(126).min() - 1).shift(1).values
    v50p = S(v).rolling(50).mean().shift(1).values
    U1 = (c > hi252p) & (rngp < 0.30) & (v >= 1.5 * v50p)
    U1nr = (c > hi252p) & (v >= 1.5 * v50p)          # no range condition
    c20 = cs.shift(20).values; lo252_20 = cs.rolling(252).min().shift(20).values
    U3 = (c / c20 - 1 >= 0.25) & (c20 <= 1.10 * lo252_20)
    D2 = (c < lo252p) & (v >= 1.5 * v50p)
    below = (cs < ma).astype(float).rolling(126).sum().shift(1).values; above = (cs > ma).astype(float).rolling(126).sum().shift(1).values
    pc = cs.shift(1).values; pma = np.r_[np.nan, ma[:-1]]
    U2 = (c > ma) & (pc <= pma) & (below >= 120); D1 = (c < ma) & (pc >= pma) & (above >= 120)
    mom = cs.shift(21).values / cs.shift(252).values - 1
    lr = np.log(cs).diff(); vol60 = lr.rolling(60).std().values
    def fw(k, base): 
        x = np.full(n, np.nan); x[:n - k] = c[k:] / base[:n - k] - 1; return x
    f63 = fw(63, c)
    f_no = np.full(n, np.nan); f_no[:n - 64] = c[64:] / o[1:n - 63] - 1      # next open -> close 63 days later
    f_nc = np.full(n, np.nan); f_nc[:n - 64] = c[64:] / c[1:n - 63] - 1      # next close
    # largest abs one-day move inside the forward window
    ar = S(np.abs(r1)); mxin = ar[::-1].rolling(63, min_periods=1).max()[::-1].shift(-1).values
    rows.append(pd.DataFrame(dict(sym=s, t=d.index, i=np.arange(n), c=c, f63=f63, f_no=f_no, f_nc=f_nc, U1=U1, U1nr=U1nr, U2=U2, U3=U3, D1=D1, D2=D2, mom=mom, ab=c > ma, vol60=vol60, rng=rngp, mxin=mxin)))
X = pd.concat(rows, ignore_index=True); X["uk"] = X.sym.str.endswith(".L")
M = pd.DataFrame(meta, columns=["sym", "n", "first", "last", "lastclose", "zerovol", "flat"]); M.to_csv(O + "meta.csv", index=False)
B = pd.DataFrame(bigmoves, columns=["sym", "t", "r", "c0", "c1", "rnext", "vol"]); B.to_csv(O + "bigmoves.csv", index=False)
X.to_pickle(O + "X.pkl")
print(len(X), X.sym.nunique(), "short<600:", (M.n < 600).sum(), "start after 2006:", (M["first"] > "2006-01-01").sum(), "last before Dec 2026:", (M["last"] < "2026-12-01").sum())
print("big one-day moves >35%:", len(B)); print(B.reindex(B.r.abs().sort_values(ascending=False).index).head(40).to_string())
