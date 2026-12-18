# Reporting log — 18 December 2026 — Section 1, fourteen paper books

Simulated ledger only (CAP-021). No live account, no key, no capital. All fourteen books ran.

## Safety

- **Crash alert: AMBER**, file "CRASH ALERT — AMBER — 2026-10-16", dated 16 Oct 2026 — **63 days old**. It is the only CRASH ALERT file in PA Operation > 01 Capital, and the crash watch only files a new one when the level changes. Under DK's 16 Nov rule change, age does not make it unreadable, so AMBER stands and no action was taken. Flagged because it is past 30 days.
- **Kill switch: OFF.** pb_halt active=0, cleared 16 Nov by DK's decision. runs/HALT.json written to match. No queued D1 writes were waiting.
- All twelve state files present with a start date. No book restarted its clock.

## The books (equity today, move on the day)

| Book | Equity | Day | Since start |
|---|---|---|---|
| 1 Keltner v1 | $1,681.87 | unchanged (gate OFF, 0 open) | -15.9% |
| 2 Range v2.2 | $2,552.13 | -$28.34, 19 closed, 6 open | +27.6% |
| 3 ETF v3 | $1,778.31 | -$13.77, 14 closed, 4 open | -11.1% |
| 4 Death-cross short | $2,561.57 (shadow $2,476.22) | -$8.47, gap +$85.35 | +28.1% |
| 5 Golden-cross long | $2,000.00 (shadow $2,000.00) | no trade since start | 0% |
| 6 Range v3 mid-target | $3,263.94 | -$4.68, 27 closed, 2 open | +63.2% |
| 7 Ignition v1 (NQ) | $4,173.78 (shadow $1,599.20) | +$4.44, gap +$2,574.58 | +108.7% |
| 8 Range v3-IDX | $2,000.20 (shadow $1,998.93) | +$3.00, gap +$1.27 | +0.01% |
| 9 AO saucer (BTC/ETH) | $1,990.55 (shadow $2,000.00) | unchanged, gap -$9.45 | -0.5% |
| 10 AO saucer v9.1 (10 coins) | $2,000.00 (shadow $2,000.00) | unchanged, cloud $2,000.00 | 0% |
| 11 Stock pivots MV / EP | $2,000.00 / $1,963.99 | unchanged | 0% / -1.8% |
| 12 Daily retest | $1,793.57 (shadow $1,834.84) | unchanged, 2 opened | -10.3% |
| 13 Combined IG | GBP 440.85 from GBP 500 | maxDD -13.8% | -11.8% |
| 14 Revolut X spot | GBP 591.61 from GBP 500 | maxDD -5.2% | +18.3% |

## The comparisons that are the result

- **Range v3 vs v2.2:** $3,263.94 vs $2,552.13 - **v3 is $711.81 ahead**. (Its own v3.1 label sits higher again at $3,557.96.)
- **Death-cross:** real minus shadow **+$85.35**, down from +$103.12 yesterday. Two real exits (AAVE -2.9%, XLM +0.7%, both trailing stops) against two shadow exits that did better on net.
- **Ignition v1:** real minus shadow **+$2,574.58**. Three trades on 17 Dec, all three stopped out at breakeven (+0.74 each). Nothing open. US-hours candidate +$1,077.24, v1.1 +$868.59.
- **Range v3-IDX:** real minus shadow **+$1.27**. Five episodes closed (Wall Street 1, Germany 40 4, US Tech 100 none), one Germany 40 position open.
- **AO saucer (book 9):** real minus shadow **-$9.45**. Both BTC and ETH trends up, nothing open, no entries triggered.
- **AO saucer v9.1 (book 10):** flat at $2,000, shadow flat, cloud variant flat. All ten coins' trends up but no saucer taken, so it is **$9.45 ahead of book 9** purely by not having taken book 9's one losing trade.
- **Stock pivots:** MV flat and untraded; EP real $1,963.99 vs shadow $1,992.39 - **-$28.40**, cloud variant $1,988.98. No positions open either side, nothing closed on the 17 Dec session.
- **Daily retest:** real $1,793.57 vs shadow $1,834.84 - **-$41.27**. Nothing closed. Two new longs opened on 17 Dec: DOGE at 0.04558 (stop 0.04181, target 0.08557, 10.6R) and UNI at 3.977 (stop 3.605, target 7.813, 10.3R). Eight open: TLT, VNQ, IEF, AERO, DOT, EWY, DOGE, UNI.
- **Combined IG:** GBP 440.85 against **Ignition alone at the same risk GBP 518.59 - the pool is GBP 77.74 behind**. Ignition made GBP 15.01, the Range ladder lost GBP 74.17, the news-day fade did nothing. Variant v2 (with the US 500 and FTSE ladders) GBP 407.86 at a worse -20.8% drawdown, **GBP 32.99 behind book 13** - the two extra ladders cost money: US 500 -GBP 32.70, FTSE +GBP 8.26.
- **Revolut X:** GBP 591.61 over 1,243 episodes against the Coinbase twin's GBP 527.45 over 742 - **Revolut X GBP 64.16 ahead**. The venue's prices are still not costing anything.

## 50-trip quality check (vs Hyperliquid winners, 53% win / 81% from top 5%, doc 73)

- Book 2 - 2,606 trips, win 50.4%; the top 5% produced 136% of net. Still carried entirely by its tail, worse concentration than the benchmark.
- Book 3 - 657 trips, win 39.1%; net is negative, so the concentration share means nothing.
- Book 6 - 3,330 trips, win 73.8%, top 5% = 47.6% of P&L. Better than the benchmark on both counts.
- Book 7 - 106 trips, win 80.2%, top 5% = 75.4%.
- Book 8 - 191 trips, win 66.5%; net is a rounding error (+0.08% of the book), so the share has no meaning.
- Book 14 - 1,243 trips, win 69.2%, top 5% = 66.1%.

Books 4 (33), 5 (0), 9 (1), 10 (0), 11 (10) and 12 (10) are under 50 closed trips.

## Allocation

Not the 1st. Step 4 skipped, no bucket write.

## Housekeeping

- Data all current to 17 Dec: Nasdaq 5-minute bars to 23:55, Wall Street and Germany 40 saved, US 500 and FTSE 100 topped up for book 13 v2, 27 crypto products, 32 ETFs, 2,615 daily / 2,694 hourly US stocks, 27 coins + 60 ETFs for book 12, all 26 Revolut X coins. No fetch failures, no stale instruments.
- Every SQL file applied to D1 in full. Book 14 was 1,989 statements (1,985 trade rows); applied in eight batches and verified - COUNT(*) = 1985 and the summed ret and gbp columns match the source files exactly. No write refused, no pending file left over.
- Committed and pushed to main (120b14f), after one rebase onto the IG demo runner's push.
- **The claude.ai Project would not accept this log: it is at its maximum size.** Saved here in the repo instead. Removing some older docs or files from the Project would make room.
