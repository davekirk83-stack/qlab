import pandas as pd, numpy as np, sys; sys.path.insert(0, "src/research")
def load(n):
    d = pd.read_csv(f"data_daily/{n}.csv", index_col=0, parse_dates=True); d.index = pd.to_datetime(d.index, utc=True).tz_localize(None).normalize(); return d[~d.index.duplicated()].dropna()
def run(name, th, lo=0.0):
    d = load(name); ibs = ((d.close - d.low) / (d.high - d.low).replace(0, np.nan)).values; c, h = d.close.values, d.high.values; T = []; i = 200
    while i < len(d) - 1:
        if lo <= ibs[i] < th:
            j = i + 1
            while j < len(d) - 1 and not (c[j] > h[j - 1]) and j - i < 5: j += 1
            T.append((d.index[i], c[j] / c[i] - 1 - 0.0002 - 0.0002 * (d.index[j] - d.index[i]).days, j - i)); i = j
        else: i += 1
    return pd.DataFrame(T, columns=["d", "r", "hold"])
for name in ("SPX", "NDX", "RUT", "DJI", "DAX", "FTSE"):
    print(f"== {name}")
    for th in (0.05, 0.10, 0.15, 0.20, 0.25, 0.30):
        t = run(name, th); a, b = t[t.d < "2013"], t[t.d >= "2013"]; eq = (1 + t.r).cumprod(); dd = (eq / eq.cummax() - 1).min(); yrs = 26.2
        print(f"  IBS < {th:.2f}: n {len(t):4d} ({len(t)/yrs:4.1f}/yr) avg {t.r.mean()*1e4:+6.1f}bp t {t.r.mean()/(t.r.std()/len(t)**.5):+4.1f} won {(t.r>0).mean():.0%} | total {t.r.sum()*100:+6.1f}% ({a.r.sum()*100:+6.1f} / {b.r.sum()*100:+6.1f}) | a year {(eq.iloc[-1]**(1/yrs)-1)*100:+5.2f}% | worst fall {dd*100:+6.1f}% | worst trade {t.r.min()*100:+5.1f}% | days held {t.hold.sum()/ (yrs*252):.0%}")
