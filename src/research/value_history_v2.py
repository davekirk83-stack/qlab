"""Doc 419 - history test of the four published value formulas on filing-dated accounts (follows docs 408/410; DK 21 Dec "Go for it", 22 Dec gave
the contact e-mail for the SEC). Rules fixed before the run.
PUBLISHED RESULT BEING REBUILT: Schwartz & Hanauer (2024) via Alpha Architect: US 1963-2022 ex microcaps, best-minus-worst tenth 5.6-6.4% a year for
Magic Formula, Acquirer's Multiple, Piotroski F-Score, Conservative Formula; weaker after 2000; lagged the market 2018-20.
DATA: SEC EDGAR company facts for the 500 US shares (data_fund/*.csv.gz), every figure used ONLY from the date it was first filed (annual report, 10-K);
market value = filed share count (diluted weighted average of the latest filed year; split-adjusted) x close on the formation date (data_fund/px);
returns from dividend-adjusted closes (data_stocks). Universe each month = shares that were S&P 500 members that day AND have a price file.
KNOWN LIMIT, stated up front: only 31 of the 737 shares that left the index have files, so failures and takeovers are mostly missing; this flatters every
long list and the universe alike. The comparison that matters is list v universe on the same names.
FORMATION: every month-end from June 2011 (two filed years needed) to Nov 2026; accounts = latest annual report filed on or before that day and not
more than 18 months old; hold one month; equal weight. Financial Services, Utilities, Real Estate excluded from formulas 1-2 (sector from today's label).
 1 MAGIC   rank on operating income / enterprise value plus rank on operating income / (working capital ex cash, floored at 0, + net fixed assets)
 2 ACQ     enterprise value / operating income, lowest positive
 3 FSCORE  Piotroski nine tests on the two latest filed years; a missing figure fails its test.  High = 7-9, low = 0-3
 4 CONS    less volatile half (3-year daily volatility), then rank on 12-minus-1-month momentum plus rank on net payout (dividends + buybacks) / market value
 5 COMBO   the doc 408 list: best 30% on MAGIC, FSCORE >= 6, price above its 200-day average
 Enterprise value = market value + long-term debt + current debt - cash and short-term investments (+ minority interest where filed).
SCORE: monthly return of the best fifth (or the list) minus the equal-weight universe, and best fifth minus worst fifth; % a year; t on the monthly series;
years ahead; 2011-17 and 2018-26 separately; last 5 years; worst 12 months against the universe.
PASS for use in the share account: list ahead of the universe by more than 2% a year with t above 2, ahead in both halves, and ahead over the last 5 years.
5 formulas, one comparison each. Turnover and dealing costs are not in the score (monthly re-ranking of slow accounts; reported as average months held).
Not final until rebuilt by the independent checker.
VERSION 2 (22 Dec 2026, doc 437): the SAME rules and pass mark, with the data faults checker 419 found corrected and nothing else changed:
 a share counts filed in thousands or millions scaled up (an S&P 500 member cannot be worth under $300m: multiply by 1,000 until it is, at most twice);
 b splits counted from the FILING date of the accounts, not the year-end (a count filed after a split is already on the new basis);
 c a year is kept if total assets were filed, even when the NetIncomeLoss tag is missing (alternates added);
 d the newer net-fixed-assets tag added (finance-lease form, used from about 2021);
 e Exxon's accounts restored (filed under its previous SEC registration until May 2026);
 f index membership joined across renames (Facebook to Meta, Anthem to Elevance and others); Alphabet counted once (GOOGL).
 The operating-income substitute where the tag is missing (pre-tax income + interest expense) is unchanged and now stated here."""
import glob, os, numpy as np, pandas as pd
P = "data_fund/"; snap = pd.read_csv("data_fund/yf/snapshot.csv").set_index("ticker"); MEM = pd.read_csv("data_stocks_sp500_membership.csv", parse_dates=["start_date", "end_date"])
EXCL = {"Financial Services", "Utilities", "Real Estate"}
ALIAS = {"META": ["FB"], "ELV": ["ANTM", "WLP"], "BKNG": ["PCLN"], "WELL": ["HCN"], "CPRI": ["KORS"], "CTRA": ["COG"], "PARA": ["VIAC", "CBS"], "RTX": ["UTX"], "TFC": ["BBT"], "LHX": ["HRS"], "J": ["JEC"],
         "GEN": ["NLOK", "SYMC"], "GL": ["TMK"], "COR": ["ABC"], "FI": ["FISV"], "EG": ["RE"], "RVTY": ["PKI"], "DAY": ["CDAY"], "CPAY": ["FLT"], "DOC": ["PEAK", "HCP"], "WTW": ["WLTW"], "BALL": ["BLL"]}
FLOW = {"rev": ["Revenues", "RevenueFromContractWithCustomerExcludingAssessedTax", "RevenueFromContractWithCustomerIncludingAssessedTax", "SalesRevenueNet", "SalesRevenueGoodsNet"],
        "cor": ["CostOfRevenue", "CostOfGoodsAndServicesSold", "CostOfGoodsSold"], "gp": ["GrossProfit"], "op": ["OperatingIncomeLoss"],
        "pre": ["IncomeLossFromContinuingOperationsBeforeIncomeTaxesExtraordinaryItemsNoncontrollingInterest", "IncomeLossFromContinuingOperationsBeforeIncomeTaxesMinorityInterestAndIncomeLossFromEquityMethodInvestments"],
        "intx": ["InterestExpense", "InterestExpenseNonoperating"], "ni": ["NetIncomeLoss", "ProfitLoss", "NetIncomeLossAvailableToCommonStockholdersBasic", "IncomeLossFromContinuingOperations"], "cfo": ["NetCashProvidedByUsedInOperatingActivities"],
        "div": ["PaymentsOfDividends", "PaymentsOfDividendsCommonStock"], "bb": ["PaymentsForRepurchaseOfCommonStock"], "sh": ["WeightedAverageNumberOfDilutedSharesOutstanding", "WeightedAverageNumberOfSharesOutstandingBasic"]}
STOCK = {"ta": ["Assets"], "ca": ["AssetsCurrent"], "cl": ["LiabilitiesCurrent"], "ltd": ["LongTermDebtNoncurrent", "LongTermDebt", "LongTermDebtAndCapitalLeaseObligations"],
         "std": ["DebtCurrent", "LongTermDebtCurrent", "ShortTermBorrowings", "CommercialPaper"], "cash": ["CashCashEquivalentsAndShortTermInvestments", "CashAndCashEquivalentsAtCarryingValue"],
         "ppe": ["PropertyPlantAndEquipmentNet", "PropertyPlantAndEquipmentAndFinanceLeaseRightOfUseAssetAfterAccumulatedDepreciationAndAmortization"], "mi": ["MinorityInterest"], "shb": ["CommonStockSharesOutstanding", "EntityCommonStockSharesOutstanding"]}
def annual(t):
    d = pd.read_csv(f"{P}{t}.csv.gz")
    for c_ in ("start", "end", "filed"): d[c_] = pd.to_datetime(d[c_], errors="coerce")
    d = d[d.form.isin(["10-K", "10-K/A", "10-KT"])]
    if d.empty: return None
    fl = d[d.start.notna()]; fl = fl[((fl.end - fl.start).dt.days.between(340, 385))]; st = d[d.start.isna()]
    def first(x, names):
        for nm in names:
            y = x[x.tag == nm]
            if len(y): return y.sort_values("filed").groupby("end").first()[["val", "filed"]]
        return pd.DataFrame(columns=["val", "filed"])
    ni = first(fl, FLOW["ni"]); ta = first(st, STOCK["ta"])
    if ni.empty and ta.empty: return None
    idx = ni.index.union(ta.index); A = pd.DataFrame(index=idx); A["avail"] = ni.filed.reindex(idx).fillna(ta.filed.reindex(idx))
    for k, names in FLOW.items():
        # take the first tag that has the year; fill gaps from the alternates
        s = pd.Series(np.nan, index=A.index)
        for nm in names:
            y = fl[fl.tag == nm]
            if len(y): s = s.fillna(y.sort_values("filed").groupby("end").val.first().reindex(A.index))
        A[k] = s
    for k, names in STOCK.items():
        s = pd.Series(np.nan, index=A.index)
        for nm in names:
            y = st[st.tag == nm]
            if len(y): s = s.fillna(y.sort_values("filed").groupby("end").val.first().reindex(A.index))
        A[k] = s
    A["gp"] = A.gp.fillna(A.rev - A.cor); A["opx"] = A.op.fillna(A.pre + A.intx.fillna(0)); A["shs"] = A.sh.fillna(A.shb)
    A = A.sort_index(); A["gap"] = A.index.to_series().diff().dt.days; L = A.shift(1); okp = A.gap.between(330, 400)
    roa, roal = A.ni / A.ta, L.ni / L.ta; lev, levl = A.ltd.fillna(0) / A.ta, L.ltd.fillna(0) / L.ta
    T = [A.ni > 0, A.cfo > 0, roa > roal, A.cfo > A.ni, lev < levl, (A.ca / A.cl) > (L.ca / L.cl), A.shs <= L.shs * 1.001, (A.gp / A.rev) > (L.gp / L.rev), (A.rev / A.ta) > (L.rev / L.ta)]
    A["f"] = sum(x.fillna(False).astype(int) for x in T); A.loc[~okp, "f"] = np.nan
    A["fy_end"] = A.index; A = A.sort_values("avail"); A = A[A.avail.notna()]; return A
rows = []; mends = pd.date_range("2011-06-30", "2026-11-30", freq="ME"); nt = 0
for f in sorted(glob.glob(P + "*.csv.gz")):
    t = os.path.basename(f)[:-7]
    if t in ("GOOG", "BRK.B"): continue   # v2: one line per company
    if not os.path.exists(f"{P}px/{t}.csv.gz") or not os.path.exists(f"data_stocks/{t}.csv.gz"): continue
    A = annual(t)
    if A is None or len(A) < 2: continue
    px = pd.read_csv(f"{P}px/{t}.csv.gz", index_col=0, parse_dates=True); px.index = px.index.tz_localize(None) if px.index.tz is not None else px.index
    adj = pd.read_csv(f"data_stocks/{t}.csv.gz", index_col=0, parse_dates=True).Close
    px = px[~px.index.duplicated()].sort_index(); adj = adj[~adj.index.duplicated()].sort_index(); adj.index = adj.index.tz_localize(None) if adj.index.tz is not None else adj.index
    spl = px["Stock Splits"].replace(0, np.nan).dropna()
    M = pd.DataFrame({"date": mends}); cl = px.Close.reindex(px.index.union(mends)).ffill().reindex(mends); M["px"] = cl.values
    am = adj.reindex(adj.index.union(mends)).ffill().reindex(mends); M["ret1"] = (am.shift(-1) / am - 1).values; M["mom"] = (am.shift(1) / am.shift(12) - 1).values
    dr = adj.pct_change(); M["vol"] = dr.rolling(756, min_periods=250).std().reindex(adj.index.union(mends)).ffill().reindex(mends).values
    M["a200"] = (adj > adj.rolling(200).mean()).reindex(adj.index.union(mends)).ffill().reindex(mends).values
    M = pd.merge_asof(M, A.reset_index(drop=True), left_on="date", right_on="avail"); M = M[M.avail.notna() & ((M.date - M.avail).dt.days <= 550)]
    if M.empty: continue
    fac = M.avail.map(lambda e: float(spl[spl.index > e].prod()) if (spl.index > e).any() else 1.0)   # v2: splits after the FILING date put the filed count on today's basis, as Close is
    M["mcap"] = M.shs * fac * M.px
    for _ in range(2): M.loc[(M.mcap > 0) & (M.mcap < 3e8), "mcap"] *= 1000   # v2: counts filed in thousands / millions
    mm = MEM[MEM.ticker.isin([t] + ALIAS.get(t, []))]; ok = np.zeros(len(M), bool)
    for _, r in mm.iterrows(): ok |= (M.date >= r.start_date).values & ((M.date <= r.end_date).values if pd.notna(r.end_date) else True)
    M = M[ok]; M["ticker"] = t; M["sector"] = snap.sector.get(t, np.nan) if t in snap.index else np.nan; rows.append(M); nt += 1
Z = pd.concat(rows, ignore_index=True); Z = Z[Z.mcap > 0].dropna(subset=["ret1"]).reset_index(drop=True)
Z["ev"] = Z.mcap + Z.ltd.fillna(0) + Z["std"].fillna(0) - Z.cash.fillna(0) + Z.mi.fillna(0)
nwc = (Z.ca - Z.cash.fillna(0)) - (Z.cl - Z["std"].fillna(0)); Z["cap"] = nwc.clip(lower=0) + Z.ppe; Z["ey"] = Z.opx / Z.ev; Z["roc"] = Z.opx / Z.cap
Z["evebit"] = np.where((Z.opx > 0) & (Z.ev > 0), Z.ev / Z.opx, np.nan); Z["pay"] = (Z["div"].fillna(0) + Z.bb.fillna(0)) / Z.mcap
el = ~Z.sector.isin(EXCL) & Z.sector.notna() & Z.ey.notna() & Z.roc.notna() & (Z.ey > 0) & (Z.cap > 0) & (Z.ev > 0)
g = Z[el].groupby("date"); Z.loc[el, "mf"] = (g.ey.rank(ascending=False) + g.roc.rank(ascending=False)); Z.loc[el, "mf_pct"] = Z[el].groupby("date").mf.rank(pct=True)
Z.loc[el, "acq_pct"] = Z[el].groupby("date").evebit.rank(pct=True)
lowv = Z.vol <= Z.groupby("date").vol.transform("median"); c = Z[lowv & Z.mom.notna()]; Z.loc[c.index, "cons_pct"] = (c.groupby("date").mom.rank(ascending=False) + c.groupby("date").pay.rank(ascending=False)).groupby(c.date).rank(pct=True)
uni = Z.groupby("date").ret1.mean(); out = [f"shares with accounts, prices and membership: {nt}; share-months {len(Z)}; names a month {int(Z.groupby('date').size().min())}-{int(Z.groupby('date').size().max())}; eligible for formulas 1-2 a month about {int(el.groupby(Z.date).sum().median())}; universe {100*((1+uni).prod()**(12/len(uni))-1):.1f}% a year (equal weight, {uni.index[0].date()} to {uni.index[-1].date()})"]
def score(lab, best, worst=None):
    b = Z[best].groupby("date").ret1.mean(); x = (b - uni).dropna(); n = Z[best].groupby("date").size().median()
    def ann(s): return 100 * 12 * s.mean()
    t = x.mean() / (x.std() / len(x) ** .5); yr = x.groupby(x.index.year).sum(); h1 = x[x.index.year <= 2017]; h2 = x[x.index.year >= 2018]; l5 = x[x.index >= x.index.max() - pd.DateOffset(years=5)]
    w12 = x.rolling(12).sum().min(); s = f"{lab}: about {n:.0f} names, {100*((1+b).prod()**(12/len(b))-1):.1f}% a year, v universe {ann(x):+.1f}% a year (t {t:+.1f}), years ahead {(yr>0).sum()}/{len(yr)}, 2011-17 {ann(h1):+.1f}%, 2018-26 {ann(h2):+.1f}%, last 5 years {ann(l5):+.1f}%, worst 12 months v universe {100*w12:+.1f}%"
    if worst is not None:
        ls = (b - Z[worst].groupby("date").ret1.mean()).dropna(); s += f" | best minus worst {ann(ls):+.1f}% a year (t {ls.mean()/(ls.std()/len(ls)**.5):+.1f})"
    ok = ann(x) > 2 and t > 2 and ann(h1) > 0 and ann(h2) > 0 and ann(l5) > 0; return s + f" | PASS {ok}"
out += [score("1 MAGIC best fifth", Z.mf_pct <= 0.2, Z.mf_pct > 0.8), score("2 ACQ cheapest fifth", Z.acq_pct <= 0.2, Z.acq_pct > 0.8), score("3 FSCORE 7-9", Z.f >= 7, Z.f <= 3),
        score("4 CONS best fifth of the calm half", Z.cons_pct <= 0.2, Z.cons_pct > 0.8), score("5 COMBO (doc 408 list)", (Z.mf_pct <= 0.3) & (Z.f >= 6) & (Z.a200 == True)),
        score("  COMBO without the 200-day test", (Z.mf_pct <= 0.3) & (Z.f >= 6)), score("  MAGIC best tenth", Z.mf_pct <= 0.1, Z.mf_pct > 0.9)]
print("\n".join(out)); open("runs/research/value_history_v2.txt", "w").write("\n".join(out))
Z[["date", "ticker", "sector", "mcap", "ev", "opx", "ey", "roc", "evebit", "f", "pay", "mom", "vol", "a200", "mf_pct", "acq_pct", "cons_pct", "ret1", "avail", "fy_end"]].round(5).to_csv("runs/research/value_history_panel_v2.csv.gz", index=False)
