"""Doc 456: scrutiny of the lead-screen names (small caps, gross profit/assets top third of band, F-Score 7-9) at 30 Nov 2026, and the hold period.
Facts from filed accounts and month-end prices only. Flags are mechanical, fixed here before looking at names:
 THIN daily turnover < $3m | ISSUING shares up > 5% | SHRINKING revenue down yoy | LOWCASH cash from operations < 60% of net income (or net income <= 0)
 PRICEY EV/EBIT > 25 | GEARED net debt > 4x operating profit | FALLING 12-1 momentum in bottom third of small caps | STALE accounts filed > 11 months ago
 EDGE market value within 15% of the band limits | ODD gross profit/assets > 120% (tiny asset base; ratio not comparable)."""
import numpy as np, pandas as pd
Z = pd.read_csv("runs/research/value_wide_panel.csv.gz", parse_dates=["date", "avail", "fy_end"]); ADJ = pd.read_csv("data_fund/wide_px/monthly_adj.csv.gz", index_col=0, parse_dates=True); ADJ = ADJ.where(ADJ > 0)
mom = (ADJ.shift(1) / ADJ.shift(12) - 1).stack().rename("mom").reset_index(); mom.columns = ["date", "ticker", "mom"]; Z = Z.merge(mom, on=["date", "ticker"], how="left")
Z["gpa"] = (Z.gp / Z.ta).where(Z.ta > 0); g = Z.groupby(["date", "band"]); Z["gp_pct"] = g.gpa.rank(pct=True, ascending=False); Z["mom_pct"] = g.mom.rank(pct=True, ascending=False)
Z["sel"] = Z.band.str.startswith("SMALL") & (Z.gp_pct <= 1/3) & (Z.f >= 7); last = Z.date.max(); L = Z[(Z.date == last) & Z.sel].copy(); out = []
# ---- hold period
S = Z[Z.band.str.startswith("SMALL")].copy(); S["bandret"] = S.groupby("date").ret1.transform("mean")
W = Z.pivot_table(index="date", columns="ticker", values="sel", aggfunc="max").fillna(False).astype(bool); runs = []
for t in W.columns:
    v = W[t].values; n = 0
    for i, x in enumerate(v):
        if x: n += 1
        if (not x or i == len(v) - 1) and n: 
            if i < len(v) - 1: runs.append(n)
            n = 0
runs = np.array(runs); out.append(f"HOLD PERIOD. Completed stays on the list 2012-2026: {len(runs)}; median {np.median(runs):.0f} months, mean {runs.mean():.1f}; a quarter last <= {np.percentile(runs,25):.0f} months, a quarter >= {np.percentile(runs,75):.0f} months.")
R = (ADJ.shift(-1) / ADJ - 1)  # month-ahead returns
ent = Z[Z.sel].copy(); ent["prev"] = ent.groupby("ticker").date.diff().dt.days; ent = ent[(ent.prev.isna()) | (ent.prev > 40)]  # first month of each stay
smalls = S.groupby("date").ticker.apply(list)
for h in (1, 3, 6, 12, 18, 24):
    xs = []
    for d, grp in ent.groupby("date"):
        i = ADJ.index.get_indexer([d])[0]
        if i < 0 or i + h >= len(ADJ): continue
        f = ADJ.iloc[i + h] / ADJ.iloc[i] - 1; b = f.reindex(smalls.get(d, [])).dropna().clip(upper=5).mean(); x = f.reindex(grp.ticker).dropna().clip(upper=5)
        if len(x): xs.append((d, x.mean() - b, len(x)))
    x = pd.DataFrame(xs, columns=["d", "ex", "n"]); t = x.ex.mean() / (x.ex.std() / len(x) ** .5) * (1 / h ** .5 if h > 1 else 1)
    out.append(f"  bought the month a name first qualifies, held {h:2d} months whatever happens: ahead of all small caps by {100*x.ex.mean():+.1f}% in total ({100*x.ex.mean()*12/h:+.1f}%/yr), ahead in {100*(x.ex>0).mean():.0f}% of entry months (rough t {t:+.1f}, overlapping)")
# excess by months since entry while still on list vs after leaving
Z2 = Z[Z.band.str.startswith("SMALL")].merge(S[["date", "ticker", "bandret"]], on=["date", "ticker"]); Z2 = Z2.sort_values(["ticker", "date"]); Z2["left"] = (~Z2.sel) & Z2.groupby("ticker").sel.shift(1).fillna(False).astype(bool)
for k in (1, 2, 3, 6):
    Z2[f"l{k}"] = (~Z2.sel) & Z2.groupby("ticker").sel.shift(k).fillna(False).astype(bool)
on = Z2[Z2.sel]; out.append(f"  while ON the list: {100*12*(on.ret1.clip(upper=3)-on.bandret).groupby(on.date).mean().mean():+.1f}%/yr ahead. In the month after dropping OFF: {100*12*((Z2[Z2.left].ret1.clip(upper=3)-Z2[Z2.left].bandret).groupby(Z2[Z2.left].date).mean().mean()):+.1f}%/yr; 2-6 months after dropping off: {100*12*((Z2[Z2.l3|Z2.l6].ret1.clip(upper=3)-Z2[Z2.l3|Z2.l6].bandret).groupby(Z2[Z2.l3|Z2.l6].date).mean().mean()):+.1f}%/yr.")
# ---- the names
rows = []
for r in L.sort_values("gp_pct").itertuples():
    H = Z[Z.ticker == r.ticker].drop_duplicates("fy_end").sort_values("fy_end"); a, b = H.iloc[-1], (H.iloc[-2] if len(H) > 1 else H.iloc[-1]); p = ADJ[r.ticker].loc[:last].dropna()
    iss = a.shs / b.shs - 1 if b.shs and b.shs > 0 else np.nan; iss = iss if -.5 <= iss <= 1 else np.nan; nd = (a.ltd if pd.notna(a.ltd) else 0) - (a.cash if pd.notna(a.cash) else 0)
    stay = int(W[r.ticker].iloc[::-1].cumprod().sum()); f = []
    if r.dv < 3e6: f.append("THIN")
    if pd.notna(iss) and iss > .05: f.append("ISSUING")
    if a.rev < b.rev: f.append("SHRINKING")
    if not (a.ni > 0 and a.cfo >= .6 * a.ni): f.append("LOWCASH")
    if pd.notna(r.evebit) and r.evebit > 25: f.append("PRICEY")
    if pd.notna(a.opx) and a.opx > 0 and nd > 4 * a.opx: f.append("GEARED")
    if pd.notna(r.mom_pct) and r.mom_pct > 2/3: f.append("FALLING")
    if (last - r.avail).days > 335: f.append("STALE")
    if r.mcap < 3e8 * 1.15 or r.mcap > 2e9 / 1.15: f.append("EDGE")
    if r.gpa > 1.2: f.append("ODD")
    rows.append(dict(ticker=r.ticker, mcap_m=round(r.mcap / 1e6), gp_assets=round(100 * r.gpa), f=int(r.f), ev_ebit=None if pd.isna(r.evebit) else round(r.evebit, 1), rev_growth=round(100 * (a.rev / b.rev - 1), 1) if b.rev else None,
        op_margin=round(100 * a.opx / a.rev, 1) if a.rev else None, cfo_over_ni=round(a.cfo / a.ni, 2) if a.ni and a.ni > 0 else None, netdebt_x_ebit=round(nd / a.opx, 1) if a.opx and a.opx > 0 else None, mom12=None if pd.isna(r.mom) else round(100 * r.mom),
        chg_3m=round(100 * (p.iloc[-1] / p.iloc[-4] - 1)), off_high=round(100 * (p.iloc[-1] / p.iloc[-12:].max() - 1)), shares_chg=None if pd.isna(iss) else round(100 * iss, 1), dv_m=round(r.dv / 1e6, 1), accounts_filed=str(r.avail.date()), months_on_list=stay, flags=" ".join(f), nflags=len(f)))
D = pd.DataFrame(rows).sort_values(["nflags", "ev_ebit"]); D.to_csv("runs/stock_reports/lead36_2026-11-30.csv", index=False)
out.append(f"\nNAMES {len(D)}: no flags {int((D.nflags==0).sum())}, one flag {int((D.nflags==1).sum())}, two or more {int((D.nflags>=2).sum())}"); out.append(D.drop(columns=["nflags"]).to_string(index=False))
open("runs/research/lead36.txt", "w").write(__doc__ + "\n" + "\n".join(out) + "\n"); print("\n".join(out))
