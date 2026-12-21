"""Current company accounts from yfinance (free): snapshot ratios + last ~4 annual
statements, US and UK share lists. For the live 'cheap and good' scan (doc 408).
History for back-testing needs SEC EDGAR (get_fundamentals.py). Data only.
Env: FUND_TICKERS, FUND_N
"""
import os, glob, time, json, gzip
import pandas as pd, yfinance as yf
OUT = "data_fund/yf"; os.makedirs(OUT, exist_ok=True)
tick = os.environ.get("FUND_TICKERS", "")
ticks = [t.strip() for t in tick.split(",") if t.strip()] if tick else sorted(os.path.basename(f)[:-7] for f in glob.glob("data_stocks/*.csv.gz"))
n = int(os.environ.get("FUND_N", "0") or 0)
if n: ticks = ticks[:n]
KEEP = """shortName sector industry currency financialCurrency marketCap enterpriseValue trailingPE forwardPE priceToBook
enterpriseToEbitda enterpriseToRevenue returnOnEquity returnOnAssets freeCashflow operatingCashflow totalDebt totalCash ebitda
totalRevenue grossMargins operatingMargins profitMargins currentRatio debtToEquity beta dividendYield payoutRatio
trailingEps forwardEps bookValue sharesOutstanding currentPrice fiftyTwoWeekHigh fiftyTwoWeekLow twoHundredDayAverage
earningsGrowth revenueGrowth recommendationMean numberOfAnalystOpinions targetMeanPrice""".split()
snap = []; stm = []; bad = []
for i, t in enumerate(ticks):
    y = t if t.endswith(".L") else t.replace(".", "-")
    for a in range(3):
        try:
            tk = yf.Ticker(y); info = tk.info or {}
            r = {"ticker": t}; r.update({k: info.get(k) for k in KEEP}); snap.append(r)
            for nm, df in (("is", tk.income_stmt), ("bs", tk.balance_sheet), ("cf", tk.cashflow)):
                if df is None or df.empty: continue
                d = df.T.reset_index().melt(id_vars="index", var_name="item", value_name="val").dropna()
                d.insert(0, "stmt", nm); d.insert(0, "ticker", t); d = d.rename(columns={"index": "end"}); stm.append(d)
            break
        except Exception as e:
            err = e; time.sleep(5 + 10 * a)
    else: bad.append(t); print("fail", t, err, flush=True)
    time.sleep(0.4)
    if i % 50 == 0: print(i, t, flush=True)
day = pd.Timestamp.utcnow().strftime("%Y-%m-%d")
s = pd.DataFrame(snap); s.insert(1, "asof", day); s.to_csv(f"{OUT}/snapshot.csv", index=False)
s.to_csv(f"{OUT}/snapshot_{day}.csv.gz", index=False)
if stm: pd.concat(stm).to_csv(f"{OUT}/statements.csv.gz", index=False)
print("snapshot", len(s), "with market cap", int(s.marketCap.notna().sum()), "failed", len(bad), bad[:20])
