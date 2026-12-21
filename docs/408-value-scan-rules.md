# 408 — Value scan: rules fixed before the first full run (21 Dec 2026)

Universe: the 500 US and 100 UK shares in `data_stocks`. Data: `data_fund/yf` (yfinance snapshot and last 4 annual statements).
Each formula is built as published. No fitting; nothing is chosen after seeing the list.

1. **Magic Formula (Greenblatt).** Exclude Financial Services, Utilities and Real Estate. Earnings yield = EBIT / enterprise value. Return on capital = EBIT / (net working capital + net fixed assets). Rank each (1 = best), add the ranks, lowest total is best. EBIT from latest annual statement; enterprise value from the snapshot.
2. **Acquirer's Multiple (Carlisle).** Same exclusions. Enterprise value / EBIT, lowest positive is best.
3. **Piotroski F-Score (0–9).** Latest year v the year before: net income > 0; operating cash flow > 0; return on assets up; cash flow > net income; long-term debt / assets down; current ratio up; no new shares; gross margin up; asset turnover up. As published it is applied to the cheapest fifth by price-to-book; here reported for every share and used as the quality test.
4. **Conservative Formula (van Vliet & Blitz).** Take the less volatile half (3-year daily volatility; 1-year if shorter); within it rank on 12-minus-1-month price momentum and on net payout yield (dividends + buybacks − issuance, over market value); add the ranks.
5. **Combined list ("cheap, good, not falling").** Shares that are: in the best 30% on Magic Formula rank within their market (US, UK separately); F-Score 6 or more; price above its 200-day average. Ordered by Magic Formula rank. Top 30 US, top 10 UK.

Paper ledger: the combined list is recorded monthly at the scan-day close, equal weight, held 12 months, against the equal-weight universe and the S&P 500 / FTSE 100. No orders. Nothing is bought for DK.

Known limits, stated up front: no history test yet (needs filing-dated accounts from SEC EDGAR, which needs a declared contact e-mail); today's index members only; yfinance figures are unaudited by us (spot checks against company filings before any figure is quoted); banks and insurers are outside formulas 1–2 by design.

Pass mark for the ledger (forward): after 12 months, combined list ahead of the equal-weight universe. Until then it is a list of candidates, not a proven edge.

## What the code does, stated exactly (added 21 Dec after the independent check; no rule changed)
- EBIT = operating profit as reported by the company ("Total Operating Income As Reported", 446 of 600 companies), falling back to Yahoo "Operating Income" (which leaves out one-off charges). Changed 21 Dec after the check showed the fallback flattered BAT, Altria and Unilever.
- Enterprise value = market value + year-end total debt − cash and short-term investments + minority interest, all in one currency (not Yahoo's own figure, which mixes currencies).
- Capital = working capital excluding cash and short-term debt, floored at zero, + net fixed assets. With plain working capital the list changes a lot (checker: 20 of 30 US names in common), so this choice matters.
- F-Score: a test with a missing figure counts as failed; figures are taken at the same year-end only; debt ratio "not up" passes when both years are zero; share count tolerance 0.1%.
- One share class per company (larger market value kept) before ranking. Shares with no sector are not ranked.
- Flags in `all.csv`: `stale_accounts` (latest full accounts over 14 months old), `roc_floored`.
- Health insurers classed as Healthcare are ranked (left as is).
