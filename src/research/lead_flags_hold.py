"""Doc 457: (A) do the ten mechanical flags of doc 456 improve the lead screen? (B) the 18-month hold, tested properly.
Rules fixed before the run. Lead screen = small caps, gross profit/assets top third of band, F-Score 7-9 (doc 454). Flags exactly as doc 456.
(A) each month split the screen's names by number of flags (0 / 1 / 2+), and by each flag on/off; equal weight; next-month return minus all small caps.
(B) 'cohort' portfolio: a name is bought the month it first qualifies and held H months regardless (re-qualifying while held does not add); the portfolio each
    month is every name currently inside its H-month window, equal weight; return minus all small caps that month. This gives non-overlapping monthly
    returns, so the t-stat is honest. H = 3, 6, 9, 12, 18, 24, 36. Also 'hold while on the list' for comparison. Turnover = names entering per month / names held.
Pass mark unchanged (>2%/yr, t>2, both halves). ret1 capped at +300% (stated)."""
import numpy as np, pandas as pd
Z = pd.read_csv("runs/research/value_wide_panel.csv.gz", parse_dates=["date", "avail", "fy_end"]); ADJ = pd.read_csv("data_fund/wide_px/monthly_adj.csv.gz", index_col=0, parse_dates=True); ADJ = ADJ.where(ADJ > 0)
mom = (ADJ.shift(1) / ADJ.shift(12) - 1).stack().rename("mom").reset_index(); mom.columns = ["date", "ticker", "mom"]; Z = Z.merge(mom, on=["date", "ticker"], how="left")
Y = Z.drop_duplicates(["ticker", "fy_end"]).sort_values(["ticker", "fy_end"])[["ticker", "fy_end", "shs", "rev"]]; Y["iss"] = Y.groupby("ticker").shs.pct_change(); Y.loc[~Y.iss.between(-.5, 1), "iss"] = np.nan; Y["revp"] = Y.groupby("ticker").rev.shift(1)
Z = Z.merge(Y[["ticker", "fy_end", "iss", "revp"]], on=["ticker", "fy_end"], how="left"); Z = Z[Z.band.str.startswith("SMALL") & Z.ret1.notna()].copy(); Z["ret1"] = Z.ret1.clip(upper=3)
Z["gpa"] = (Z.gp / Z.ta).where(Z.ta > 0); g = Z.groupby("date"); Z["gp_pct"] = g.gpa.rank(pct=True, ascending=False); Z["mom_pct"] = g.mom.rank(pct=True, ascending=False); Z["bandret"] = g.ret1.transform("mean")
Z["sel"] = (Z.gp_pct <= 1/3) & (Z.f >= 7); nd = Z.ltd.fillna(0) - Z.cash.fillna(0)
F = {"THIN": Z.dv < 3e6, "ISSUING": Z.iss > .05, "SHRINKING": Z.rev < Z.revp, "LOWCASH": ~((Z.ni > 0) & (Z.cfo >= .6 * Z.ni)), "PRICEY": Z.evebit > 25, "GEARED": (Z.opx > 0) & (nd > 4 * Z.opx),
     "FALLING": Z.mom_pct > 2/3, "STALE": (Z.date - Z.avail).dt.days > 335, "EDGE": (Z.mcap < 3.45e8) | (Z.mcap > 2e9 / 1.15), "ODD": Z.gpa > 1.2}
for k, v in F.items(): Z[k] = v.fillna(False)
Z["nf"] = Z[list(F)].sum(axis=1); S = Z[Z.sel]; ann = lambda x: 100 * ((1 + x).prod() ** (12 / len(x)) - 1); out = []
def line(lab, T):
    gg = T.groupby("date"); x = (gg.ret1.mean() - gg.bandret.mean()).dropna()
    if len(x) < 100: return f"  {lab:34s} too few months"
    t = x.mean() / (x.std() / len(x) ** .5); h1, h2 = x[x.index.year <= 2018], x[x.index.year >= 2019]
    return f"  {lab:34s} {gg.size().median():4.0f} names  v small caps {ann(x):+5.1f}%/yr (t {t:+.1f})  2012-18 {ann(h1):+5.1f}  2019-26 {ann(h2):+5.1f}  months ahead {100*(x>0).mean():.0f}%"
out += ["(A) FLAGS", line("whole lead screen", S), line("no flags", S[S.nf == 0]), line("one flag", S[S.nf == 1]), line("no or one flag", S[S.nf <= 1]), line("two or more flags", S[S.nf >= 2])]
for k in F: out += [line(f"with {k}", S[S[k]]), line(f"without {k}", S[~S[k]])]
out += ["", "(B) HOLD PERIOD, cohort portfolios"]
dates = sorted(Z.date.unique()); di = {d: i for i, d in enumerate(dates)}; Z["i"] = Z.date.map(di); B = Z.groupby("i").bandret.first()
RA = (ADJ.shift(-1) / ADJ - 1).clip(upper=3).reindex(dates)  # a held name keeps its return even after it leaves the small-cap band
RA.index = range(len(dates)); R = RA.stack(); R.index.names = ["i", "ticker"]
E = Z[Z.sel].sort_values(["ticker", "date"]).copy(); EI = E.groupby("i").ticker.apply(set).to_dict()
def cohort(H):
    held = {}; rets = []; ent = []; last_in = {}
    for i in range(len(dates)):
        today = EI.get(i, set())
        new = [t for t in today if t not in held]
        for t in new: held[t] = i + H            # exit index
        held = {t: e for t, e in held.items() if e > i}
        rr = RA.iloc[i].reindex(list(held)).dropna(); names = list(rr.index)
        if len(names) >= 5: rets.append((dates[i], rr.mean() - B.loc[i], len(names), len(new)))
    D = pd.DataFrame(rets, columns=["d", "x", "n", "new"]).set_index("d"); x = D.x.iloc[H:]  # skip the build-up
    t = x.mean() / (x.std() / len(x) ** .5); h1, h2 = x[x.index.year <= 2018], x[x.index.year >= 2019]; to = (D.new / D.n).iloc[H:].mean()
    return f"  hold {H:2d} months: {D.n.iloc[H:].median():4.0f} names held  v small caps {ann(x):+5.1f}%/yr (t {t:+.1f})  2012-18 {ann(h1) if len(h1)>6 else float('nan'):+5.1f}  2019-26 {ann(h2):+5.1f}  months ahead {100*(x>0).mean():.0f}%  new names {100*to:.0f}%/mo  after 0.4% round trip {ann(x)-100*12*to*0.004:+5.1f}"
for H in (3, 6, 9, 12, 18, 24, 36): out.append(cohort(H))
out.append(line("hold only while on the list", S))
open("runs/research/lead_flags_hold.txt", "w").write(__doc__ + "\n" + "\n".join(out) + "\n"); print("\n".join(out))
