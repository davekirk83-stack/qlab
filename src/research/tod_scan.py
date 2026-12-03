"""Doc 318 - NEW BOOK: TIME-OF-DAY DRIFT SCAN, 19 Dukascopy markets, 1-min, 2020-Nov 2026 (DK 3 Dec 17:54 "Keep making new books. Total freedom. Any market.").
Slot = UTC half-hour; slot return = close of its last 1-min bar / open of its first - 1 (weekdays only, Mon-Fri). Direction = sign of the TRAIN mean. 19 markets x 48 slots = 912 trials.
Round-trip cost (bp, pre-set by class): indices 1.5, FX majors 1.0, XAU 1.5, XAG 3.0, oil 3.0, BTC 5.0.
TRAIN 2020-2023: a slot QUALIFIES if |t| >= 3 and net mean (direction x mean - cost) > 0. TEST 2024-Nov 2026: a qualified slot VALIDATES if net mean > 0 and t (in the train direction) >= 2.
Chance: ~912 x P(|t|>=3 train) x P(t>=2 test, same sign) ~ 0.06 false validations expected.
PASS (fixed now): >= 3 validated slots AND equal-weight book of validated slots TEST Sharpe >= 1.0 (daily, net of cost) AND positive in >= 2 of the 3 test years. Else FAIL."""
import warnings; warnings.filterwarnings("ignore")
import glob, numpy as np, pandas as pd
COST = {"AUDUSD": 1.0, "EURUSD": 1.0, "GBPUSD": 1.0, "USDJPY": 1.0, "XAUUSD": 1.5, "XAGUSD": 3.0, "BRENTCMDUSD": 3.0, "LIGHTCMDUSD": 3.0, "BTCUSD": 5.0}
mk = sorted({f.split("/")[-1].split("_")[0] for f in glob.glob("data_dukas/*_1m.csv.gz")})
rows = []; series = {}
for m in mk:
    fs = sorted(glob.glob(f"data_dukas/{m}_20*_1m.csv.gz")) or sorted(glob.glob(f"data_dukas/{m}_*1m.csv.gz"))
    d = pd.concat([pd.read_csv(f, usecols=["ts", "open", "close"], parse_dates=["ts"]) for f in fs]).drop_duplicates("ts").set_index("ts").sort_index()
    d = d[(d.index >= "2020-01-01") & d.index.dayofweek.isin(range(5))]
    g = d.resample("30min").agg({"open": "first", "close": "last"}).dropna(); g["r"] = (g.close / g.open - 1) * 1e4
    g["slot"] = g.index.hour * 2 + g.index.minute // 30; g["day"] = g.index.normalize(); cost = COST.get(m, 1.5)
    for s, x in g.groupby("slot"):
        tr = x[x.index < "2024-01-01"].r; te = x[x.index >= "2024-01-01"].r
        if len(tr) < 400 or len(te) < 200: continue
        t = tr.mean() / tr.std() * np.sqrt(len(tr)); dr = np.sign(tr.mean())
        net_tr = dr * tr.mean() - cost; rows.append((m, s, t, net_tr, dr * te.mean() - cost, dr * te.mean() / te.std() * np.sqrt(len(te)) if te.std() > 0 else 0, len(tr), len(te)))
        if abs(t) >= 3 and net_tr > 0: series[(m, s)] = (dr * x.r - cost).groupby(x.day).sum()
R = pd.DataFrame(rows, columns=["market", "slot", "train_t", "train_net", "test_net", "test_t", "ntr", "nte"])
print("trials", len(R), "| |train t|>=3:", (R.train_t.abs() >= 3).sum(), "| qualified:", len(series))
q = R[(R.train_t.abs() >= 3) & (R.train_net > 0)].copy(); q["valid"] = (q.test_net > 0) & (q.test_t >= 2)
print(q.sort_values("train_t", key=abs, ascending=False).round(2).to_string(index=False))
v = q[q.valid]; print("\nVALIDATED:", len(v))
if len(v):
    B = pd.concat([series[(r.market, r.slot)] for r in v.itertuples()], axis=1).fillna(0).mean(axis=1); T = B[B.index >= "2024-01-01"]
    sh = T.mean() / T.std() * np.sqrt(252); y = T.groupby(T.index.year).sum()
    print(f"book (equal weight of validated slots) TEST Sharpe {sh:.2f}  mean {T.mean():.2f}bp/day  by year bp {y.round(0).to_dict()}")
    ok = len(v) >= 3 and sh >= 1.0 and (y > 0).sum() >= 2
else: ok = False
print("PRE-REGISTERED VERDICT:", "PASS" if ok else "FAIL")
