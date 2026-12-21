"""Doc 407 part 2 - prediction system, second build. Registered before the run.
The first build (predict_system.py: one straight-line weighting per class) was weak on unseen years: bullish calls beat bearish calls in most classes but not
reliably (best: indices next 5 days t 3.2; shares, last five years, next 20 days +2.0% v +0.3%). Two changes, each for a stated reason, same data, same
walk-forward (re-fitted each year on the trailing 5 years; scored only on the year ahead):
 (A) A model that can use COMBINATIONS (gradient-boosted trees, shallow, heavily damped): doc 402/404 found that the same reading means opposite things in
     different conditions (a dip is bullish in a frightened market and nothing in a calm one). A straight-line weighting cannot express that.
 (B) Predict the SIZE of the move as well as the direction: target = the absolute move over the next 5 and 20 days in units of recent volatility. Size is
     known to be far more predictable than direction, and a system that says "a large move is coming" is useful on its own (position size, stops, options).
Scorecard as part 1 for direction (bullish fifth v bearish fifth, date-clustered t, years right); for size: correlation of predicted with actual size, and
the average absolute move after the top fifth of "big move" calls against the bottom fifth. USEFUL as registered in part 1 for direction; for size the same
test applied to the absolute move."""
import sys, numpy as np, pandas as pd
from sklearn.ensemble import HistGradientBoostingRegressor
sys.path.insert(0, "src/research"); import predict_system as S
if __name__ == "__main__":
    U, ctx = S.universe(); out = []
    for cls, mk in U.items():
        P = pd.concat([S.feats(d, ctx).assign(mkt=n) for n, d in mk.items()]).reset_index(names="date"); fcols = [k for k in P.columns if k not in ("date", "mkt", "y5", "y20", "r5", "r20")]
        P = P.dropna(subset=fcols); y0 = int(P.date.dt.year.min()); print(f"\n================ {cls.upper()}: {len(mk)} markets ================", flush=True)
        for hh in (5, 20):
            rows = []
            for yr in range(y0 + 3, int(P.date.dt.year.max()) + 1):
                te = P[P.date.dt.year == yr]; lo = pd.Timestamp(f"{yr-5}-01-01"); hi_ = pd.Timestamp(f"{yr}-01-01") - pd.Timedelta(days=int(hh * 1.6) + 2)
                tr = P[(P.date >= lo) & (P.date < hi_)].dropna(subset=[f"y{hh}"]); tr = tr.iloc[::(8 if cls == "shares" else 1)]
                if len(tr) < 1500 or not len(te): continue
                kw = dict(max_depth=3, learning_rate=0.03, max_iter=150, min_samples_leaf=max(100, len(tr) // 200), l2_regularization=1.0, random_state=0)
                md = HistGradientBoostingRegressor(**kw).fit(tr[fcols], tr[f"y{hh}"]); ms = HistGradientBoostingRegressor(**kw).fit(tr[fcols], tr[f"y{hh}"].abs())
                rows.append(te[["date", "mkt", f"y{hh}", f"r{hh}"]].assign(pred=md.predict(te[fcols]), size=ms.predict(te[fcols])))
            if not rows: continue
            Z = pd.concat(rows).dropna(subset=[f"y{hh}"]); Z["yr"] = Z.date.dt.year; r = Z[f"r{hh}"]
            def card(col, val, lab):
                q = Z.groupby("yr")[col].transform(lambda s: pd.qcut(s.rank(method="first"), 5, labels=False)); dm = Z.assign(k=q, v=val).groupby(["date", "k"]).v.mean().unstack(); sp = (dm[4] - dm[0]).dropna(); t = S.clustered(sp, pd.Series(sp.index)); spy = sp.groupby(sp.index.year).mean(); l5 = Z.yr >= Z.yr.max() - 4
                return q, t, spy, f"{lab}: top fifth {100*val[q==4].mean():+.2f}% v bottom fifth {100*val[q==0].mean():+.2f}% | t {t:+.1f}, years right {int((spy>0).sum())}/{len(spy)} | last 5 yrs {100*val[l5 & (q==4)].mean():+.2f}% v {100*val[l5 & (q==0)].mean():+.2f}%"
            q, t, spy, s1 = card("pred", r, "DIRECTION (move after most bullish v most bearish calls)"); q2, t2, spy2, s2 = card("size", Z[f"y{hh}"].abs() / 100, "SIZE in volatility units x100, corrected 21 Dec (absolute move after 'big move' v 'quiet' calls)")
            print(f" next {hh:2d} days | unseen {int(Z.yr.min())}-{int(Z.yr.max())}, {len(Z):,} calls | {s1} | up after bullish {100*(r[q==4]>0).mean():.0f}%, after bearish {100*(r[q==0]>0).mean():.0f}%, all {100*(r>0).mean():.0f}% | USEFUL: {t > 3 and (spy > 0).mean() >= 2/3}", flush=True)
            print(f"              | {s2} | correlation of predicted with actual size {np.corrcoef(Z['size'], Z[f'y{hh}'].abs())[0,1]:+.3f} | USEFUL: {t2 > 3 and (spy2 > 0).mean() >= 2/3}", flush=True)
            out.append(dict(cls=cls, horizon=hh, dir_t=t, dir_years=f"{int((spy>0).sum())}/{len(spy)}", size_t=t2, size_years=f"{int((spy2>0).sum())}/{len(spy2)}"))
    pd.DataFrame(out).to_csv("runs/research/predict_system_v2_scorecard.csv", index=False)
