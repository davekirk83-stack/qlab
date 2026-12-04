"""Doc 319 - NEW BOOK SEARCH: CROSS-MARKET LEAD-LAG, 19 Dukascopy markets, 1-min, 2020-Nov 2026 (DK 3 Dec 17:54 "Total freedom. Any market."; 4 Dec 00:10 "Do both").
For every ordered pair (A, B), A != B: signal = sign of A's return over UTC hour h; trade B over hour h+1 (open of its first 1-min bar to close of its last) in that direction (or opposite if the TRAIN mean says so).
Only UTC hours 07-20 (no daily-break / reopen hours: lesson of doc 318); both hours need >= 50 of 60 1-min bars in BOTH markets, otherwise skipped. Weekdays only.
Round-trip cost per trade, DOUBLE the doc 318 levels: indices 3.0bp, FX 2.0, XAU 3.0, XAG 6.0, oil 6.0, BTC 10.0 (charged on B).
TRAIN 2020-2023: pair QUALIFIES if |t| >= 3.5 (pooled over its hours) and net mean (direction x mean - cost of B) > 0. TEST 2024-Nov 2026: VALIDATES if net mean > 0 and t (train direction) >= 2.
Trials ~342, chance validations ~0. PASS (fixed now): >= 3 validated pairs AND equal-weight book of validated pairs TEST Sharpe >= 1.0 (daily sum of per-trade net bp) AND positive in >= 2 of 3 test years. Else FAIL."""
import warnings; warnings.filterwarnings("ignore")
import glob, numpy as np, pandas as pd
COST = {"AUDUSD": 2.0, "EURUSD": 2.0, "GBPUSD": 2.0, "USDJPY": 2.0, "XAUUSD": 3.0, "XAGUSD": 6.0, "BRENTCMDUSD": 6.0, "LIGHTCMDUSD": 6.0, "BTCUSD": 10.0}
mk = sorted({f.split("/")[-1].split("_")[0] for f in glob.glob("data_dukas/*_1m.csv.gz")})
H = {}
for m in mk:
    fs = sorted(glob.glob(f"data_dukas/{m}_20*_1m.csv.gz")) or sorted(glob.glob(f"data_dukas/{m}_*1m.csv.gz"))
    d = pd.concat([pd.read_csv(f, usecols=["ts", "open", "close"], parse_dates=["ts"]) for f in fs]).drop_duplicates("ts").set_index("ts").sort_index()
    d = d[(d.index >= "2020-01-01") & d.index.dayofweek.isin(range(5))]
    g = d.resample("60min").agg({"open": "first", "close": "last"}); g["n"] = d.open.resample("60min").count(); g = g[g.n >= 50]
    H[m] = ((g.close / g.open - 1) * 1e4)
print("markets", len(H), flush=True)
rows = []; ser = {}
for a in H:
    for b in H:
        if a == b: continue
        A = H[a]; B = H[b]; nxt = pd.Series(B.values, index=B.index - pd.Timedelta(hours=1))      # B's NEXT-hour return aligned to A's hour
        x = pd.concat([A.rename("a"), nxt.rename("b")], axis=1).dropna(); x = x[(x.index.hour >= 7) & (x.index.hour <= 19) & (x.a != 0)]
        tr = x[x.index < "2024-01-01"]; te = x[x.index >= "2024-01-01"]
        if len(tr) < 1000 or len(te) < 500: continue
        sig_tr = np.sign(tr.a) * tr.b; sig_te = np.sign(te.a) * te.b; t = sig_tr.mean() / sig_tr.std() * np.sqrt(len(sig_tr)); dr = np.sign(t); c = COST.get(b, 3.0)
        ntr = dr * sig_tr.mean() - c; nte = dr * sig_te.mean() - c; tte = dr * sig_te.mean() / sig_te.std() * np.sqrt(len(sig_te))
        rows.append((a, b, t, ntr, nte, tte, len(tr), len(te)))
        if abs(t) >= 3.5 and ntr > 0: ser[(a, b)] = (dr * np.sign(x.a) * x.b - c)
R = pd.DataFrame(rows, columns=["lead", "follow", "train_t", "train_net", "test_net", "test_t", "ntr", "nte"])
print("pairs", len(R), "| |train t|>=3.5:", (R.train_t.abs() >= 3.5).sum(), "| qualified:", len(ser))
q = R[(R.train_t.abs() >= 3.5) & (R.train_net > 0)].copy(); q["valid"] = (q.test_net > 0) & (q.test_t >= 2)
print(q.sort_values("train_t", key=abs, ascending=False).round(2).to_string(index=False)); v = q[q.valid]; print("\nVALIDATED:", len(v))
ok = False
if len(v):
    B_ = pd.concat([ser[(r.lead, r.follow)].groupby(ser[(r.lead, r.follow)].index.normalize()).sum() for r in v.itertuples()], axis=1).fillna(0).mean(axis=1); T = B_[B_.index >= "2024-01-01"]
    sh = T.mean() / T.std() * np.sqrt(252); y = T.groupby(T.index.year).sum(); print(f"book TEST Sharpe {sh:.2f} mean {T.mean():.2f}bp/day by year bp {y.round(0).to_dict()}"); ok = len(v) >= 3 and sh >= 1.0 and (y > 0).sum() >= 2
print("PRE-REGISTERED VERDICT:", "PASS" if ok else "FAIL")
