"""Doc 286 repairs: before calling a market weak, try (1) trend filter (own close vs 200-session mean), (2) per-market percentile
threshold (RSI2 in its own bottom 5%/10%), (3) hold to first close above the 5-session mean (S3-style; funding per night),
(4) ex-2020 (oil's negative-price year), (5) US-led signal for markets that close after New York (Asia): US500 RSI2<10 at the
previous US close -> buy the Asian close that follows, sell its next open."""
import warnings; warnings.filterwarnings("ignore")
import sys, os, glob, numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import overnight_xasset as O
def load(instr):
    fs = sorted(glob.glob(f"data_dukas/{instr}_1m.csv.gz") + glob.glob(f"data_dukas/{instr}_20[0-9][0-9]_1m.csv.gz") + glob.glob(f"data_dukas/{instr}_fill_1m.csv.gz"))
    if not fs: return None
    x = pd.concat([pd.read_csv(f, index_col=0, parse_dates=True) for f in fs]); return x[~x.index.duplicated(keep="last")].sort_index()
def st(r, idx):
    r = pd.Series(np.asarray(r, float), index=idx)
    if len(r) < 15: return dict(n=len(r))
    h = len(r) // 2; y = r.groupby(r.index.year).sum()
    return dict(n=len(r), net_bp=round(r.mean(), 1), h1=round(r[:h].mean(), 1), h2=round(r[h:].mean(), 1), win=round((r > 0).mean(), 2), t=round(r.mean() / r.std() * np.sqrt(len(r)), 2), yrs=f"{(y > 0).sum()}/{len(y)}")
def hold_ma5(S, m, spr, fund):
    """enter at close on signal days, exit at first session close above the 5-session mean (max 10), funding per night"""
    c = S.c.values; ma = S.c.rolling(5).mean().values; d = S.index; out = []; i = 0; idx = []
    sig = np.asarray(m)
    while i < len(S) - 1:
        if sig[i]:
            j = i + 1
            while j < len(S) - 1 and c[j] <= ma[j] and j - i < 10: j += 1
            nights = (d[j] - d[i]).days; out.append((c[j] / c[i] - 1 - (spr + fund * nights) / 1e4) * 1e4); idx.append(d[i]); i = j + 1
        else: i += 1
    return out, pd.DatetimeIndex(idx)
if __name__ == "__main__":
    rows = []; spx = None
    for instr in O.M:
        x = load(instr)
        if x is None: continue
        lab, tz, cl, op, spr, fund = O.M[instr]; _, S = O.run(instr, x)
        S["ma200"] = S.c.rolling(200, min_periods=150).mean(); S["p05"] = S.rsi2.rolling(500, min_periods=250).quantile(0.05).shift(); S["p10"] = S.rsi2.rolling(500, min_periods=250).quantile(0.10).shift()
        if instr == "USA500IDXUSD": spx = S[["rsi2"]].copy()
        r = lambda m: S.net[m & S.ok] * 1e4
        tests = {"R10 (base)": S.rsi2 < 10, "R10 + above 200": (S.rsi2 < 10) & (S.c > S.ma200), "R10 + below 200": (S.rsi2 < 10) & (S.c <= S.ma200),
                 "own bottom 5%": S.rsi2 < S.p05, "own bottom 10%": S.rsi2 < S.p10, "R10 ex-2020": (S.rsi2 < 10) & (S.index.year > 2020)}
        for k, m in tests.items(): rows.append(dict(market=lab, test=k, **st(r(m), S.index[m & S.ok])))
        o, ix = hold_ma5(S, S.rsi2 < 10, spr, fund); rows.append(dict(market=lab, test="R10 hold to close > 5-day mean", **st(o, ix)))
        o, ix = hold_ma5(S, (S.rsi2 < 10) & (S.c > S.ma200), spr, fund); rows.append(dict(market=lab, test="R10 + above 200, hold to > 5-day mean", **st(o, ix)))
        if tz.startswith(("Asia", "Australia")) and spx is not None:
            # US close of calendar day D-1 (NY) happens before the Asian session of day D; use the latest US session strictly before D
            u = (spx.rsi2.reindex(S.index - pd.Timedelta(days=1), method="ffill").values < 10) & S.ok.values
            rows.append(dict(market=lab, test="US-led: US500 R10 last night", **st(r(u), S.index[u])))
    R = pd.DataFrame(rows); R.to_csv("runs/research/overnight_repair.csv", index=False); pd.set_option("display.width", 250)
    print(R.to_string(index=False))
