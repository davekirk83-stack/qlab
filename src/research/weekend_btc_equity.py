"""Doc 533 A - weekend crypto move vs Monday equity session (original; not in docs).
WHY: Bitcoin is the only liquid risk asset that trades all weekend. Equity cash markets are shut Fri close -> Mon open, so weekend news / risk appetite shows first
in BTC. Cash indices catch up at the Monday open (the gap); the question is whether they catch up FULLY at the open or keep going the same way through the day
(slow money: funds that can only act in cash hours). Account: IG spread bet on US Tech 100 / US 500 / Germany 40, one session, no overnight funding.
RULE (fixed before the run): S = BTC return from Friday 21:00 UTC (open of that hourly bar) to Monday signal time (open of bar): 13:00 UTC for NDX/SPX
(before both summer and winter US opens), 06:00 UTC for DAX (before both summer and winter opens). If S >= +K go long the index at the Monday cash open (daily open),
if S <= -K go short; exit same-day close. K = 1.5%. K = 0 and 3% reported as sensitivity, NOT picked from. Cost round trip: NDX/SPX 1.5bp, DAX 2.0bp (assumed).
Monday must exist in the index daily file (holiday Mondays skipped). BTC: Coinbase hourly 2018-2019, Binance 5m resampled to hourly 2020-2026 (open price of the bar).
TRAIN (where first looked) = NDX 2018-2022. VERDICT = NDX 2023-Nov 2026 and, on markets never run, SPX and DAX over 2018-2026 (both halves).
PASS MARKS: M1 NDX TEST mean net > 0 with n >= 30 and positive in 2023-24 and 2025-26. M2 SPX and DAX pooled 2018-26 mean net > 0 and positive in both halves.
M3 mechanism: corr(S, Monday gap) > 0 and the open->close return also positively related to S (slope > 0). M4 permutation p < 0.05 (shuffle S across Mondays, 5000).
Report money first: n, win, mean net bp, total, by year, worst trade, then t. Not passing M4 does not by itself close it (fewer than ~100 trades)."""
import numpy as np, pandas as pd
rng = np.random.default_rng(1)
cb = pd.read_csv("data_long/btc_cb_1h_2018_2020.csv", index_col=0, parse_dates=True)["open"]
b = pd.read_csv("data_binance/BTCUSDT_5m.csv.gz"); b.index = pd.to_datetime(b.t, unit="ms", utc=True)
bh = b["o"].resample("1h").first().dropna()
btc = pd.concat([cb["2018-01-01":"2019-12-31 23:00"], bh["2020-01-01":]]); btc = btc[~btc.index.duplicated()]
def load(m):
    d = pd.read_csv(f"data_daily/{m}.csv", index_col=0); d.index = pd.to_datetime(d.index, utc=True).tz_localize(None).normalize(); return d
def build(m, hour, cost):
    d = load(m); rows = []
    for dt in d.index[(d.index.dayofweek == 0) & (d.index >= "2018-01-08")]:
        fri = dt - pd.Timedelta(days=3); t0 = fri + pd.Timedelta(hours=21); t1 = dt + pd.Timedelta(hours=hour)
        t0 = t0.tz_localize("UTC"); t1 = t1.tz_localize("UTC")
        if t0 not in btc.index or t1 not in btc.index: continue
        prev = d.index[d.index < dt]
        if len(prev) == 0 or (dt - prev[-1]).days > 4: continue
        S = btc[t1] / btc[t0] - 1; gap = d.open[dt] / d.close[prev[-1]] - 1; oc = d.close[dt] / d.open[dt] - 1
        rows.append(dict(date=dt, S=S, gap=gap, oc=oc))
    r = pd.DataFrame(rows).set_index("date"); r["cost"] = cost; return r
def trades(r, K):
    sgn = np.where(r.S >= K, 1, np.where(r.S <= -K, -1, 0)) if K > 0 else np.sign(r.S).astype(int)
    x = pd.Series(sgn * r.oc - np.where(sgn != 0, r.cost, 0), index=r.index); return x[sgn != 0], sgn
def rep(x, lab):
    if len(x) < 3: print(f"   {lab}: n {len(x)}"); return
    y = (x.groupby(x.index.year).sum() * 1e4).round(0).astype(int).to_dict()
    print(f"   {lab}: n {len(x)} win {(x>0).mean()*100:.0f}% mean {x.mean()*1e4:+.1f}bp total {x.sum()*100:+.1f}% worst {x.min()*1e4:+.0f}bp t {x.mean()/x.std()*np.sqrt(len(x)):.2f} | by year(bp) {y}")
R = {m: build(m, h, c) for m, h, c in (("NDX", 13, 1.5e-4), ("SPX", 13, 1.5e-4), ("DAX", 6, 2.0e-4))}
for K in (0.015, 0.0, 0.03):
    print(f"=== K = {K*100:.1f}% {'(REGISTERED)' if K == 0.015 else '(sensitivity only)'}")
    for m, r in R.items():
        for lab, sl in (("2018-22", slice("2018", "2022")), ("2023-26", slice("2023", "2026")), ("2023-24", slice("2023", "2024")), ("2025-26", slice("2025", "2026")), ("2018-26", slice("2018", "2026"))):
            x, _ = trades(r.loc[sl], K); rep(x, f"{m} {lab}")
print("=== mechanism (all Mondays 2018-26): corr(S,gap) and slope of open->close on S")
for m, r in R.items():
    sl = np.polyfit(r.S, r.oc, 1)[0]; print(f"   {m}: n {len(r)} corr(S,gap) {np.corrcoef(r.S, r.gap)[0,1]:+.3f} corr(S,oc) {np.corrcoef(r.S, r.oc)[0,1]:+.3f} slope oc on S {sl:+.4f} | TEST 2023-26 corr(S,oc) {np.corrcoef(r.loc['2023':].S, r.loc['2023':].oc)[0,1]:+.3f}")
print("=== permutation (K=1.5%, NDX 2023-26 and SPX+DAX 2018-26 pooled)")
def perm(rs, K, n=5000):
    def stat(S_list):
        tot = []; 
        for r, S in zip(rs, S_list):
            sg = np.where(S >= K, 1, np.where(S <= -K, -1, 0)); tot.append(sg * r.oc.values - np.where(sg != 0, r.cost.values, 0))
        z = np.concatenate(tot); k = np.concatenate([np.where(S >= K, 1, np.where(S <= -K, 1, 0)) for S in S_list]).astype(bool)
        return z[k].mean() if k.any() else 0
    obs = stat([r.S.values for r in rs]); c = 0
    for _ in range(n):
        if stat([rng.permutation(r.S.values) for r in rs]) >= obs: c += 1
    return obs, (c + 1) / (n + 1)
for lab, rs in (("NDX 2023-26", [R["NDX"].loc["2023":]]), ("SPX+DAX 2018-26", [R["SPX"], R["DAX"]])):
    o, p = perm(rs, 0.015); print(f"   {lab}: observed mean net {o*1e4:+.1f}bp  p {p:.3f}")
