"""Doc 384 part 2 - Coil book: a WIDER fixed stop. Registered after part 1 (coil_vol_stop.py) failed and showed why it could not answer the question:
the median signal-bar ATR is 16 points, so the fixed 50 is already about 3 ATR and every volatility-sized variant tried was mostly TIGHTER than 50.
The fills (doc 378) said the stop looked too tight, so the direct test is a wider one. Part 1's tighter stops were worse in order (30 < 36 < 45 < 50),
which is a reason to expect wider to help and is stated here as the prior, not as evidence.
FIXED BEFORE THE RUN (this file committed first). Same book, data, costs, periods and pass mark as part 1.
VARIANTS: stop 60, 75, 100, 125 points; trail unchanged (arms +47, trails 27.5). Control 50.
The ONE variant with the most money after IG on TRAIN (1 Jan 2024 - 30 Nov 2025) is the candidate. PASS: more than the control after IG on TRAIN and
on TEST (1 Dec 2025 - end), AND worst stretch over the whole period no deeper than the control's. Otherwise the stop stays at 50."""
import sys, numpy as np, pandas as pd
sys.path.insert(0, "src/research"); import coil_vol_stop as V
CE = V.CE; NC = V.NC
if __name__ == "__main__":
    m1 = NC.minutes(); b = NC.bars5(m1, "2023-12-15"); F = CE.features(b, -1.0); K = F[F.core != 0]; s = np.zeros(len(F), int); mk = (K.pHTF & K.pR).values
    s[F.index.get_indexer(K.index[mk])] = K.core[mk].values; END = str((b.index[-1] + pd.Timedelta(days=1)).date()); R = {}
    for sd in (50.0, 60.0, 75.0, 100.0, 125.0):
        T = V.simulate(F, s, m1, (lambda d: (lambda a: d))(sd), lambda a: 47.0, lambda a: 27.5); T = T[T.t >= "2024-01-01"].reset_index(drop=True)
        R[sd] = (T, V.stats(T, "2024-01-01", "2025-12-01"), V.stats(T, "2025-12-01", END), V.stats(T, "2024-01-01", END)); tr, te, al = R[sd][1:]
        ig = T.pts - np.where(T.cash, 1.2, 2.2); y = ig.groupby(T.t.dt.year).sum().round(0).astype(int).to_dict(); mth = ig.groupby(T.t.dt.strftime("%Y-%m")).sum()
        print(f"stop {sd:5.0f}: n {al['n']:4d} won {al['won']:.0%} | TRAIN {tr['ig']:+7.0f} | TEST {te['ig']:+7.0f} | ALL {al['ig']:+7.0f} worst stretch {al['dd']:+7.0f} | months up {(mth > 0).sum()}/{len(mth)} | by year {y} | worst trade {T.pts.min():+.0f} | exits {T.how.value_counts().to_dict()}")
        T.to_csv(f"runs/research/coil_wider_stop_{int(sd)}.csv", index=False)
    c = R[50.0]; cand = max((k for k in R if k != 50.0), key=lambda k: R[k][1]["ig"]); x = R[cand]
    ok = x[1]["ig"] > c[1]["ig"] and x[2]["ig"] > c[2]["ig"] and x[3]["dd"] >= c[3]["dd"]
    print(f"\nCANDIDATE (most money on TRAIN): stop {cand:.0f}\n  TRAIN {x[1]['ig']:+.0f} vs control {c[1]['ig']:+.0f} | TEST {x[2]['ig']:+.0f} vs {c[2]['ig']:+.0f} | worst stretch {x[3]['dd']:+.0f} vs {c[3]['dd']:+.0f}\nPASS: {ok}")
