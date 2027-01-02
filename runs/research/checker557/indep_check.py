"""Checker 557 - independent check of the exit-wait claim. No use of src/engine or NMWait.
Takes the live-rule (B0) trade list runs/research/nm_exit_fixes_base_trades.csv and my own 5-minute bars from data_alpaca/QQQ_1m.csv.gz.
For every 'stop' exit that is not a reversal, re-prices the exit under the wait rule and under placebos."""
import math, numpy as np, pandas as pd, warnings; warnings.filterwarnings("ignore")
x = pd.read_csv("data_alpaca/QQQ_1m.csv.gz", index_col=0); x.index = pd.to_datetime(x.index, utc=True, format="ISO8601")
ny = x.index.tz_convert("America/New_York"); mins = ny.hour * 60 + ny.minute
x = x[(mins >= 570) & (mins < 960)]
b = x.resample("5min", label="left", closed="left").agg({"open": "first", "high": "max", "low": "min", "close": "last"}).dropna()
O, C, T = b.open.values, b.close.values, b.index; pos = {t: i for i, t in enumerate(T)}
day = np.array(T.tz_convert("America/New_York").date)
t = pd.read_csv("runs/research/nm_exit_fixes_base_trades.csv"); t["entry_t"] = pd.to_datetime(t.entry_t, utc=True); t["exit_t"] = pd.to_datetime(t.exit_t, utc=True)
HS = 0.87 / 1e4 / 2
nxt_entry = dict(zip(t.entry_t, t.side))
rows = []; chk = []
for r in t.itertuples():
    if r.why != "stop": continue
    j = pos.get(r.exit_t)                                  # bar whose OPEN was the live-rule fill; decision bar = j-1
    if j is None: continue
    chk.append(abs(r.exit - O[j] * (1 - r.side * HS)) / r.exit)   # does the trade list's exit equal my bar's open less half the spread?
    rev = r.exit_t in nxt_entry and nxt_entry[r.exit_t] == -r.side
    if rev: continue
    d = j - 1; s = r.side; res = dict(exit_t=r.exit_t, side=s, base=O[j])
    def fill(k):                                           # signal on the close of bar d+k -> fill at the open of bar d+k+1 (same day), else that bar's close
        q = d + k + 1
        return O[q] if q < len(O) and day[q] == day[d] else C[d + k]
    for cap in (1, 2, 3):
        k = next((k for k in range(1, cap + 1) if (C[d + k] - C[d + k - 1]) * s > 0), cap); res[f"W{cap*5}"] = fill(k); res[f"k{cap*5}"] = k
        ka = next((k for k in range(1, cap + 1) if (C[d + k] - C[d + k - 1]) * s < 0), cap); res[f"ADV{cap*5}"] = fill(ka)   # placebo: leave on the first bar AGAINST
        res[f"D{cap*5}"] = fill(cap)                       # placebo: plain delay
    k = next((k for k in range(1, 4) if (C[d + k] - C[d + k - 1]) * s > 0), 3)
    q = d + k + 2; res["W15_late5"] = O[q] if q < len(O) and day[q] == day[d] else C[d + k + 1] if day[d + k + 1] == day[d] else C[d + k]   # fill one whole bar late
    # one-minute-late fill: the open of the 2nd 1-minute bar after the signal bar's close
    tt = T[d + k] + pd.Timedelta(minutes=6); res["W15_late1"] = float(x.open.asof(tt)) if tt in x.index else res["W15"]
    res["entry"] = r.entry; res["size"] = r.size; res["eq0"] = r.equity - r.pnl
    rows.append(res)
R = pd.DataFrame(rows); R["d"] = R.exit_t.dt.tz_convert("America/New_York").dt.tz_localize(None).dt.normalize()
print(f"stop exits {int((t.why=='stop').sum())}, of which waited (no reversal) {len(R)}; trade-list exit vs my 5-min open less half spread: max rel diff {max(chk):.2e}")
nd = b.index.tz_convert('America/New_York').normalize().nunique(); yrs = nd / 252
days = pd.DatetimeIndex(sorted(set(b.index.tz_convert("America/New_York").tz_localize(None).normalize())))
print(f"sessions {nd}")
print("W15: exit on bar +1/+2/+3:", R.k15.value_counts().sort_index().to_dict())
def line(col, lab):
    g = R.side * (R[col] - R.base) * (1 - 0) * R["size"] / R.eq0            # gain as a fraction of equity (spread identical in both, cancels)
    dly = g.groupby(R.d).sum().reindex(days).fillna(0.0)
    ann = dly.mean() * 252 * 100; tt = dly.mean() / dly.std() * math.sqrt(len(dly))
    h1 = dly[dly.index < "2021-01-01"].mean() * 252 * 100; h2 = dly[dly.index >= "2021-01-01"].mean() * 252 * 100; ho = dly[dly.index >= "2024-05-01"].mean() * 252 * 100
    yr = (dly.groupby(dly.index.year).sum() * 100)
    bp = (R.side * (R[col] - R.base) / R.base).mean() * 1e4
    top = g.sort_values(ascending=False); top10 = top.head(10).sum() / g.sum() if g.sum() else float("nan")
    print(f"{lab:34s} {ann:+.2f}%/yr  t {tt:+.2f}  2016-20 {h1:+.2f}  2021-26 {h2:+.2f}  May24+ {ho:+.2f}  per waited exit {bp:+.2f}bp  win {float((g>0).mean()):.2f}  top-10 exits = {top10:.0%} of gain | years+ {int((yr>0).sum())}/{len(yr)} | " + " ".join(f"{y}:{v:+.1f}" for y, v in yr.items()))
    return dly
for col, lab in (("W5", "wait cap 5"), ("W10", "wait cap 10"), ("W15", "wait cap 15 (the proposal)"), ("W15_late1", "W15, fill 1 minute late"), ("W15_late5", "W15, fill one 5-min bar late"),
                 ("D5", "placebo: plain delay 5"), ("D10", "placebo: plain delay 10"), ("D15", "placebo: plain delay 15"), ("ADV15", "placebo: leave on first bar AGAINST, cap 15")):
    dly = line(col, lab)
    if col == "W15": keep = dly
# by side and a bootstrap of the year-level result
g = R.side * (R.W15 - R.base) * R["size"] / R.eq0
print("W15 by side (sum % of equity):", {int(s): round(float(v) * 100, 1) for s, v in g.groupby(R.side).sum().items()}, "| n", R.side.value_counts().to_dict())
rng = np.random.default_rng(7); v = keep.values; bs = [v[rng.integers(0, len(v), len(v))].mean() * 252 * 100 for _ in range(4000)]
print(f"W15 bootstrap of the annual gain: 5% {np.percentile(bs,5):+.2f}  median {np.median(bs):+.2f}  95% {np.percentile(bs,95):+.2f}  share below zero {np.mean(np.array(bs)<0):.3f}")
