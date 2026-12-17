"""Doc 386 - Coil book: a limit of three trades a day instead of five. DK 17 Dec 19:36: "What do you think then? Stick to 3?"
Found by looking (doc 385): on 2024-Nov 2026 the 4th and 5th trades of a day lost 2,691 points while the first three made 5,389. That period is used up.
FIXED BEFORE THE RUN (this file committed first). The same live book (his inputs, price only, gates on, stop 50 / arm 47 / trail 27.5), complete bars,
IG spread 1.2 cash / 2.2 otherwise, on 1 Jan 2020 - 31 Dec 2023, a period the finding did not come from.
Run with the cap at 5 (control) and at 3. Also print the cap-5 run by trade number in the day.
PASS (cap 3 goes onto the DEMO book; live only on DK's word): on 2020-23 the cap-3 book makes more after IG than the cap-5 book, AND in at least 3 of
the 4 years, AND the 4th and 5th trades of the cap-5 run are negative in total. Note: the book as a whole lost money in 2020-23 (docs 352a, 361), so
this asks only whether the limit helps, not whether the book is good."""
import sys, numpy as np, pandas as pd
sys.path.insert(0, "src/research"); import coil_vol_stop as V
CE = V.CE; NC = V.NC; TZ = CE.TZ
if __name__ == "__main__":
    m1 = NC.minutes(); b = NC.bars5(m1, "2019-12-15", "2024-01-05"); F = CE.features(b, -1.0); K = F[F.core != 0]; s = np.zeros(len(F), int); mk = (K.pHTF & K.pR).values
    s[F.index.get_indexer(K.index[mk])] = K.core[mk].values; R = {}
    for cap in (5, 3):
        CE.P["maxd"] = cap; T = V.simulate(F, s, m1, lambda a: 50.0, lambda a: 47.0, lambda a: 27.5); T = T[(T.t >= "2020-01-01") & (T.t < "2024-01-01")].reset_index(drop=True)
        T["ig"] = T.pts - np.where(T.cash, 1.2, 2.2); eq = T.ig.cumsum(); R[cap] = T; y = T.ig.groupby(T.t.dt.year).sum().round(0).astype(int).to_dict()
        print(f"cap {cap}: n {len(T)} won {(T.pts > 0).mean():.0%} after IG {T.ig.sum():+.0f} worst stretch {(eq - eq.cummax()).min():+.0f} by year {y}")
        T.to_csv(f"runs/research/coil_cap{cap}_2020_23.csv", index=False)
    CE.P["maxd"] = 5; T = R[5]; ny = T.t.dt.tz_convert(TZ); T["k"] = T.groupby((ny + pd.Timedelta(hours=6)).dt.date).cumcount() + 1
    print(T.groupby("k").ig.agg(["count", "sum", "mean"]).round(2).to_string()); print("by trade number and year:\n", T.pivot_table(index=T.t.dt.year, columns="k", values="ig", aggfunc="sum").round(0).to_string())
    y5 = R[5].ig.groupby(R[5].t.dt.year).sum(); y3 = R[3].ig.groupby(R[3].t.dt.year).sum(); late = T.ig[T.k >= 4].sum()
    ok = R[3].ig.sum() > R[5].ig.sum() and int((y3 > y5).sum()) >= 3 and late < 0
    print(f"\ncap 3 {R[3].ig.sum():+.0f} vs cap 5 {R[5].ig.sum():+.0f}; years cap 3 better: {int((y3 > y5).sum())}/4; 4th+5th trades {late:+.0f}\nPASS: {ok}")
