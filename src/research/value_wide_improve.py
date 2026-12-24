"""Doc 449: can the stock screens be improved? Rules fixed BEFORE the run, taken from the published work (Novy-Marx 2013/2014, Turtle & Wang 2017,
AAII 'Simple methods to improve the F-Score', Schwartz & Hanauer 2024): add 12-1 momentum, add cheapness to F-Score, stricter F-Score, all three together.
Panel: runs/research/value_wide_panel.csv.gz (v2). Monthly rebalance, equal weight, return next month minus the size band's equal-weight return.
Cost: 0.2% per month of turnover is NOT taken off here (first look); turnover is printed so it can be. Pass mark unchanged: >2%/yr ahead, t>2, ahead in both halves."""
import numpy as np, pandas as pd
Z = pd.read_csv("runs/research/value_wide_panel.csv.gz", parse_dates=["date"]); ADJ = pd.read_csv("data_fund/wide_px/monthly_adj.csv.gz", index_col=0, parse_dates=True)
ADJ = ADJ.where(ADJ > 0); mom = (ADJ.shift(1) / ADJ.shift(12) - 1).stack().rename("mom").reset_index(); mom.columns = ["date", "ticker", "mom"]
Z = Z.merge(mom, on=["date", "ticker"], how="left"); Z = Z[Z.ret1.notna()]; Z["ret1"] = Z.ret1.clip(upper=3)
Z["mom_pct"] = Z.groupby(["date", "band"]).mom.rank(pct=True, ascending=False); Z["bandret"] = Z.groupby(["date", "band"]).ret1.transform("mean")
R = {"F 7-9 (as now)": Z.f >= 7, "F 8-9": Z.f >= 8, "F 7-9 + momentum top half": (Z.f >= 7) & (Z.mom_pct <= .5), "F 7-9 + momentum top third": (Z.f >= 7) & (Z.mom_pct <= 1/3),
     "F 7-9 + cheaper half": (Z.f >= 7) & (Z.acq_pct <= .5), "F 7-9 + cheap + mom top half": (Z.f >= 7) & (Z.acq_pct <= .5) & (Z.mom_pct <= .5),
     "Magic30 & F>=6 (as now)": (Z.mf_pct <= .3) & (Z.f >= 6), "Magic30 & F>=6 + mom top half": (Z.mf_pct <= .3) & (Z.f >= 6) & (Z.mom_pct <= .5),
     "Momentum top third alone": Z.mom_pct <= 1/3, "F 0-3 + momentum bottom third (avoid list)": (Z.f <= 3) & (Z.mom_pct >= 2/3)}
ann = lambda x: 100 * ((1 + x).prod() ** (12 / len(x)) - 1) if len(x) else np.nan; out = []
for b in ["LARGE", "MID", "SMALL", "MICRO", "ALL"]:
    out.append(f"== {b}")
    for lab, m in R.items():
        S = Z[m & (Z.band.str.startswith(b) if b != "ALL" else True)]; g = S.groupby("date"); x = (g.ret1.mean() - g.bandret.mean()).dropna(); raw = g.ret1.mean().dropna()
        if len(x) < 100: out.append(f"  {lab:44s} too few months"); continue
        hold = S.groupby("date").ticker.apply(set); to = np.mean([len(hold.iloc[i] - hold.iloc[i-1]) / max(len(hold.iloc[i]), 1) for i in range(1, len(hold))])
        t = x.mean() / (x.std() / len(x) ** .5); h1, h2 = x[x.index.year <= 2018], x[x.index.year >= 2019]; eq = (1 + raw).cumprod(); dd = (eq / eq.cummax() - 1).min()
        net = ann(x) - 100 * 12 * to * 0.004
        out.append(f"  {lab:44s} {g.size().median():4.0f} names  {ann(raw):5.1f}%/yr  v band {ann(x):+5.1f} (t {t:+.1f})  2012-18 {ann(h1):+5.1f}  2019-26 {ann(h2):+5.1f}  turnover {100*to:3.0f}%/mo  after 0.4% round trip {net:+5.1f}  worst fall {100*dd:.0f}%")
open("runs/research/value_wide_improve.txt", "w").write(__doc__ + "\n" + "\n".join(out) + "\n"); print("\n".join(out))
