# Section 1 — daily paper books — Monday 14 December 2026

Simulated ledger only (CAP-021). No live order, account, credential or capital at any point.

## Run conditions

- **Investing crash alert: AMBER.** File "CRASH ALERT — AMBER — 2026-10-16" (PA Operation > 01 Capital), dated 16 Oct 2026 — 59 days old, the newest CRASH ALERT in the folder. Per the 16 Nov rule change, age does not make it unreadable; the crash watch only files a new alert when the level changes. AMBER requires no action, so the books were not tightened.
- **Kill switch: could not be read this run.** The Cloudflare connector is disconnected, so pb_halt was unreadable. runs/HALT.json was left at its last known state (inactive, last written 11 Dec) and was not rewritten. The books therefore ran normally. If a halt was set in D1 since 11 Dec, this run did not honour it.
- **D1 writes: none applied.** All 2,182 statements from the 14 books are queued in runs/pending_d1_2026-12-14.sql, committed and pushed, for the next run's STEP 0b to apply. No day's record was dropped.
- Not the 1st of the month — no profit allocation.
- The project "Old ops Manager File - Failed" refused this log: it is at its maximum size. Filed here instead.

## Books

| # | Book | Yesterday | Today | Move | Open | Closed today |
|---|---|---|---|---|---|---|
| 1 | Keltner v1 | $1,681.87 | $1,681.87 | — | 0 | 0 (gate OFF: 0.337 vs 200d 0.462) |
| 2 | Range v2.2 | $2,521.04 | $2,550.70 | +$29.66 | 22 | 39 |
| 3 | ETF v3 | $1,787.30 | $1,787.30 | — | 10 | 0 |
| 4 | Death-cross short | $2,610.08 | $2,610.08 | — | 4 | 0 |
| 5 | Golden-cross long | $2,000.00 | $2,000.00 | — | 0 | 0 (never traded) |
| 6 | Range v3 mid-target | $3,145.49 | $3,227.31 | +$81.82 | 3 | 73 |
| 7 | Ignition v1 (NQ) | $4,022.90 | $4,022.90 | — | 0 | 0 |
| 8 | Range v3-IDX | $1,993.12 | $1,994.15 | +$1.03 | 1 (DAX) | 1 (WALLST) |
| 9 | AO saucer BTC/ETH | $1,990.55 | $1,990.55 | — | 0 | 0 |
| 10 | AO saucer v9.1 (10 coins) | $2,000.00 | $2,000.00 | — | 0 | 0 |
| 11 | Stock pivots MV | $2,000.00 | $2,000.00 | — | 0 | 0 |
| 11 | Stock pivots EP | $1,974.85 | $1,974.85 | — | 1 (CAL) | 0 |
| 12 | Daily retest | $1,812.05 | $1,812.05 | — | 6 | 0 |
| 13 | Combined IG | GBP 439.85 | GBP 439.85 | — | — | 0 |
| 14 | Revolut X | GBP 575.24 | GBP 585.99 | +GBP 10.75 | — | 35 |

### Real vs shadow (the gap is the result)

- Death-cross short: real $2,610.08, shadow $2,497.34 — gap +$112.74. 29 real trips closed to date.
- Golden-cross long: real $2,000.00, shadow $2,000.00 — gap $0. v1.1 variant (own EMA200 gate) real $1,877.82 / shadow $1,856.72, gap +$21.10.
- Ignition v1: real $4,022.90, shadow $1,763.41 — gap +$2,259.49. 101 closed, win 78%, nothing open. US-hours candidate $3,083.06 / $2,005.82, gap +$1,077.24; v1.1 $2,781.80 / $1,913.21, gap +$868.59.
- Range v3-IDX: real $1,994.15, shadow $1,997.72 — gap -$3.56. WALLST closed 1 (sold, +0.21%), DAX 1 open, NQ nothing.
- AO saucer BTC/ETH: real $1,990.55, shadow $2,000.00 — gap -$9.45. Both coins' trend UP, no entries open.
- AO saucer v9.1: real $2,000.00, shadow $2,000.00 — gap $0; cloud-above variant $2,000.00. Trend UP on BTC ETH XRP DOGE AVAX LTC DOT, DOWN on SOL ADA LINK. Beside book 9: +$9.45.
- Stock pivots: MV real/shadow both $2,000.00, cloud $2,000.00. EP real $1,974.85 / shadow $1,990.88, gap -$16.03, cloud $1,988.98. No completed US session to process (Friday 11 Dec already booked).
- Daily retest: real $1,812.05, shadow $1,834.84 — gap -$22.79. Open: TLT, VNQ, IEF, AEROUSD, DOTUSD, EWY. Data healthy (27 coins, 60 ETFs).
- Range v3 vs Range v2.2: $3,227.31 vs $2,550.70 — v3 minus v2.2 = +$676.61.
- Combined IG: GBP 439.85, max drawdown -13.5%, against Ignition alone at the same risk GBP 518.59 — gap -GBP 78.74. Engines: Ignition +GBP 15.01 (7 closed), Range ladder -GBP 75.17 (23 closed), news-day fade GBP 0.00 (0 closed). Variant v2 (+ US 500 and FTSE ladders) GBP 404.39, max DD -20.2%, 82 closed — v2 minus v13 = -GBP 35.46; within v2: Ignition +GBP 7.22, Range -GBP 75.84, news GBP 0.00, US 500 ladder -GBP 31.95, FTSE ladder +GBP 4.95.
- Revolut X: GBP 585.99, max drawdown -5.2%, 1,144 episodes. Coinbase twin GBP 559.46 (778 episodes) — gap +GBP 26.53, the venue's price advantage.

### Concentration check (vs Hyperliquid consistent winners, 53% win / 81% from top 5% — doc 73)

- Range v2.2: 2,438 trips, win 51%, top 5% = 23% of gross winnings
- ETF v3: 610 trips, win 39%, top 5% = 39%
- Range v3 (mid): 3,131 trips, win 74%, top 5% = 18%; v3.1 variant 2,826 trips, win 81%, top 5% = 17%
- Ignition v1: 98 recorded real trips, win 80%, top 5% = 44% (the book's own cumulative figure is 101 trips at 78%; three early trips predate the trade table)
- Range v3-IDX: 171 trips, win 65%, top 5% = 23%
- Revolut X: 1,144 trips, win 70%, top 5% = 17%; Coinbase twin 778 trips, win 71%, 18%

All six remain much less top-heavy than the Hyperliquid benchmark.

### Running record since start

From $2,000 each: Keltner -$318.13; Range v2.2 +$550.70; ETF v3 -$212.70; Death-cross +$610.08; Golden-cross $0.00; Range v3 +$1,227.31; Ignition +$2,022.90; Range v3-IDX -$5.85; AO BTC/ETH -$9.45; AO v9.1 $0.00; Pivots MV $0.00 / EP -$25.15; Daily retest -$187.95. From GBP 500: Combined IG -GBP 60.15; Revolut X +GBP 85.99.

## Data notes

- Book 7 bars to 13 Dec 23:55 UTC; book 8 WALLST/DAX/NQ all to 13 Dec; book 13 to 13 Dec. No stale instruments.
- Book 11 daily universe 2,611 stocks (above the 2,000 floor); no Yahoo throttling. Book 12 got all 60 ETFs.
- Dukascopy dropped nine connections mid-transfer during book 13's first attempt; the rerun completed with no gaps.
