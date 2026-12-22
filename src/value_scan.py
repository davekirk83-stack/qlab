"""Value scan (doc 408). Rules: docs/408-value-scan-rules.md (fixed before first run).
Reads data_fund/yf + data_stocks. Writes runs/valuescan/. No orders.
"""
import os, glob, numpy as np, pandas as pd
OUT = "runs/valuescan"; os.makedirs(OUT, exist_ok=True)
snap = pd.read_csv("data_fund/yf/snapshot.csv").set_index("ticker")
st = pd.read_csv("data_fund/yf/statements.csv.gz"); st["end"] = pd.to_datetime(st["end"])
EXCL = {"Financial Services", "Utilities", "Real Estate"}
# FX: units of currency per USD from BIS (latest), plus GBp
fx = {"USD": 1.0}
try:
    x = pd.read_csv("data_fxmacro/BIS_WS_XRU.csv.gz")
    cc = [c for c in x.columns if c.lower() in ("currency", "ccy")][0]; dc = [c for c in x.columns if "date" in c.lower() or "time" in c.lower()][0]
    vc = [c for c in x.columns if c.lower() in ("value", "obs_value", "val")][0]
    for k, g in x.dropna(subset=[vc]).sort_values(dc).groupby(cc): fx[k] = float(g[vc].iloc[-1])
except Exception as e: print("fx load problem", e)
def to_usd(v, ccy):
    if ccy == "GBp": return v / 100.0 / fx["GBP"] if "GBP" in fx else np.nan
    return v / fx[ccy] if ccy in fx else np.nan
def item(d, names, k=0):
    """value of the first available item name AT the k-th latest year-end of this company (no sliding to older years)"""
    ends = sorted(d.end.unique(), reverse=True)
    if len(ends) <= k: return np.nan
    for nm in names:
        s = d[(d.item == nm) & (d.end == ends[k])]
        if len(s) and pd.notna(s.val.iloc[0]): return float(s.val.iloc[0])
    return np.nan
rows = []
for t, d in st.groupby("ticker"):
    if t not in snap.index: continue
    ta_ = set(d[d.item == "Total Assets"].end) & set(d[d.item.isin(["Net Income", "Net Income Common Stockholders"])].end)   # only year-ends with a full set of accounts
    d = d[d.end.isin(ta_)]
    if d.empty: continue
    s = snap.loc[t]; I = d[d.stmt == "is"]; B = d[d.stmt == "bs"]; C = d[d.stmt == "cf"]
    fc = s.financialCurrency if isinstance(s.financialCurrency, str) else s.currency
    lc = s.currency
    mcap_usd = to_usd(s.marketCap * (100 if lc == "GBp" else 1), lc) if pd.notna(s.marketCap) else np.nan  # yfinance cap for GBp names is in GBP
    k = (1 / fx[fc]) if fc in fx else np.nan      # statement currency -> USD
    r = {"ticker": t, "name": s.shortName, "sector": s.sector, "mkt": "UK" if t.endswith(".L") else "US", "mcap_usd_bn": mcap_usd / 1e9}
    ebit = item(I, ["Total Operating Income As Reported", "Operating Income", "EBIT"]); debt = item(B, ["Total Debt"]); cash = item(B, ["Cash Cash Equivalents And Short Term Investments", "Cash And Cash Equivalents"])
    mino = item(B, ["Minority Interest"]); mino = 0 if np.isnan(mino) else mino
    ev = mcap_usd + (np.nan_to_num(debt) - np.nan_to_num(cash) + mino) * k
    nwc = item(B, ["Current Assets"]) - np.nan_to_num(cash) - (item(B, ["Current Liabilities"]) - np.nan_to_num(item(B, ["Current Debt And Capital Lease Obligation", "Current Debt"])))
    cap = max(nwc, 0) + item(B, ["Net PPE"]) if pd.notna(nwc) else np.nan
    r["ebit_ev"] = ebit * k / ev if ev and ev > 0 else np.nan
    r["roc"] = ebit / cap if cap and cap > 0 else np.nan
    r["ev_ebit"] = ev / (ebit * k) if ebit and ebit > 0 and ev > 0 else np.nan
    # Piotroski
    def y(k_):
        ta = item(B, ["Total Assets"], k_); ni = item(I, ["Net Income", "Net Income Common Stockholders"], k_); ocf = item(C, ["Operating Cash Flow", "Cash Flow From Continuing Operating Activities"], k_)
        return dict(ta=ta, ni=ni, ocf=ocf, roa=ni / ta if ta else np.nan, lev=np.nan_to_num(item(B, ["Long Term Debt"], k_)) / ta if ta else np.nan,
                    cr=item(B, ["Current Assets"], k_) / item(B, ["Current Liabilities"], k_), sh=item(B, ["Ordinary Shares Number", "Share Issued"], k_),
                    gm=item(I, ["Gross Profit"], k_) / item(I, ["Total Revenue"], k_), at=item(I, ["Total Revenue"], k_) / ta if ta else np.nan)
    a, b = y(0), y(1)
    tests = [a["ni"] > 0, a["ocf"] > 0, a["roa"] > b["roa"], a["ocf"] > a["ni"], a["lev"] < b["lev"] or (a["lev"] == 0 and b["lev"] == 0),
             a["cr"] > b["cr"], a["sh"] <= b["sh"] * 1.001, a["gm"] > b["gm"], a["at"] > b["at"]]
    known = [not (isinstance(v, float) and np.isnan(v)) for v in [a["ni"], a["ocf"], a["roa"] - b["roa"], a["ocf"] - a["ni"], a["lev"] - b["lev"], a["cr"] - b["cr"], a["sh"] - b["sh"], a["gm"] - b["gm"], a["at"] - b["at"]]]
    r["fscore"] = int(sum(bool(v) for v in tests)); r["f_known"] = int(sum(known))
    div = -np.nan_to_num(item(C, ["Cash Dividends Paid", "Common Stock Dividend Paid"])); iss = np.nan_to_num(item(C, ["Net Common Stock Issuance"]))
    r["payout_yld"] = (div - iss) * k / mcap_usd if mcap_usd and mcap_usd > 0 else np.nan
    r["pb"] = s.priceToBook; r["pe"] = s.trailingPE; r["above200"] = bool(s.currentPrice > s.twoHundredDayAverage) if pd.notna(s.twoHundredDayAverage) else False
    r["price"] = s.currentPrice; r["acct_year"] = str(d.end.max().date())
    r["stale_accounts"] = bool((pd.Timestamp(snap["asof"].iloc[0]) - d.end.max()).days > 425); r["roc_floored"] = bool(pd.notna(nwc) and nwc <= 0)
    try:
        p = pd.read_csv(f"data_stocks/{t}.csv.gz", parse_dates=["Date"]).set_index("Date")["Close"]
        r["px_to"] = str(p.index[-1].date()); ret = p.pct_change()
        r["vol3y"] = ret.iloc[-756:].std() * 252 ** .5; r["mom12_1"] = p.iloc[-21] / p.iloc[-252] - 1 if len(p) > 260 else np.nan
    except Exception: r["vol3y"] = r["mom12_1"] = np.nan
    rows.append(r)
df = pd.DataFrame(rows).set_index("ticker")
df = df.sort_values("mcap_usd_bn", ascending=False); df = df[~(df.name.duplicated() & df.name.notna())]  # one share class per company, before any ranking
elig = ~df.sector.isin(EXCL) & df.sector.notna() & df.ebit_ev.notna() & df.roc.notna() & (df.ebit_ev > 0)
df["mf_rank"] = np.nan; df["mf_pct"] = np.nan; df["am_rank"] = np.nan; df["cons_rank"] = np.nan
for m, g in df[elig].groupby("mkt"):
    tot = g.ebit_ev.rank(ascending=False) + g.roc.rank(ascending=False)
    df.loc[g.index, "mf_rank"] = tot.rank(method="first"); df.loc[g.index, "mf_pct"] = tot.rank(pct=True)
    df.loc[g.index, "am_rank"] = g.ev_ebit.rank(method="first")
for m, g in df[df.vol3y.notna() & df.mom12_1.notna() & df.payout_yld.notna()].groupby("mkt"):
    lo = g[g.vol3y <= g.vol3y.median()]
    df.loc[lo.index, "cons_rank"] = (lo.mom12_1.rank(ascending=False) + lo.payout_yld.rank(ascending=False)).rank(method="first")
df["combined"] = (df.mf_pct <= 0.30) & (df.fscore >= 6)   # doc 419 (22 Dec): the price-above-200-day test is dropped - on 2011-26 history it cost the list about 1% a year
df["mf10"] = df.mf_pct <= 0.10                               # doc 419: Magic Formula best tenth, the strongest list in the history test (+2.8 to +3.3% a year over the universe, not statistically reliable)
df = df.sort_values("mcap_usd_bn", ascending=False); dup = df.name.duplicated() & df.name.notna(); df.loc[dup, "combined"] = False  # second share class of the same company
df.round(4).to_csv(f"{OUT}/all.csv")
day = snap["asof"].iloc[0]
cols = ["name", "sector", "mcap_usd_bn", "price", "ev_ebit", "roc", "fscore", "pe", "pb", "mf_rank", "am_rank", "cons_rank", "acct_year", "stale_accounts", "roc_floored"]
def tab(x):
    x = x[cols].copy(); x["name"] = x.name.astype(str).str[:28]; x["sector"] = x.sector.astype(str).str[:18]
    return x.round({"mcap_usd_bn": 1, "ev_ebit": 1, "roc": 2, "pe": 1, "pb": 1}).to_markdown()
with open(f"{OUT}/latest.md", "w") as f:
    f.write(f"# Value scan {day} (doc 408) — candidates, not a proven edge; no orders\n\nShares scanned {len(df)}; eligible for Magic Formula {int(elig.sum())}; accounts via yfinance (spot-check before use). Prices for momentum/volatility to {df.px_to.max()}.\n\n")
    for m, n in (("US", 30), ("UK", 10)):
        c = df[(df.mkt == m) & df.combined].sort_values("mf_rank").head(n)
        f.write(f"## {m}: cheap and good ({len(c)})\n\n{tab(c)}\n\n")
    for m in ("US", "UK"):
        f.write(f"## {m}: Magic Formula best tenth ({int((df[df.mkt == m].mf10).sum())} names; on the paper ledger)\n\n{tab(df[(df.mkt == m) & df.mf10].sort_values('mf_rank'))}\n\n")
        f.write(f"## {m}: Magic Formula top 20\n\n{tab(df[df.mkt == m].sort_values('mf_rank').head(20))}\n\n")
        f.write(f"## {m}: Acquirer's Multiple top 20\n\n{tab(df[df.mkt == m].sort_values('am_rank').head(20))}\n\n")
        f.write(f"## {m}: Conservative Formula top 20\n\n{tab(df[df.mkt == m].sort_values('cons_rank').head(20))}\n\n")
# paper ledger: one entry set per calendar month
L = f"{OUT}/paper.csv"; led = pd.read_csv(L) if os.path.exists(L) else pd.DataFrame(columns=["month", "date", "ticker", "mkt", "price", "mf_rank", "fscore"])
mth = day[:7]
if mth not in set(led.month.astype(str)):
    pick = pd.concat([df[(df.mkt == "US") & df.combined].sort_values("mf_rank").head(30), df[(df.mkt == "UK") & df.combined].sort_values("mf_rank").head(10)])
    add = pick.reset_index()[["ticker", "mkt", "price", "mf_rank", "fscore"]]; add.insert(0, "date", day); add.insert(0, "month", mth); add["list"] = "combined"
    m10 = df[df.mf10].reset_index()[["ticker", "mkt", "price", "mf_rank", "fscore"]]; m10.insert(0, "date", day); m10.insert(0, "month", mth); m10["list"] = "magic_tenth"; add = pd.concat([add, m10])
    pd.concat([led, add]).to_csv(L, index=False); print("ledger: added", len(add), "for", mth)
print(open(f"{OUT}/latest.md").read()[:6000])
