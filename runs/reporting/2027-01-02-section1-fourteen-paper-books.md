# Section 1 — daily paper books — 2 January 2027

Simulated ledger only (CAP-021). No live order, account, credential or committed capital. 1 Jan was a market holiday, so the US-session and index books had no new day to process.

## Safety

- **Crash alert: AMBER.** Newest file in PA Operation > 01 Capital is "CRASH ALERT — AMBER — 2026-10-16", dated 16 Oct 2026 — 78 days old, and older than 30 days. Under the 16 Nov rule change ("Change the rule") age does not make a file unreadable: the crash watch only files a new alert when the level changes, so a steady AMBER naturally ages. No action taken; nothing tightened.
- **Kill switch: OFF.** pb_halt active=0, reason "Cleared 2026-11-16 by DK decision … the 16 Nov EXIT was caused by a stale AMBER alert file, not the market", resume_after null. HALT.json written to match.
- No queued D1 writes were pending.

## The books (start $2,000 unless noted)

| Book | Today | Move | Since start |
|---|---|---|---|
| 1 Keltner v1 | $1,681.87 | flat, gate OFF, nothing open | -$318.13 |
| 2 Range v2.2 | $2,473.46 | +$5.78, 37 closed, 0 open | +$473.46 |
| 3 ETF v3 | $1,735.00 | flat, 0 closed, 9 open | -$265.00 |
| 4 Death-cross short | $2,221.41 | -$7.79, 1 closed (QNT, trail -2.3%), 8 open | +$221.41 |
| 5 Golden-cross long | $1,975.86 | flat, 1 open | -$24.14 |
| 6 Range v3 mid-target | $3,258.98 | -$31.70, 29 closed | +$1,258.98 |
| 7 Ignition v1 (NQ) | $4,288.68 | flat (no new bars) | +$2,288.68 |
| 8 Range v3-IDX | $2,011.90 | flat, 0 episodes | +$11.90 |
| 9 AO saucer BTC/ETH | $1,968.16 | -$9.36, 1 closed (ETH trend flip) | -$31.84 |
| 10 AO saucer v9.1 | $1,979.31 | -$9.41, 1 closed (ETH trend flip) | -$20.69 |
| 11 MV / EP | $2,000.00 / $1,963.99 | no new session | 0 / -$36.01 |
| 12 Daily retest | $1,631.21 | -$16.98, XRP stopped at -1.03R, 11 open | -$368.79 |
| 13 Combined IG | GBP 454.94 | flat (no new bars) | -GBP 45.06 from GBP 500 |
| 14 Revolut X | GBP 600.02 | -GBP 1.10 | +GBP 100.02 from GBP 500 |

## Real vs shadow (the gap is the result)

- Death-cross: real $2,221.41, shadow $2,150.71 - **+$70.70**.
- Golden-cross: real $1,975.86, shadow $1,961.17 - **+$14.69**. v1.1 variant $1,757.12 vs shadow $1,714.36 (+$42.76), 1 open.
- Range v3 vs v2.2: $3,258.98 vs $2,473.46 - **v3 +$785.52**. (v3.1 label: $3,644.50.)
- Ignition v1: real $4,288.68, shadow $1,473.19 - **+$2,815.49**, nothing open. US-hours candidate $3,085.40 vs $1,998.54 (+$1,086.86); v1.1 $2,781.80 vs $1,913.21 (+$868.59).
- Range v3-IDX: real $2,011.90, shadow $1,998.57 - **+$13.33**. Wall Street 0, Germany 40 0, US Tech 100 0 episodes closed.
- AO saucer (BTC/ETH): real $1,968.16, shadow $1,981.69 - **-$13.53**. Both trends DOWN, nothing open.
- AO saucer v9.1 (10 coins): real $1,979.31, shadow $1,981.69 - **-$2.38**; $11.15 ahead of book 9. All ten trends DOWN, nothing open. Cloud-above variant still $2,000.00 (0 closed).
- Stock pivots: MV $2,000.00 vs shadow $2,000.00, cloud $2,000.00, nothing open or closed. EP $1,963.99 vs shadow $1,992.39 - **-$28.40**, cloud $1,988.98, nothing open.
- Daily retest: real $1,631.21, shadow $1,648.09 - **-$16.88**.
- Combined IG: GBP 454.94 (max drawdown -13.8%) against "Ignition alone" GBP 518.59 - **-GBP 63.65**. Engines: Ignition +GBP 15.01 (7 closed), Range ladder -GBP 60.07 (39), news fade GBP 0.00 (0). Variant v2 (plus US 500 and FTSE ladders) GBP 420.89, max drawdown -20.8%, 126 closed - Ignition +GBP 7.22, Range -GBP 61.93, US 500 -GBP 33.73, FTSE +GBP 9.33; **GBP 34.05 behind book 13**.
- Revolut X: GBP 600.02 over 1,580 episodes, max drawdown -5.2%, against the Coinbase twin's GBP 520.35 over 685 - **Revolut X GBP 79.67 ahead**; the venue's own prices still cost nothing.

## 50-trip quality check (Hyperliquid winners: 53% win / 81% from top 5%, doc 73)

- Book 1 - 90 trips, win 73.3%; net negative, so concentration means nothing.
- Book 2 - 3,203 trips, win 49.5%; top 5% = 191% of net. Still carried entirely by the tail.
- Book 3 - 776 trips, win 38.7%; net negative.
- Book 4 - 64 trips, win 35.9%; top 5% = 141% of net.
- Book 6 - 4,060 trips, win 72.2%; top 5% = 58.3%. Better than the benchmark on both counts.
- Book 7 - 116 trips, win 81.0%; top 5% = 80.9%.
- Book 8 - 235 trips, win 67.2%; net is a rounding error, so the share has no meaning.
- Book 14 - 1,580 trips, win 68.0%; top 5% = 76.8%.
- Under 50 closed trips: books 5 (1), 9 (6), 10 (3), 11 (10), 12 (19).

## Run notes

- Not the 1st of the month, so no profit allocation.
- The container arrived with a stale clone whose history no longer matched the remote (the remote had been force-updated). The repo was re-cloned from origin/main before anything ran, so no day was replayed or lost.
- Dukascopy refused about fifteen connections through the proxy during the Ignition and index pulls; all three books recovered and their caches end 31 Dec 21:10 UTC, the last Globex session before the New Year holiday.
- All 2,265 Revolut X trade rows and every other statement were applied to D1; nothing was queued.
- The project's doc store is full: this log could not be written to the project, so it lives here in the repo.
