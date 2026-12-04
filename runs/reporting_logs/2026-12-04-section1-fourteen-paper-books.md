# Reporting log — 2026-12-04, Section 1: the fourteen paper books

Simulated ledger only (CAP-021). No live order, account, credential or committed capital.

NOTE: this log lives in the repo because the claude.ai project store is FULL — project_write was
refused for being over the maximum size. Nothing in the project was deleted or changed.

## Kill switch and crash alert
- pb_halt active = 0. Last set 2026-11-16 ("Cleared by DK decision - the 16 Nov EXIT was caused by a
  stale AMBER alert file, not the market"), resume_after null, stored flatten 1 but inert while
  inactive. runs/HALT.json rewritten to match.
- Newest Drive status file: "CRASH ALERT — AMBER — 2026-10-16" (PA Operation > 01 Capital),
  dated 16 Oct 2026, 49 days old. AMBER = no action, so none taken. Flagged per rule (c): older
  than 30 days, which is expected - the crash watch files a new alert only when the level changes.
- No queued pending_d1_*.sql existed.

## State files
All twelve present with a started date (2026-10-15 to 2026-11-01) before any book ran.
Books 13 and 14 have no state file by design.

## The books, 4 December
book                   equity      day       shadow/twin/sibling     gap          since start
1  Keltner v1          $1,681.87   flat      -                       -            -$318.13
2  Range v2.2          $2,401.39   +$17.15   -                       -            +$401.39
3  ETF v3              $1,819.44   -$14.24   -                       -            -$180.56
4  Death-cross short   $2,627.62   +$44.14   $2,632.95               -$5.33       +$627.62
5  Golden-cross long   $2,000.00   flat      $2,000.00                $0.00       flat (never traded)
6  Range v3 mid        $2,796.70   +$51.14   v2.2 $2,401.39          +$395.31     +$796.70
7  Ignition v1 NQ      $4,134.64   -$35.34   $1,626.51               +$2,508.13   +$2,134.64
8  Range v3-IDX        $1,994.24   +$0.45    $2,004.19               -$9.95       -$5.76
9  AO saucer BTC/ETH   $1,990.55   flat      $2,000.00               -$9.45       -$9.45
10 AO saucer v9.1      $2,000.00   flat      $2,000.00                $0.00       flat
11 MV                  $2,000.00   flat      $2,000.00                $0.00       flat
11 EP                  $1,985.79   flat      $1,985.43               +$0.36       -$14.21
12 Daily retest        $1,868.84   -$22.32   $1,873.73               -$4.89       -$131.16
13 Combined IG         £449.79     +£0.03    Ignition alone £525.94  -£76.15      -£50.21
14 Revolut X           £572.53     +£4.93    Coinbase twin £540.45   +£32.08      +£72.53

Variants: book 5 v1.1 $1,924.10 vs shadow $1,933.88 (gap -$9.78, 4 closed) | book 6 v3.1 $2,981.97
(v3 minus v3.1 = -$185.27) | book 7 US-hours $3,174.04 vs shadow $2,026.39 (+$1,147.65, 26 closed)
and v1.1 $2,929.86 vs shadow $1,939.99 (+$989.87, 14 closed) | book 10 cloud-above $2,000.00
(0 closed) | book 11 cloud-above MV and EP both $2,000.00 (0 closed) | book 13 v2 £418.46,
max DD -20.2%, 62 closed (IGN +£11.39, RNG -£70.76, NEWS £0.00, RUS -£25.78, RFT +£3.61),
-£31.33 against book 13.

## Activity
- Book 1 gate OFF (index 0.375 vs 200-day mean 0.471) - 0 signals, 0 open.
- Book 2 16 episodes closed (9 at target, 7 on regime flip), 20 open.
- Book 3 20 episodes closed (8 sold, 7 on a break, 5 on regime), 14 open.
- Book 4 10 real / 9 shadow closed, all on the 3-ATR trail. 0 open.
- Book 5 nothing: no confirmed golden cross passed the BTC EMA200 gate.
- Book 6 39 episodes closed (37 at the mid EMA, 2 stops), 0 open; v3.1 40 closed, 1 open.
- Book 7 four NQ trades on the 3 Dec session: two 45-point stops, two closed at breakeven.
  Bars to 2026-12-03 23:55 UTC - current.
- Book 8 3 episodes, all Germany 40 (one break, two sold). Wall Street 0, US Tech 100 0.
  All three instruments to 2026-12-03 23:45.
- Books 9 and 10 every coin's trend DOWN (book 10: all ten), nothing open, nothing closed.
- Book 11 daily bars 2,618 stocks, hourly 2,706 - no throttling. One new EP entry:
  NET at $378.10, stop $363.19. MV found no pivot.
- Book 12 27 coins and 60 ETFs, clean. Closed IEF at its stop, -1.18R. Opened EEM at 60.55
  (stop 58.75, target 69.23, 4.8R) and NEARUSD at 3.483 (stop 2.931, target 5.994, 4.5R).
  Four open: TLT, VNQ, EEM, NEARUSD.
- Book 13 23 closed in all: Ignition +£19.52 (6), Range -£69.74 (17), news-day fade £0.00 (0).
  Max DD -12.4%.
- Book 14 894 Revolut X episodes against 800 on the Coinbase twin, max DD -5.2%.
  No fetch failure, no stale coin.

## 50-trip quality check (vs Hyperliquid consistent winners: 53% win / 81% from top 5%, doc 73)
- Book 1 (90 trips) win 73.3%; net still negative, so concentration means nothing yet.
- Book 2 (1,993 trips) win 51.1%; top 5% = 125% of net - worse concentration than the benchmark.
- Book 3 (479 trips) win 39.7%; net negative.
- Book 6 (2,530 trips) win 74.4%, top 5% = 44%. Better than the benchmark on both counts.
- Book 7 (87 recorded trips) win 79.3%, top 5% = 69% - crosses 50 for the first time.
- Book 8 (139 trips) win 65.5%; net essentially flat, so concentration means nothing.
- Book 14 Revolut X (894 trips) win 70.9%, top 5% = 51%.
Under 50 closed trips: books 4 (28), 5 (0), 9 (1), 10 (0), 11 (8 EP / 0 MV), 12 (6), 13 (23).

## Allocation
Not the 1st. Step 4 skipped, no bucket write.

## Housekeeping
- Every statement of all fourteen SQL files applied to D1. No write refused, no pending_d1 file
  left. Book 14's file (1,698 statements, 252 KB) was applied in batches and verified:
  SELECT COUNT(*) FROM pb14_trades = 1,694, the 894/800 Revolut-X/Coinbase split matching its
  equity row.
- Book 7's first attempt was cut off at the 10-minute foreground limit after 11 Dukascopy
  connection drops; it was restarted and completed. It replays from its start date every run,
  so nothing was lost.
- Books' memory committed and pushed to main (a rebase onto the IG-vs-paper runner's 5f2880f
  was needed first).
