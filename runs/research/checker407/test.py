"""Independent check of doc 407 build 2: is the size forecast more than volatility clustering? Own code throughout."""
import sys, numpy as np, pandas as pd
from scipy.stats import spearmanr
from sklearn.ensemble import HistGradientBoostingRegressor as HGB
OUT = "runs/research/checker407/"
FULL = ["lv5", "lv10", "lv60", "lv120", "lv250", "ewma", "pk5", "pk20", "a1", "a5", "amax20", "m5", "m20", "m60", "m250", "d20", "d50", "d200", "dd", "volofvol"]
VOL = ["lv5", "lv10", "lv60", "lv120", "lv250", "ewma"]
START = {"indices": 2003, "shares": 2008, "commodities": 2003, "crypto": 2020}
def q5(Z, col): return Z.groupby("yr")[col].transform(lambda s: pd.qcut(s.rank(method="first"), 5, labels=False))
def card(Z, col, y):
    q = q5(Z, col); g = Z.assign(q=q).groupby(["yr", "q"])[y].mean().unstack(); gap = g[4] - g[0]
    dm = Z.assign(q=q).groupby(["date", "q"])[y].mean().unstack(); sp = (dm[4] - dm[0]).dropna(); m = sp.groupby(pd.Grouper(freq="ME")).mean().dropna(); t = m.mean() / m.std() * np.sqrt(len(m))
    return dict(top=Z[y][q == 4].mean(), bot=Z[y][q == 0].mean(), yrs=f"{int((gap > 0).sum())}/{len(gap)}", mingap=gap.min(), t=t, pear=np.corrcoef(Z[col], Z[y])[0, 1], spear=spearmanr(Z[col], Z[y])[0])
def line(lab, c): return f"   {lab:<34s} top {c['top']:.3f}  bottom {c['bot']:.3f}  gap {c['top']-c['bot']:+.3f}  years {c['yrs']:>5s}  worst-year gap {c['mingap']:+.3f}  t(monthly) {c['t']:+5.1f}  corr {c['pear']:+.3f}  rank-corr {c['spear']:+.3f}"
for cls in (sys.argv[1:] or list(START)):
    P = pd.read_pickle(OUT + f"panel_{cls}.pkl").dropna(subset=FULL); P["yr"] = P.date.dt.year
    print(f"\n==================== {cls.upper()}: {P.mkt.nunique()} markets ====================", flush=True)
    for h in (5, 20):
        rows = []
        for yr in range(START[cls], int(P.yr.max()) + 1):
            te = P[P.yr == yr]; cut = pd.Timestamp(f"{yr}-01-01") - pd.Timedelta(days=int(h * 1.6) + 4)   # embargo: every training target ends before the test year
            tr = P[(P.date >= pd.Timestamp(f"{yr-5}-01-01")) & (P.date < cut)].dropna(subset=[f"y{h}", f"ylag{h}"]); tr = tr.iloc[::(4 if cls == "shares" else 1)]
            if len(tr) < 1500 or not len(te): continue
            kw = dict(max_depth=3, learning_rate=0.05, max_iter=120, min_samples_leaf=max(100, len(tr) // 200), l2_regularization=1.0, random_state=1)
            te = te.assign(full=HGB(**kw).fit(tr[FULL], tr[f"y{h}"]).predict(te[FULL]), vol=HGB(**kw).fit(tr[VOL], tr[f"y{h}"]).predict(te[VOL]),
                           fulllag=HGB(**kw).fit(tr[FULL], tr[f"ylag{h}"]).predict(te[FULL]))
            rows.append(te)
        Z = pd.concat(rows).dropna(subset=[f"y{h}", f"ylag{h}", "rawv250"]).set_index("date", drop=False); Z.index.name = None; y = f"y{h}"
        Z["b_250_20"] = Z.lv250; Z["b_60_20"] = Z.lv60; Z["b_5_250"] = Z.lv5 - Z.lv250; Z["b_10_60"] = Z.lv10 - Z.lv60; Z["b_5_60"] = Z.lv5 - Z.lv60
        print(f"\n -- next {h} days | unseen {Z.yr.min()}-{Z.yr.max()} | {len(Z):,} calls | target = |move| / (20-day vol x sqrt({h})), capped at 5 | mean of all calls (the constant forecast) {Z[y].mean():.3f}")
        cf = card(Z, "full", y); cv = card(Z, "vol", y)
        print(line("MY MODEL, all 20 features", cf)); print(line("MY MODEL, vol ratios only (6)", cv))
        for b, lab in [("b_250_20", "baseline: 250d vol / 20d vol"), ("b_60_20", "baseline: 60d vol / 20d vol"), ("b_5_250", "baseline: 5d vol / 250d vol"), ("b_10_60", "baseline: 10d vol / 60d vol"), ("b_5_60", "baseline: 5d vol / 60d vol")]: print(line(lab, card(Z, b, y)))
        print(f"   share of model gap captured by: 250d/20d ratio alone {100*(lambda c:(c['top']-c['bot']))(card(Z,'b_250_20',y))/(cf['top']-cf['bot']):.0f}% | vol-ratio-only model {100*(cv['top']-cv['bot'])/(cf['top']-cf['bot']):.0f}%")
        # does the full model add anything inside each fifth of the vol-only forecast?
        qv = q5(Z, "vol"); inc = [spearmanr(g.full, g[y])[0] for _, g in Z.groupby(qv)]; qb = q5(Z, "b_250_20"); inc2 = [spearmanr(g.full, g[y])[0] for _, g in Z.groupby(qb)]
        res = Z.full - np.polyval(np.polyfit(Z.vol, Z.full, 1), Z.vol)
        print(f"   model's rank-corr with outcome INSIDE each fifth of: vol-only forecast {np.mean(inc):+.3f} | 250d/20d ratio {np.mean(inc2):+.3f} | part of full model not explained by vol-only model, rank-corr with outcome {spearmanr(res, Z[y])[0]:+.3f} | rank-corr(full, 250d/20d ratio) {spearmanr(Z.full, Z.b_250_20)[0]:+.3f}")
        # look-ahead tests
        cl = card(Z, "fulllag", f"ylag{h}"); print(line("LOOK-AHEAD: enter 1 day later", cl))
        Zn = Z[Z.groupby("mkt").cumcount() % h == 0]; print(line(f"NON-OVERLAPPING (every {h}th day)", card(Zn, "full", y)))
        # raw terms
        raw = f"raw{h}"; Z["F_model"] = Z.full * Z.rawv20; Z["F_vol"] = Z.vol * Z.rawv20; q = q5(Z, "full")
        print(f"   RAW % move after model's top fifth {100*Z[raw][q==4].mean():.2f}% v bottom fifth {100*Z[raw][q==0].mean():.2f}% | 20d vol (daily) in top fifth {100*Z.rawv20[q==4].mean():.2f}% v bottom fifth {100*Z.rawv20[q==0].mean():.2f}%")
        Z["F_blend"] = np.sqrt((Z.rawv20 ** 2 + Z.rawv60 ** 2 + Z.rawv250 ** 2) / 3)
        cands = [("model x 20d vol", "F_model"), ("vol-only model x 20d vol", "F_vol"), ("20d vol", "rawv20"), ("5d vol", "rawv5"), ("60d vol", "rawv60"), ("250d vol", "rawv250"), ("EWMA vol", "rawewma"), ("plain blend 20/60/250", "F_blend")]
        def within(col, key): return np.mean([spearmanr(g[col], g[raw])[0] for _, g in Z.groupby(key) if len(g) > 30 and g[col].std() > 0])
        print("   RAW-TERMS rank-corr with actual |move|   " + " | ".join(f"{lab} {spearmanr(Z[c], Z[raw])[0]:+.3f}" for lab, c in cands))
        print("      same, within each market (average)    " + " | ".join(f"{lab} {within(c, 'mkt'):+.3f}" for lab, c in cands))
        print("      same, within each market-year (avg)   " + " | ".join(f"{lab} {within(c, ['mkt', 'yr']):+.3f}" for lab, c in cands), flush=True)
        # raw top-v-bottom fifth by forecast, model vs 20d vol
        for lab, c in cands[:1] + cands[2:3] + cands[6:]:
            qq = q5(Z, c); print(f"      raw |move| after top fifth v bottom fifth of '{lab}': {100*Z[raw][qq==4].mean():.2f}% v {100*Z[raw][qq==0].mean():.2f}%")
