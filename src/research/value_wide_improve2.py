"""Doc 454: two more add-ons from the published work, rules fixed BEFORE the run.
 GP  = gross profit / total assets (Novy-Marx 2013), ranked within size band each month; 'high GP' = top third.
 ISS = change in share count over the last financial year (split-adjusted is not available, so years with a change beyond -50%/+100% are ignored);
       'buying back' = count down more than 1%; 'issuing' = count up more than 5% (AAII / Pontiff-Woodgate net issuance).
 MOM = 12-month price change skipping the last month, top half of band (doc 449).
Same test as doc 449: monthly, equal weight, next-month return minus the size band's; 0.4% round-trip cost on turnover shown. Pass: >2%/yr, t>2, both halves ahead.
Financials are excluded from GP screens where gross profit is missing."""
import numpy as np, pandas as pd
Z = pd.read_csv("runs/research/value_wide_panel.csv.gz", parse_dates=["date", "avail", "fy_end"]); ADJ = pd.read_csv("data_fund/wide_px/monthly_adj.csv.gz", index_col=0, parse_dates=True)
ADJ = ADJ.where(ADJ > 0); mom = (ADJ.shift(1) / ADJ.shift(12) - 1).stack().rename("mom").reset_index(); mom.columns = ["date", "ticker", "mom"]
Z = Z.merge(mom, on=["date", "ticker"], how="left"); Z = Z[Z.ret1.notna()]; Z["ret1"] = Z.ret1.clip(upper=3)
Y = Z.drop_duplicates(["ticker", "fy_end"]).sort_values(["ticker", "fy_end"])[["ticker", "fy_end", "shs"]]; Y["iss"] = Y.groupby("ticker").shs.pct_change(); Y.loc[~Y.iss.between(-.5, 1), "iss"] = np.nan
Z = Z.merge(Y[["ticker", "fy_end", "iss"]], on=["ticker", "fy_end"], how="left"); Z["gpa"] = (Z.gp / Z.ta).where(Z.ta > 0)
gb = Z.groupby(["date", "band"]); Z["mom_pct"] = gb.mom.rank(pct=True, ascending=False); Z["gp_pct"] = gb.gpa.rank(pct=True, ascending=False); Z["bandret"] = gb.ret1.transform("mean")
hi, mo, bb, isu = Z.gp_pct <= 1/3, Z.mom_pct <= .5, Z.iss < -.01, Z.iss > .05
R = {"F 7-9 + mom (doc 449)": (Z.f >= 7) & mo, "High GP alone": hi, "High GP + F 7-9": hi & (Z.f >= 7), "High GP + mom": hi & mo, "High GP + F 7-9 + mom": hi & (Z.f >= 7) & mo,
     "High GP + cheaper half": hi & (Z.acq_pct <= .5), "High GP + cheaper half + mom": hi & (Z.acq_pct <= .5) & mo, "Buying back shares alone": bb, "Buying back + F 7-9": bb & (Z.f >= 7),
     "Buying back + F 7-9 + mom": bb & (Z.f >= 7) & mo, "F 7-9 + mom, not issuing": (Z.f >= 7) & mo & ~isu, "Issuing >5% (avoid?)": isu, "Issuing >5% + low GP third (avoid?)": isu & (Z.gp_pct >= 2/3)}
ann = lambda x: 100 * ((1 + x).prod() ** (12 / len(x)) - 1) if len(x) else np.nan; out = []
for b in ["LARGE", "MID", "SMALL", "MICRO", "ALL"]:
    out.append(f"== {b}")
    for lab, m in R.items():
        S = Z[m & (Z.band.str.startswith(b) if b != "ALL" else True)]; g = S.groupby("date"); x = (g.ret1.mean() - g.bandret.mean()).dropna(); raw = g.ret1.mean().dropna()
        if len(x) < 100 or g.size().median() < 8: out.append(f"  {lab:38s} too few"); continue
        hold = S.groupby("date").ticker.apply(set); to = np.mean([len(hold.iloc[i] - hold.iloc[i-1]) / max(len(hold.iloc[i]), 1) for i in range(1, len(hold))])
        t = x.mean() / (x.std() / len(x) ** .5); h1, h2 = x[x.index.year <= 2018], x[x.index.year >= 2019]; eq = (1 + raw).cumprod(); dd = (eq / eq.cummax() - 1).min()
        out.append(f"  {lab:38s} {g.size().median():4.0f} names {ann(raw):5.1f}%/yr  v band {ann(x):+5.1f} (t {t:+.1f})  2012-18 {ann(h1):+5.1f}  2019-26 {ann(h2):+5.1f}  turnover {100*to:3.0f}%/mo  after cost {ann(x) - 100*12*to*0.004:+5.1f}  worst fall {100*dd:.0f}%")
open("runs/research/value_wide_improve2.txt", "w").write(__doc__ + "\n" + "\n".join(out) + "\n"); print("\n".join(out))
