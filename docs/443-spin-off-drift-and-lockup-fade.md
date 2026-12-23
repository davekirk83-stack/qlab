# 443 — Spin-offs (forced selling by index holders) and IPO lock-up expiry, 23 Dec 2026 (checked)

Live account: runs/ig_live/book_eq.json pot.acc = £391.76 (day 2026-12-23; started £493.68). Rules and pass marks committed before each run (d301f35 and the next commit). Scripts src/research/spinoff_443.py, lockup_443b.py, get_form10.py. Independent checker (own code): runs/research/checker443/REPORT.md; reproduced both scripts' numbers to 0.1 point, found no code error.

## Where it came from
Who is forced to trade: holders of a parent company receive shares of a spun-off company that is usually small and outside their mandate, so they sell regardless of value; and pre-IPO holders who are barred from selling for 180 days all become free to sell on a known date. Neither was tested in any earlier doc (lock-up was an open item in 380, 388, 389). Share account held 3-12 months; the lock-up short would be an IG share spread bet.
Data: SEC EDGAR Form 10-12B filings 2008-2026 (475 filers; 183 still listed and priced) from the quarterly index; month-end prices data_fund/wide_px. Month-end data only: the first weeks' forced-selling dip itself cannot be seen.

## A. Spin-offs: buy at the first month-end with a price, hold 12 months (1% cost, vs equal-weight seasoned shares)
1. **Did it make money? Yes on the average, much less once the top events go.**
| E1, 12m | n | mean abnormal | median | ex top 3 | worst entry-year |
|---|---|---|---|---|---|
| All | 88 | +26.4% | +7.6% | +12.2% (checker +6.1%) | -41% (2018) |
| TRAIN 2009-16 | 39 | +10.0% | +11.9% | +6.7% | -20% |
| TEST 2017-25 | 49 | +38.7% | +2.3% | +3.0% | -41% |
SanDisk alone is +1,230%; Biohaven +308%, Grail +223%. 3 and 6 months: +2.5% and +5.0% (not significant). Control, new non-spin listings (n 1,316): -16% abnormal, median -29%: spin-offs hold up where other new listings collapse.
2. **Proven? No.** Year-clustered t 1.94 (script) / 1.82 (checker), 88 events (<100). Survivorship: failed spin-offs are missing, flattering the long. Some Form 10 filers are not spin-offs (e.g. a biotech, Serina). Marks: M1 met (money in both halves), M2 not met.
**Verdict: IN TESTING / paper tracking.** The best part, the first-weeks dip, is not measurable here.

## B. IPO lock-up expiry and new-listing fade (short side)
- Lock-up window (short end L+5, cover end L+7, 922 events): TRAIN -0.4%, TEST +2.2%; placebo window L+2..L+4 pays more (+3.8%). **No timing edge: CLOSED.**
- 12-month fade (1,023): TRAIN -1.2%, TEST +15.3%, but 2020-22 entries average +35.7% and all other TEST years -13.9%: a bubble-unwind, not a rule. 6% of trades lose >100% (squeeze, e.g. GOTU -593%). **CLOSED as a book (lost money in TRAIN; regime-dependent; squeeze risk).** Data fault found by the checker: GMEX (price in millions) in one placebo window; AMR is a renamed old company, not a new listing.

## Next
1. Paper ledger of spin-offs: Form 10 filers not yet priced on 22 Dec: Honeywell Aerospace (HONA), Mobility Global (MBGL), Octave Intelligence (OCTV), Enviri II (NVRI), ADI Global Distribution (ADIG), MSGS Spinco (MSGR), Versigent (VGNT). Record price at first close, 5 days, 1 month, 12 months (daily prices: needs a source other than Yahoo, rate-limited today).
2. Exclude non-spin Form 10 filers by hand; find daily prices for the first 20 days to test the dip itself; add delisted spin-offs.
## Score book demo (312a)
0 'score engine error'; 27 trades, net £0.38 (computed from runs/ig_demo/score_trades.csv).
