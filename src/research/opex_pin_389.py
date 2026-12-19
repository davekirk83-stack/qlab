"""389C OPTION-EXPIRY PIN: price is pulled toward the round strike on monthly expiry day (original angle; IG index spread bet, held from the previous close to the expiry close).
RULES AND PASS MARKS FIXED BEFORE THE RUN (19 Dec 2026).

WHERE IT CAME FROM / WHY (before testing): doc 193 showed expiry-Friday ranges are ~5-8% smaller than other days, a "pin". It never asked WHERE the price settles. The forced party
is the options dealer: the market's open interest piles up at round strikes, dealers who sold those options hedge by buying dips and selling rallies around the strike
(positive gamma), so price drifts to the strike into the close and sticks. If so, the previous close's gap to the nearest round strike should predict the move to the expiry close.
Honest prior: the pull is a small fraction of a normal day's range, so costs matter; the test is whether any is left.
RULES
  Markets: SPX (primary, data_daily/SPX.csv, strike grid G=50 points) and NDX (unseen confirmation, G=250). Expiry day = third Friday of each month (if it is not a trading day
  in the data, the prior trading day). Signal day = the trading day before it; X = its close; K = nearest multiple of G; dir = sign(K - X) (zero distance: skip).
  Trade: at the signal-day close, in direction dir, exit at the expiry-day close. Return = dir x (C_exp / C_sig - 1) - 0.03% (spread plus one night's funding).
  Placebo: the same rule on every other signal-day/next-day pair that is NOT an expiry day (the strike pull should be absent).
  Pin measure (descriptive): mean |C_exp - K| / G on expiry days against mean |C_next - K| / G on non-expiry days from the same start distance bucket.
  TRAIN 2000-2012, TEST 2013-2026 (TESTa 2013-2019, TESTb 2020-2026). Sensitivity (reported, not selected): G=25 and G=100 on SPX; only trades with |K-X|/G >= 0.2.
PASS MARKS (SPX, verdict on TEST):
  M1 MONEY: mean net per trade > 0 in TRAIN, TEST, TESTa and TESTb.
  M2 SPECIFIC: expiry mean minus placebo mean > 0 in TRAIN and TEST; and NDX expiry mean net > 0 in TEST (confirmation on a market with its own grid).
  M3 (info only): t of the mean in TEST; hit rate; worst trade.
"""
import numpy as np, pandas as pd
def load(m):
    d = pd.read_csv(f"data_daily/{m}.csv", index_col=0); d.index = pd.to_datetime(d.index, utc=True).tz_localize(None).normalize(); return d.close[~d.index.duplicated()].dropna()
def third_fridays(idx):
    out = []
    for (y, mth), g in pd.Series(idx, index=idx).groupby([idx.year, idx.month]):
        fr = [d for d in pd.date_range(f"{y}-{mth:02d}-01", periods=31, freq="D") if d.month == mth and d.weekday() == 4]
        if len(fr) < 3: continue
        t = fr[2]
        if t in idx: out.append(t)
        else:
            prv = idx[idx < t]
            if len(prv): out.append(prv[-1])
    return set(out)
def run(m, G, minfrac=0.0):
    C = load(m); idx = C.index; ex = third_fridays(idx); rows = []
    for i in range(1, len(idx)):
        X = C.iloc[i - 1]; K = round(X / G) * G; dist = K - X
        if dist == 0 or abs(dist) / G < minfrac: continue
        d = np.sign(dist); ret = d * (C.iloc[i] / X - 1) - 0.0003
        pin = abs(C.iloc[i] - K) / G; pin0 = abs(dist) / G
        rows.append((idx[i], idx[i] in ex, ret, pin, pin0))
    return pd.DataFrame(rows, columns=["d", "ex", "net", "pin", "pin0"]).set_index("d")
P = {"TRAIN": ("2000-01-01", "2013-01-01"), "TEST": ("2013-01-01", "2027-01-01"), "TESTa": ("2013-01-01", "2020-01-01"), "TESTb": ("2020-01-01", "2027-01-01")}
def rep(m, G, minfrac=0.0, verbose=True):
    D = run(m, G, minfrac); res = {}
    for lab, (a, b) in P.items():
        x = D[(D.index >= a) & (D.index < b)]; e = x[x.ex]; p = x[~x.ex]
        t = e.net.mean() / e.net.std() * np.sqrt(len(e)) if len(e) > 2 else np.nan
        res[lab] = (e.net.mean() * 1e4, p.net.mean() * 1e4)
        if verbose: print(f"{m} G={G} minfrac={minfrac} {lab:6s} expiry n{len(e):3d} mean {e.net.mean()*1e4:+6.1f}bp hit {100*(e.net>0).mean():4.0f}% worst {e.net.min()*100:5.2f}% t {t:5.2f} | placebo n{len(p):5d} {p.net.mean()*1e4:+5.1f}bp | pin end-dist/start-dist expiry {e.pin.mean()/e.pin0.mean():.3f} other {p.pin.mean()/p.pin0.mean():.3f}")
    return res
if __name__ == "__main__":
    r = rep("SPX", 50); n = rep("NDX", 250)
    m1 = all(r[k][0] > 0 for k in P); m2 = r["TRAIN"][0] > r["TRAIN"][1] and r["TEST"][0] > r["TEST"][1] and n["TEST"][0] > 0
    print(f"M1 money {'PASS' if m1 else 'FAIL'} | M2 specific {'PASS' if m2 else 'FAIL'}")
    print("--- sensitivity (reported only)"); rep("SPX", 25); rep("SPX", 100); rep("SPX", 50, 0.2)
