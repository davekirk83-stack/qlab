# Reporting log — Section 1 daily paper books — 2026-12-07

Simulated ledger only (CAP-021). No live order, account, credential or committed capital.
All fourteen books ran. Pushed to `main`.

Note: this log lives in the repo because the claude.ai project is at its maximum size and
refused the write. Nothing was deleted; DK needs to clear space or accept shorter logs.

## Kill switch and crash alert

- **pb_halt: not active.** The stored row still carries DK's 16 Nov clearance note
  ("the 16 Nov EXIT was caused by a stale AMBER alert file, not the market"). Its
  `flatten` field reads 1 but has no effect while `active=0`. `runs/HALT.json` written
  to match. No book was blocked or flattened.
- **Investing crash alert: AMBER.** Newest file in PA Operation > 01 Capital is
  **"CRASH ALERT — AMBER — 2026-10-16"**, dated 16 October 2026 — **52 days old, so older
  than the 30-day marker**. Under rule (c) as changed by DK on 16 Nov ("Change the rule"),
  age does not make the file unreadable: the crash watch only files a new alert when the
  level changes, so a steady level naturally ages. Level used as written. **No action taken** —
  AMBER requires none, and nothing was tightened or loosened.
- Queued D1 writes: none pending from previous runs.

## The books

| # | Book | Equity | Today | Since start |
|---|---|---|---|---|
| 1 | Keltner v1 | $1,681.87 | unchanged | -$318.13 |
| 2 | Range v2.2 | $2,389.23 | -$19.28 | +$389.23 |
| 3 | ETF v3 | $1,816.44 | unchanged | -$183.56 |
| 4 | Death-cross short | $2,627.62 | unchanged | +$627.62 |
| 5 | Golden-cross long | $2,000.00 | unchanged | $0.00 |
| 6 | Range v3 mid-target | $2,950.81 | +$23.40 | +$950.81 |
| 7 | Ignition v1 (NQ) | $4,139.06 | unchanged | +$2,139.06 |
| 8 | Range v3-IDX | $1,994.09 | unchanged | -$5.91 |
| 9 | AO saucer BTC/ETH | $1,990.55 | unchanged | -$9.45 |
| 10 | AO saucer v9.1 (10 coins) | $2,000.00 | unchanged | $0.00 |
| 11 | Stock pivots MV / EP | $2,000.00 / $1,974.85 | unchanged | $0.00 / -$25.15 |
| 12 | Daily trend-line retest | $1,849.92 | unchanged | -$150.08 |
| 13 | Combined IG (£500) | £449.57 | unchanged | -£50.43 |
| 14 | Revolut X (£500) | £567.99 | +£1.70 | +£67.99 |

Books 7, 8, 11, 13 and the ETF book were unchanged because no new completed session had
arrived — the weekend. Books 7, 8 and 13 all replayed to 6 Dec 23:55 UTC.

### Real minus shadow (the result, never the raw figure)

- **Book 4 (death-cross short):** real $2,627.62, shadow $2,497.34, **gap +$130.27**. The gap
  widened by $96.87 today purely because a shadow short (STRKUSD, random control) was
  stopped out on its trail at -24.9%; the real side did nothing. 2 real entries open.
- **Book 5 (golden-cross long):** real $2,000.00, shadow $2,000.00, **gap $0.00** — the book
  has still never taken a trade. Its registered **v1.1 variant** (own EMA200 gate) is at
  real $1,924.10 / shadow $1,877.73, **gap +$46.37**, 2 open, 4 closed.
- **Book 7 (Ignition v1):** real $4,139.06, shadow $1,683.65, **gap +$2,455.41**; 93 closed,
  win 78%, nothing open. US-hours candidate real $3,174.04 / shadow $2,026.39 (gap +$1,147.65);
  v1.1 real $2,929.86 / shadow $1,939.99 (gap +$989.87).
- **Book 8 (Range v3-IDX):** real $1,994.09, shadow $2,005.52, **gap -$11.43**. No episode
  closed on Wall Street, Germany 40 or the US Tech 100.
- **Book 9 (AO saucer):** real $1,990.55, shadow $2,000.00, **gap -$9.45**. BTC trend UP,
  ETH trend UP, no entries open on either, no pending buy stop.
- **Book 10 (AO saucer v9.1):** real $2,000.00, shadow $2,000.00, **gap $0.00**; cloud-above
  variant $2,000.00. Still no entry since it started. Against book 9 it is **$9.45 ahead**,
  entirely because book 9 took the one losing trade.
- **Book 11 (stock pivots):** MV real $2,000.00 / shadow $2,000.00 (**gap $0.00**), cloud
  variant $2,000.00, 0 open, 0 closed. EP real $1,974.85 / shadow $1,985.43
  (**gap -$10.58**), cloud variant $1,988.98, 0 open, 9 closed. No US session to process.
- **Book 12 (daily retest):** real $1,849.92, shadow $1,854.58, **gap -$4.66**. 6 open —
  TLT, VNQ, EEM, IEF and two new coin entries opened on 6 Dec: **AEROUSD** at 0.326
  (stop 0.2717, target 0.9925, 12.3R) and **DOTUSD** at 0.5223 (stop 0.4493, target 1.307,
  10.7R). Nothing closed.
- **Book 6 (Range v3) against Range v2.2:** $2,950.81 vs $2,389.23 — **v3 ahead by $561.58**.
  Its internal v3.1 variant sits at $3,166.44, so **v3 minus v3.1 = -$215.62**.
- **Book 14 (Revolut X) against the Coinbase twin:** £567.99 vs £528.20 — **RX ahead by
  £39.79** on 953 episodes against the twin's 766. Max drawdown -5.2%. All 26 coins fetched
  cleanly, no stale data.
- **Book 13 (Combined IG) against Ignition alone:** £449.57 vs £525.94 — the pooled book is
  **£76.36 behind** running Ignition on its own at the same risk. Max drawdown -12.4%,
  24 closed. By engine: Ignition **+£19.52** (6 closed), Range ladder **-£69.95** (18 closed),
  news-day fade **£0.00** (0 closed). **Variant v2** (plus US 500 and FTSE 100 ladders):
  £417.01, max drawdown -20.2%, 64 closed — Ignition +£11.39, Range -£70.95, news £0.00,
  US 500 -£25.78, FTSE +£2.35; **v2 is £32.57 behind book 13**, and the two added ladders
  together cost £23.43.

### What closed and why

- **Book 2 (35 episodes closed, 20 open):** 12 on regime (-11.2% summed), 10 sold at target
  (+23.1%), 8 on a break (-23.2%), 4 on the time cap (+5.3%), 1 on its stop (-4.7%).
  Best: ZROUSD +4.5% (regime), ZECUSD +4.2% (sold). Worst: STRKUSD -4.7% (stop),
  ONDOUSD -4.0% and DOTUSD -3.4% (break). Net for the day -$19.28.
- **Book 6 (56 episodes closed, 3 open):** 87 lots sold at the mid EMA (+86.4% summed),
  10 on a break (-30.9%), 8 on regime (-15.3%), 4 on stops (-18.4%). Net +$23.40.
- **Book 14:** 12 new episodes closed, +£1.70.
- **Book 4:** one shadow short closed on its trail. No real close.
- Everything else: nothing closed.

## 50-trip quality check (Hyperliquid consistent winners: 53% win / 81% from top 5%, doc 73)

- **Book 1** — 90 closed trips, win **73.3%**. Book is net negative (-$318), so the
  concentration share has no meaning.
- **Book 2** — 2,127 trips, win **50.8%**; the top 5% (106 trips) produced **151%** of the
  book's whole net gain. Everything outside that sliver is net negative — worse
  concentration than the benchmark, and the shape rule 155 predicted.
- **Book 3** — 497 trips, win **40.0%**. Net negative, so no meaningful share.
- **Book 6** — 5,107 trips, win **77.7%**, top 5% = **43.8%** of P&L. Better than the
  benchmark on both counts.
- **Book 7** — 90 recorded trips, win **80.0%**, top 5% = **68.6%**.
- **Book 8** — 143 trips, win **64.3%**. Net essentially flat and slightly negative, so no
  meaningful share.
- **Book 14** — 953 trips (Revolut X side), win **70.6%**, top 5% = **69.2%**.

Books 4 (28), 5 (0), 9 (1), 10 (0), 11 (9 EP / 0 MV), 12 (7) and 13 (24) are still under
50 closed trips.

## Allocation

Not the 1st of the month. Step 4 skipped, no bucket write, weights untouched.

## Housekeeping

- **Dukascopy stalled on the first Ignition attempt** — five connections closed mid-exchange
  and the run was cut off at the 10-minute mark. The one permitted retry succeeded and
  pulled 6 Dec (12 bars), bringing the cache to **2026-12-06 23:55 UTC**. Books 7, 8 and 13
  are all current; no instrument reported "no data" or stale bars.
- Book 11 downloaded **2,617 daily stocks** — above the 2,000 floor, so Yahoo did not
  throttle. Hourly count was 0 because there were no sessions to process. Book 12 had its
  full 27 coins and 60 ETFs.
- Still stale but unused by any book run today: `data_ig_cache/XAUUSD_5m.csv` (21 Oct),
  `GBPUSD_IG_5m.csv` and `USDJPY_IG_5m.csv` (30 Oct).
- **All fourteen SQL files applied to D1 in full.** No write refused, no pending file left
  over. Book 14's 1,723 statements were verified against the source file after loading:
  1,719 trade rows, sum of returns 1.863495 and sum of £ 96.1910 matched the file exactly.
  Book 2 (35 trade rows) and book 6 (109 trade rows) verified by row count.
- The container restarted part-way through the run; nothing was lost, since every book's
  memory is committed to the repo.
- The claude.ai project refused this log (project at maximum size), so it is filed in the
  repo at `runs/reporting_logs/`.
