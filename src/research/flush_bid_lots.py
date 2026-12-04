"""Doc 341 - flush-bid book in the form IG can trade at the minimum stake. Docs 329/331 sold THIRDS of the position at three targets; at IG's minimum
(0.01 a point per clip) a single clip cannot be split. TRADEABLE FORM (fixed before the run): every clip is one lot; lots are sold whole, one per
target in order (+0.25 R, +0.45 R, +0.65 R above the average entry); a fourth lot goes with the third target. Everything else exactly as
src/research/flush_bid_payrolls.py with the payrolls sit-out (first Friday and the two trading days before) and funding on every calendar night.
REPORT (money first): US Tech 100 2020-Nov 2026, positions, win rate, mean and total in bp of ONE CLIP's notional x4 (i.e. of the full 4-clip size, as
doc 329), by year; S&P 500 and Wall Street beside it. No new pass mark: this is the same idea (doc 329: narrow fail, in testing) translated for the demo build."""
import sys, numpy as np, pandas as pd
src = open("src/research/flush_bid_payrolls.py").read(); src = src[:src.index("def show(")]
a = """                        if H[j] >= lvl and q > 1e-9 and j > i + 1: s_ = min(total / 3, q); proceeds += s_ * max(lvl, O[j]); sold += s_; q -= s_; exl.remove(x)"""
b = """                        if H[j] >= lvl and q > 1e-9 and j > i + 1: s_ = q if (len(exl) == 1) else min(0.25, q); proceeds += s_ * max(lvl, O[j]); sold += s_; q -= s_; exl.remove(x)"""
assert a in src; exec(src.replace(a, b))
for nm, pref in (("US Tech 100", "USATECHIDXUSD"), ("S&P 500", "USA500IDXUSD"), ("Wall Street", "USA30IDXUSD")):
    T = run(pref)[True]; y = T.groupby(T.t0.dt.year).bp.sum().reindex(range(2020, 2027), fill_value=0.0)
    m = T.groupby(T.t0.dt.strftime("%Y-%m")).bp.sum().reindex(pd.period_range("2020-01", "2026-11", freq="M").strftime("%Y-%m"), fill_value=0.0)
    print(f"{nm:12s} lots form, payrolls sit-out: n {len(T)} win {np.mean(T.bp > 0)*100:.0f}% mean {T.bp.mean():+.2f} bp total {T.bp.sum():+.0f} bp worst {T.bp.min():+.0f} monthly t {m.mean()/m.std()*np.sqrt(len(m)):.2f} by year {y.round(0).astype(int).tolist()} exits {T.how.value_counts().to_dict()}")
    T.to_csv(f"runs/research/flush_bid_lots_{pref}.csv", index=False)
