"""Doc 438 - the value formulas on the wide US share list, by company size (Programme 2: "stocks of all types and sizes"). Rules fixed before the run.
WHY  doc 419/437: on the S&P 500 the formulas are ahead by 1-3% a year and none passes. The published evidence (Schwartz & Hanauer 2024; Piotroski 2000;
 Greenblatt) says they are stronger in smaller companies. This tests that on our own filing-dated data.
DATA accounts: annual reports from SEC EDGAR for every NYSE/Nasdaq company in the SEC's list of 22 Dec 2026 (data_fund/wide, 5,215; the corrected S&P 500
 files in data_fund/ are used where they exist), each figure used only from the day it was filed. Prices: month-end raw and adjusted closes, splits and
 median daily dollar volume from Yahoo (data_fund/wide_px), 2009-.
KNOWN LIMIT, stated first: only companies listed TODAY are in the data. Every company that failed, was taken over or delisted since 2012 is missing. That
 flatters small-company returns most (the failures are small) and flatters the universe and the lists alike; the comparison that matters is list v its own
 size band, and even that is flattered if cheap-looking failures are the ones missing. Treat small and micro results as an upper bound.
SAME DEFINITIONS as value_history_v2 (annual(), enterprise value, capital, F-Score), with these necessary changes for a list with no sector labels and no
 index floor: companies that file no current assets or current liabilities (banks, insurers, most property trusts) drop out of formulas 1-2 by
 construction; share counts are scaled by 1,000 or 1,000,000 only when the balance-sheet share count says so (ratio within 500-2,000 or 500k-2m).
UNIVERSE each month-end Jun 2012 - Nov 2026: accounts filed and not over 18 months old; raw price at least $1; median daily dollar volume that month at
 least $100,000; market value at least $50m. SIZE BANDS by market value that day: LARGE $10bn+, MID $2-10bn, SMALL $300m-2bn, MICRO $50-300m.
LISTS within each band, equal weight, held one month: MAGIC best fifth (and best tenth); ACQ cheapest fifth; FSCORE 7-9 (v 0-3); COMBO = best 30% on
 MAGIC and FSCORE >= 6. A month's return above +200% is cut to +200% (bad-print guard). No dealing costs (reported: none; small and micro spreads are wide).
SCORE as doc 419: list minus its band's universe, % a year, t on the monthly series, years ahead, 2012-18 and 2019-26, last five years; best minus worst.
VERSION 2 (23 Dec 2026, after checker 438; same rules and pass mark, data faults corrected): only figures filed in US dollars (and share counts) are read, so
 foreign filers reporting in other currencies drop out; a figure is used only if it was filed within 270 days of its period end (stops a restated figure
 being picked up under an old year: the 0.7% look-ahead); the share count is the balance-sheet / cover-page count where the two agree within 5x, the
 larger of the two then (multiple share classes), and where they differ by about 1,000 or 1,000,000 the one in single units; a market value more than 500
 times total assets is scaled down by 1,000 (and under 1/2000 of assets scaled up); the $1 floor is applied to the price as it was quoted at the time
 (before later splits); adjusted prices at or below zero are dropped; Exxon and four other S&P 500 names that had no price column are in.
PASS (per band) = ahead by more than 2% a year with t above 2, ahead in both halves and over the last five years. Not final until rebuilt by the checker."""
import glob, os, re, numpy as np, pandas as pd
src = open("src/research/value_history_v2.py").read(); P = "data_fund/"; exec(src[src.index("FLOW = {"):src.index("def annual(t):")]); body = src[src.index("def annual(t):"):src.index("rows = []; mends")]
def load_facts(t): return pd.read_csv(f"data_fund/{t}.csv.gz") if os.path.exists(f"data_fund/{t}.csv.gz") else pd.read_csv(f"data_fund/wide/{t}.csv.gz")
exec(body.replace('d = pd.read_csv(f"{P}{t}.csv.gz")', 'd = load_facts(t)').replace('d = d[d.form.isin(["10-K", "10-K/A", "10-KT"])]', 'd = d[d.form.isin(["10-K", "10-K/A", "10-KT", "20-F", "20-F/A", "40-F"])]; d = d[d.unit.isin(["USD", "shares"]) & ((d.filed - d.end).dt.days <= 270)]'))
RAW = pd.read_csv("data_fund/wide_px/monthly_raw.csv.gz", index_col=0, parse_dates=True); ADJ = pd.read_csv("data_fund/wide_px/monthly_adj.csv.gz", index_col=0, parse_dates=True); DV = pd.read_csv("data_fund/wide_px/monthly_dollar_volume.csv.gz", index_col=0, parse_dates=True)
SP = pd.read_csv("data_fund/wide_px/splits.csv", parse_dates=["date"]); mends = pd.date_range("2012-06-30", "2026-11-30", freq="ME"); rows = []; nt = 0; skipped = 0
T = sorted(set(os.path.basename(f)[:-7] for f in glob.glob("data_fund/wide/*.csv.gz")) | (set(os.path.basename(f)[:-7] for f in glob.glob("data_fund/*.csv.gz")) & set(RAW.columns)))
for t in T:
    if t not in RAW.columns or t in ("GOOG", "BRK.B", "nan"): continue
    try: A = annual(t)
    except Exception: skipped += 1; continue
    if A is None or len(A) < 2: continue
    A = A.assign(avail=pd.to_datetime(A.avail, errors="coerce").astype("datetime64[ns]")).dropna(subset=["avail"]).sort_values("avail")
    if len(A) < 2: continue
    M = pd.DataFrame({"date": mends.astype("datetime64[ns]"), "px": RAW[t].reindex(mends).values, "dv": DV[t].reindex(mends).values}); am = ADJ[t].reindex(pd.date_range("2012-05-31", "2026-12-31", freq="ME")); am = am.where(am > 0); M["ret1"] = (am.shift(-1) / am - 1).reindex(mends).values
    M = pd.merge_asof(M, A.reset_index(drop=True), left_on="date", right_on="avail") if True else None; M = M[M.avail.notna() & ((M.date - M.avail).dt.days <= 550) & M.px.notna()]
    if M.empty: continue
    spl = SP[SP.ticker == t].set_index("date").ratio; fac = M.avail.map(lambda e: float(spl[spl.index > e].prod()) if (spl.index > e).any() else 1.0)
    q = M.shb / M.sh; shares = np.where(q.isna(), M.shs, np.where(q > 5, M.shb, np.where(q < 0.2, M.sh, np.maximum(M.sh.fillna(0), M.shb.fillna(0))))); M["mcap"] = shares * fac * M.px
    M.loc[M.mcap > 500 * M.ta, "mcap"] /= 1000; M.loc[(M.mcap > 0) & (M.mcap < M.ta / 2000), "mcap"] *= 1000
    M["px_then"] = M.px * M.date.map(lambda e: float(spl[spl.index > e].prod()) if (spl.index > e).any() else 1.0); M["ticker"] = t; rows.append(M); nt += 1
Z = pd.concat(rows, ignore_index=True); Z = Z[(Z.mcap >= 5e7) & (Z.px_then >= 1) & (Z.dv >= 1e5) & (Z.ret1 > -1)].dropna(subset=["ret1"]).reset_index(drop=True); Z["ret1"] = Z.ret1.clip(upper=2.0)
Z["band"] = pd.cut(Z.mcap, [5e7, 3e8, 2e9, 1e10, 1e16], labels=["MICRO $50-300m", "SMALL $300m-2bn", "MID $2-10bn", "LARGE $10bn+"], right=False)
Z["ev"] = Z.mcap + Z.ltd.fillna(0) + Z["std"].fillna(0) - Z.cash.fillna(0) + Z.mi.fillna(0); nwc = (Z.ca - Z.cash.fillna(0)) - (Z.cl - Z["std"].fillna(0)); Z["cap"] = nwc.clip(lower=0) + Z.ppe
Z["ey"] = Z.opx / Z.ev; Z["roc"] = Z.opx / Z.cap; Z["evebit"] = np.where((Z.opx > 0) & (Z.ev > 0), Z.ev / Z.opx, np.nan)
el = Z.ca.notna() & Z.cl.notna() & Z.ey.notna() & Z.roc.notna() & (Z.ey > 0) & (Z.cap > 0) & (Z.ev > 0); g = Z[el].groupby(["date", "band"], observed=True)
Z.loc[el, "mf"] = g.ey.rank(ascending=False) + g.roc.rank(ascending=False); Z.loc[el, "mf_pct"] = Z[el].groupby(["date", "band"], observed=True).mf.rank(pct=True); Z.loc[el, "acq_pct"] = Z[el].groupby(["date", "band"], observed=True).evebit.rank(pct=True)
out = [f"companies with accounts and prices: {nt} (accounts unreadable {skipped}); share-months after the floors {len(Z)}; a month: " + ", ".join(f"{b} {int(Z[Z.band == b].groupby('date').size().median())}" for b in Z.band.cat.categories)]
def score(Zb, uni, lab, best, worst=None):
    b = Zb[best].groupby("date").ret1.mean(); x = (b - uni).dropna(); n = Zb[best].groupby("date").size().median(); ann = lambda s: 100 * 12 * s.mean()
    t = x.mean() / (x.std() / len(x) ** .5); yr = x.groupby(x.index.year).sum(); h1, h2 = x[x.index.year <= 2018], x[x.index.year >= 2019]; l5 = x[x.index >= x.index.max() - pd.DateOffset(years=5)]
    s = f"  {lab:22s} {n:4.0f} names {100*((1+b).prod()**(12/len(b))-1):5.1f}%/yr  v band {ann(x):+5.1f}%/yr (t {t:+.1f})  yrs ahead {(yr>0).sum()}/{len(yr)}  2012-18 {ann(h1):+5.1f}  2019-26 {ann(h2):+5.1f}  last 5y {ann(l5):+5.1f}  worst 12m {100*x.rolling(12).sum().min():+.0f}%"
    if worst is not None: ls = (b - Zb[worst].groupby("date").ret1.mean()).dropna(); s += f"  | best-worst {ann(ls):+5.1f} (t {ls.mean()/(ls.std()/len(ls)**.5):+.1f})"
    return s + ("  PASS" if (ann(x) > 2 and t > 2 and ann(h1) > 0 and ann(h2) > 0 and ann(l5) > 0) else "")
for bnd in list(Z.band.cat.categories)[::-1] + ["ALL"]:
    Zb = Z if bnd == "ALL" else Z[Z.band == bnd]; uni = Zb.groupby("date").ret1.mean(); out.append(f"== {bnd}: band universe {100*((1+uni).prod()**(12/len(uni))-1):.1f}%/yr equal weight; eligible for formulas 1-2 a month about {int(Zb[Zb.mf_pct.notna()].groupby('date').size().median())}")
    out += [score(Zb, uni, "MAGIC best fifth", Zb.mf_pct <= 0.2, Zb.mf_pct > 0.8), score(Zb, uni, "MAGIC best tenth", Zb.mf_pct <= 0.1, Zb.mf_pct > 0.9), score(Zb, uni, "ACQ cheapest fifth", Zb.acq_pct <= 0.2, Zb.acq_pct > 0.8),
            score(Zb, uni, "FSCORE 7-9", Zb.f >= 7, Zb.f <= 3), score(Zb, uni, "COMBO magic30 & F>=6", (Zb.mf_pct <= 0.3) & (Zb.f >= 6))]
print("\n".join(out)); open("runs/research/value_wide.txt", "w").write("\n".join(out))
Z[["date", "ticker", "band", "mcap", "ev", "opx", "ey", "roc", "evebit", "f", "mf_pct", "acq_pct", "ret1", "px", "dv", "avail", "rev", "ni", "cfo", "ta", "ltd", "cash", "gp", "shs", "fy_end"]].round(5).to_csv("runs/research/value_wide_panel.csv.gz", index=False)
