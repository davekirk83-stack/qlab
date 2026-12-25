"""Stock analysis system (Programme 2, doc 445): a one-page report on any US-listed company, and the monthly scan across all sizes.
 python src/stock_report.py AAPL MSFT ...   -> runs/stock_reports/<TICKER>.md
 python src/stock_report.py --scan          -> runs/valuescan/wide_latest.md (best names per size band on each measure)
Reads the panel built by src/research/value_wide.py (filing-dated SEC accounts + month-end prices, about 4,600 companies) and data_fund/wide_px.
What it says and does not say: it reports where a company stands on measures that have been AHEAD of their size band by one to three points a year since
2012 but have not passed our bar (docs 419, 437, 438). It is a screen and a fact sheet, not a recommendation. Figures are as filed; no forecasts."""
import sys, os, numpy as np, pandas as pd
Z = pd.read_csv("runs/research/value_wide_panel.csv.gz", parse_dates=["date", "avail", "fy_end"]); ADJ = pd.read_csv("data_fund/wide_px/monthly_adj.csv.gz", index_col=0, parse_dates=True)
last = Z.date.max(); ADJ = ADJ.loc[:last]; L = Z[Z.date == last].copy(); mom = (ADJ.shift(1).iloc[-1] / ADJ.shift(12).iloc[-1] - 1); L["mom"] = L.ticker.map(mom); L["above10m"] = L.ticker.map(ADJ.iloc[-1] > ADJ.rolling(10).mean().iloc[-1])
for c in ("mom",): L[c + "_pct"] = L.groupby("band", observed=True)[c].rank(pct=True, ascending=False)
# doc 454/454a: gross profitability (gross profit / total assets, rank in band) and share issuance over the last financial year
L["gpa"] = (L.gp / L.ta).where(L.ta > 0); L["gp_pct"] = L.groupby("band", observed=True).gpa.rank(pct=True, ascending=False)
_Y = Z.drop_duplicates(["ticker", "fy_end"]).sort_values(["ticker", "fy_end"])[["ticker", "fy_end", "shs"]]; _Y["iss"] = _Y.groupby("ticker").shs.pct_change(); _Y.loc[~_Y.iss.between(-.5, 1), "iss"] = np.nan
L = L.merge(_Y[["ticker", "fy_end", "iss"]], on=["ticker", "fy_end"], how="left")
bn = lambda v: f"${v/1e9:,.1f}bn" if v >= 1e9 else f"${v/1e6:,.0f}m"
def report(t):
    x = L[L.ticker == t]
    if x.empty: return f"# {t}\nNot in the panel on {last.date()} (no filed accounts in US dollars, no price, or below the floors: $1, $100k a day traded, $50m value)."
    r = x.iloc[0]; H = Z[Z.ticker == t].drop_duplicates("avail").sort_values("avail").tail(6); p = ADJ[t].dropna()
    o = [f"# {t}: fact sheet, {last.date()}", "", f"- **Size:** {bn(r.mcap)} market value ({r.band}); enterprise value {bn(r.ev)}; median daily turnover ${r.dv/1e6:,.1f}m.",
         f"- **Price:** ${r.px:,.2f}; {100*(p.iloc[-1]/p.iloc[-13]-1):+.0f}% over 12 months, {100*(p.iloc[-1]/p.iloc[-4]-1):+.0f}% over 3; {'above' if r.above10m else 'below'} its 10-month average.",
         f"- **Latest annual accounts used:** filed {r.avail.date()}."]
    if pd.notna(r.mf_pct):
        o += [f"- **Earnings yield** (operating profit / enterprise value): {100*r.ey:.1f}%  (EV/EBIT {r.evebit:.1f}).", f"- **Return on capital:** {100*r.roc:.0f}%.",
              f"- **Magic Formula rank in its size band:** top {100*r.mf_pct:.0f}%.  **Cheapness rank (EV/EBIT):** cheapest {100*r.acq_pct:.0f}%."]
    else: o += ["- Not ranked on earnings yield / return on capital (a financial or property company, a loss, or missing figures)."]
    o += [f"- **Gross profitability** (gross profit / total assets): {'n/a' if pd.isna(r.gpa) else f'{100*r.gpa:.0f}%, top {100*r.gp_pct:.0f}% of its band'}.  **Shares in issue over the last financial year:** {'n/a' if pd.isna(r.iss) else f'{100*r.iss:+.1f}%'}."]
    o += [f"- **F-Score (0-9, accounts improving or not):** {'n/a' if pd.isna(r.f) else int(r.f)}.", f"- **12-month momentum rank in band:** top {100*r.mom_pct:.0f}%." if pd.notna(r.mom_pct) else "- Momentum: n/a.", "",
          "| Accounts filed | Revenue | Operating profit | Net income | Cash from operations | Long-term debt | Cash | F-Score |", "|---|---|---|---|---|---|---|---|"]
    f = lambda v: "" if pd.isna(v) else bn(v) if abs(v) >= 1e6 else f"{v:,.0f}"
    for _, h in H.iterrows(): o.append(f"| {h.avail.date()} | {f(h.rev)} | {f(h.opx)} | {f(h.ni)} | {f(h.cfo)} | {f(h.ltd)} | {f(h.cash)} | {'' if pd.isna(h.f) else int(h.f)} |")
    flags = []
    if pd.notna(r.mf_pct) and r.mf_pct <= 0.1: flags.append("in the best tenth of its band on the Magic Formula")
    if pd.notna(r.acq_pct) and r.acq_pct <= 0.2: flags.append("in the cheapest fifth on EV/EBIT")
    if pd.notna(r.f) and r.f >= 7: flags.append("F-Score 7 or more")
    if pd.notna(r.f) and r.f <= 3: flags.append("F-Score 3 or less (accounts deteriorating)")
    if pd.notna(r.gp_pct) and r.gp_pct <= 1/3 and pd.notna(r.f) and r.f >= 7: flags.append("high gross profitability with F-Score 7+ (the lead screen's test; proven edge only in small caps)")
    if pd.notna(r.iss) and r.iss > .05: flags.append("issued more than 5% new shares last year")
    if not r.above10m: flags.append("below its 10-month average")
    if len(H) >= 2 and pd.notna(H.cfo.iloc[-1]) and pd.notna(H.ni.iloc[-1]) and H.ni.iloc[-1] > 0 and H.cfo.iloc[-1] < 0.5 * H.ni.iloc[-1]: flags.append("cash from operations well below reported profit")
    o += ["", "**Flags:** " + ("; ".join(flags) if flags else "none") + ".", "", "_A screen and a fact sheet from filed accounts; measures here have been ahead of their size band by one to three points a year since 2012 without passing our test (docs 437, 438). Not a recommendation._"]
    return "\n".join(o)
def scan():
    o = [f"# Monthly scan, all sizes, {last.date()}", "", f"{len(L)} US-listed companies after the floors. Per size band: the 12 best on each measure. EV/EBIT = enterprise value / operating profit; F = F-Score; mom = 12-month price change (skipping the last month).", ""]
    row = lambda r: f"| {r.ticker} | {bn(r.mcap)} | {'' if pd.isna(r.evebit) else f'{r.evebit:.1f}'} | {'' if pd.isna(r.roc) else f'{100*r.roc:.0f}%'} | {'' if pd.isna(r.f) else int(r.f)} | {'' if pd.isna(r.mom) else f'{100*r.mom:+.0f}%'} | {'yes' if r.above10m else 'no'} |"
    pc = lambda v, f="{:+.0f}%": "" if pd.isna(v) else f.format(100 * v)
    X = L[L.band.astype(str).str.startswith("SMALL") & (L.gp_pct <= 1/3) & (L.f >= 7)].sort_values("gp_pct")
    o += ["## LEAD SCREEN: small caps ($300m-2bn), high gross profitability and F-Score 7-9", "",
          f"{len(X)} names. In the 2012-2026 test this list beat other small caps by about 5% a year, ahead in 13 of 15 years; it survived the independent check but is not proven (docs 454, 454a). Intended use: refresh quarterly. 'Also strong momentum' marks names in the top half of small caps on 12-month price change.", "",
          "| Ticker | Value | Gross profit / assets | F | EV/EBIT | 12m mom | Also strong momentum | Shares in issue, year change | Daily turnover |", "|---|---|---|---|---|---|---|---|---|"]
    o += [f"| {r.ticker} | {bn(r.mcap)} | {pc(r.gpa, '{:.0f}%')} | {int(r.f)} | {'' if pd.isna(r.evebit) else f'{r.evebit:.1f}'} | {pc(r.mom)} | {'yes' if r.mom_pct <= .5 else 'no'} | {pc(r.iss, '{:+.1f}%')} | ${r.dv/1e6:,.1f}m |" for r in X.itertuples()]
    A = L[(L.iss > .05) & (L.gp_pct >= 2/3)].sort_values("mcap", ascending=False)
    o += ["", "## AVOID LIST: issuing more than 5% new shares a year with gross profitability in the bottom third of its size band", "",
          f"{len(A)} names (largest 40 shown). In the test such companies trailed their size band by about 5% a year on average, with deep falls; the average is statistically weak, the typical (median) issuer lagging is the firmer result (doc 454a). A stock split can be misread as issuance in a few cases: check the fact sheet.", "",
          "| Ticker | Size band | Value | Shares in issue, year change | Gross profit / assets | F | 12m mom |", "|---|---|---|---|---|---|---|"]
    o += [f"| {r.ticker} | {str(r.band).split()[0]} | {bn(r.mcap)} | {pc(r.iss, '{:+.1f}%')} | {pc(r.gpa, '{:.0f}%')} | {'' if pd.isna(r.f) else int(r.f)} | {pc(r.mom)} |" for r in A.head(40).itertuples()] + [""]
    for b in list(L.band.dropna().unique()):
        X = L[L.band == b]; o += [f"## {b} ({len(X)} companies)"]
        for nm, S in (("Magic Formula, best", X.dropna(subset=["mf_pct"]).sort_values("mf_pct").head(12)), ("Cheapest on EV/EBIT with F-Score 7+", X[(X.f >= 7)].dropna(subset=["acq_pct"]).sort_values("acq_pct").head(12)),
                      ("Magic Formula top 30%, F-Score 6+, and above the 10-month average", X[(X.mf_pct <= 0.3) & (X.f >= 6) & X.above10m].sort_values("mf_pct").head(12))):
            o += ["", f"**{nm}**", "", "| Ticker | Value | EV/EBIT | Return on capital | F | 12m mom | Above 10-month avg |", "|---|---|---|---|---|---|---|"] + [row(r) for r in S.itertuples()]
        o.append("")
    os.makedirs("runs/valuescan", exist_ok=True); open("runs/valuescan/wide_latest.md", "w").write("\n".join(o) + "\n"); L.round(4).to_csv("runs/valuescan/wide_all.csv", index=False); print("\n".join(o[:40]))
if __name__ == "__main__":
    if "--scan" in sys.argv: scan()
    else:
        os.makedirs("runs/stock_reports", exist_ok=True)
        for t in [a.upper() for a in sys.argv[1:]]: s = report(t); open(f"runs/stock_reports/{t}.md", "w").write(s + "\n"); print(s, "\n")
