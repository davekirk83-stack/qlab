"""Company accounts for the US share list, from SEC EDGAR 'companyfacts' (free, each
figure carries the date it was filed, so tests can use only what was public).
Also unadjusted-for-dividend closes and splits from yfinance, for market value.
Data only. Doc 408.  Env: FUND_TICKERS=AAPL,MSFT (sample)  FUND_N=5
"""
import os, sys, json, time, gzip, glob, csv, io
import urllib.request
UA = os.environ.get("SEC_UA", "")  # SEC requires a declared name + contact email; set by DK, never invented
if not UA: sys.exit("SEC_UA not set - EDGAR needs a declared contact; not run")
OUT = "data_fund"; os.makedirs(OUT + "/px", exist_ok=True)
TAGS = """Revenues RevenueFromContractWithCustomerExcludingAssessedTax RevenueFromContractWithCustomerIncludingAssessedTax
SalesRevenueNet SalesRevenueGoodsNet CostOfRevenue CostOfGoodsAndServicesSold CostOfGoodsSold GrossProfit OperatingIncomeLoss
IncomeLossFromContinuingOperationsBeforeIncomeTaxesExtraordinaryItemsNoncontrollingInterest
IncomeLossFromContinuingOperationsBeforeIncomeTaxesMinorityInterestAndIncomeLossFromEquityMethodInvestments
NetIncomeLoss ProfitLoss InterestExpense InterestExpenseNonoperating IncomeTaxExpenseBenefit DepreciationDepletionAndAmortization
DepreciationAndAmortization DepreciationAmortizationAndAccretionNet Assets AssetsCurrent Liabilities LiabilitiesCurrent
StockholdersEquity StockholdersEquityIncludingPortionAttributableToNoncontrollingInterest LongTermDebt LongTermDebtNoncurrent
LongTermDebtCurrent DebtCurrent ShortTermBorrowings CommercialPaper LongTermDebtAndCapitalLeaseObligations
CashAndCashEquivalentsAtCarryingValue CashCashEquivalentsAndShortTermInvestments ShortTermInvestments
PropertyPlantAndEquipmentNet Goodwill IntangibleAssetsNetExcludingGoodwill NetCashProvidedByUsedInOperatingActivities
PaymentsToAcquirePropertyPlantAndEquipment PaymentsOfDividends PaymentsOfDividendsCommonStock
PaymentsForRepurchaseOfCommonStock WeightedAverageNumberOfDilutedSharesOutstanding
WeightedAverageNumberOfSharesOutstandingBasic CommonStockSharesOutstanding MinorityInterest PreferredStockValue
EntityCommonStockSharesOutstanding""".split()
FORMS = {"10-K", "10-K/A", "10-Q", "10-Q/A", "20-F", "20-F/A", "40-F", "10-KT"}

def get(url, tries=4):
    for i in range(tries):
        try:
            rq = urllib.request.Request(url, headers={"User-Agent": UA, "Accept-Encoding": "gzip"})
            with urllib.request.urlopen(rq, timeout=60) as r:
                b = r.read()
                if r.headers.get("Content-Encoding") == "gzip": b = gzip.decompress(b)
                return b
        except Exception as e:
            err = e; time.sleep(2 + 3 * i)
    print("FAIL", url, err, flush=True); return None

tick = os.environ.get("FUND_TICKERS", "")
if tick: ticks = [t.strip() for t in tick.split(",") if t.strip()]
else:
    ticks = sorted(os.path.basename(f)[:-7] for f in glob.glob("data_stocks/*.csv.gz"))
    ticks = [t for t in ticks if not t.endswith(".L")]
n = int(os.environ.get("FUND_N", "0") or 0)
if n: ticks = ticks[:n]
m = json.loads(get("https://www.sec.gov/files/company_tickers.json"))
cik = {v["ticker"].upper(): int(v["cik_str"]) for v in m.values()}
ok = miss = 0; log = []
for t in ticks:
    c = cik.get(t.upper()) or cik.get(t.upper().replace(".", "-")) or cik.get(t.upper().replace("-", ""))
    if not c: miss += 1; log.append((t, "no_cik", 0)); continue
    b = get(f"https://data.sec.gov/api/xbrl/companyfacts/CIK{c:010d}.json"); time.sleep(0.15)
    if not b: miss += 1; log.append((t, "no_facts", 0)); continue
    d = json.loads(b); rows = []
    for ns in ("us-gaap", "dei", "ifrs-full"):
        for tag, body in d.get("facts", {}).get(ns, {}).items():
            if ns != "ifrs-full" and tag not in TAGS: continue
            if ns == "ifrs-full" and tag not in ("Revenue", "ProfitLoss", "Assets", "Equity", "CashFlowsFromUsedInOperatingActivities"): continue
            for unit, vals in body.get("units", {}).items():
                for v in vals:
                    if v.get("form") not in FORMS: continue
                    rows.append((tag, unit, v.get("start", ""), v["end"], v["val"], v.get("fy", ""), v.get("fp", ""), v["form"], v["filed"]))
    with gzip.open(f"{OUT}/{t}.csv.gz", "wt", newline="") as f:
        w = csv.writer(f); w.writerow("tag unit start end val fy fp form filed".split()); w.writerows(rows)
    ok += 1; log.append((t, "ok", len(rows)))
print("accounts ok", ok, "missing", miss, flush=True)
try:
    import yfinance as yf, pandas as pd
    got = 0
    for i in range(0, len(ticks), 50):
        ch = ticks[i:i + 50]
        df = yf.download([x.replace(".", "-") for x in ch], start="2005-01-01", auto_adjust=False, actions=True,
                         group_by="ticker", progress=False, threads=True)
        for x in ch:
            y = x.replace(".", "-")
            try:
                s = df[y][["Close", "Adj Close", "Stock Splits", "Dividends"]].dropna(subset=["Close"])
                if len(s) < 50: continue
                s.round(4).to_csv(f"{OUT}/px/{x}.csv.gz"); got += 1
            except Exception as e: print("px fail", x, e)
    print("prices ok", got, flush=True)
except Exception as e: print("price step failed", e)
with open(f"{OUT}/_log.csv", "w", newline="") as f:
    w = csv.writer(f); w.writerow(["ticker", "status", "rows"]); w.writerows(log)
