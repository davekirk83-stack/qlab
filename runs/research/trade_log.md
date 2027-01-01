# Trade log (evening check, one line per closed trade)

Columns: venue engine market side | entry (UTC, session) | result pts / £ | best open profit (MFE) and share kept | worst (MAE) | flags | price in the 2h after exit (+ = in the trade's favour).

## 2026-11-27 (Fri)

- LIVE ignition NQ long | 04:30 Asia | +41.2 pts / +£2.88 (IG limit) | MFE 61.0, kept 68% | MAE 33.6 | clean winner | after exit −52 pts → good exit, limit did its job.
- LIVE ignition NQ long | 20:15 late US | −2.0 pts / −£0.14 (session end) | MFE −2.1 (never in profit) | MAE 9.6 | dud late-session entry, closed flat at session end | n/a (market closed).
- DEMO ignition NQ long | 02:49 Asia | +24.9 pts / +£0.50 (IG limit) | MFE 75.6, kept 33% | MAE 62.0 | winner that left two-thirds behind | after exit +140.9 pts → limit far too tight on this one.
- DEMO range USDJPY short | 00:00 Asia | −3.0 / −£0.48 (sold/stop) | MFE 5.0, kept 0% | MAE 2.5 | WINNER TURNED LOSER (was up more than its final loss) | after exit +13.5 → reversal held, exit was right side but late.
- DEMO range USDJPY long | 01:45 Asia | +3.7 / +£0.15 (sold) | MFE 3.3, kept 100% | MAE 7.4 | small winner after deep drawdown | after exit +4.0.
- DEMO range USDJPY short | 08:45 London | −11.0 / −£0.88 (regime exit) | MFE 0.8 | MAE 9.0 | went more or less straight against | after exit +15.8 → regime exit cut it before price came back.
- DEMO range GBPUSD long | 15:30 US | −9.3 / −£0.28 (weekend flat) | MFE 3.5 | MAE 12.9 | held 4h40m into the weekend close | after exit −0.8.

Today's lesson: both ignition winners hit their IG limits early (35–36 min to MFE); on the demo the move ran another 141 pts after the limit, live it reversed 52 — no case yet for widening the limit, keep logging. Late-US ignition entries (20:15) have little time to work before the session-end exit.

## 2026-11-30 (Mon)

- No live trades closed today (ignition, wvb, TPS paused; account £384.96, all books −£114.53; ledgers −£121.15, gap £6.62 within tolerance).
- DEMO range GBPUSD long | 11:45 London | −1.6 pts / −£0.24 (break) | MFE 5.2, kept 0% | MAE 0.1 | WINNER TURNED LOSER (up 5.2 at 5 min, gave it all back and closed −1.6 at 10 min) | after exit −22.7 → the break exit saved a much bigger loss.

Today's lesson: the range ladder's quick +5 then reversal repeats Friday's USDJPY pattern — a small breakeven/partial take at ~+3–5 pts would have turned both into scratches; keep logging before changing.

## 2026-12-01 (Tue)

- LIVE noise NQ long | 15:00 US open (10:00 NY, first live trade of the new engine) | −171.9 pts / −£1.72 (band/TWAP stop at the 10:30 NY check) | MFE +14.1, kept 0% | MAE −254.6 | went more or less straight against (not a winner turned loser) | after exit +218.8 pts to 17:30 (high +271.8) → sold within ~85 pts of the day's low; price was back above the entry by 15:55.
- No demo trades closed today. Account £384.13, all books −£115.33; ledgers −£122.87, gap £7.54 within tolerance. ignition, wvb, TPS still paused (no new pause).
- Note: trade_excursions.py matched 0 trades today — it does not yet read runs/ig_live/noise_trades.csv; figures above are from bars_2026-12-01.csv by hand.

Today's lesson: noise's 30-minute band/TWAP exit sold the opening flush at its worst and missed a full recovery; one trade proves nothing, but log whether its exits cluster at intraday lows before changing the rule.

## 2026-12-02 (Wed)
- No live or demo trades closed today (noise: no entry at 10:00 NY, price stayed inside its band; range: regime ON for NQ/US500, no fills; daily books: 3 TOM positions still open — FTSE, US500, GOLD).
- Account £386.06, all books −£113.36; closed-trade ledgers −£122.87, gap £9.51 within tolerance and explained by the open TOM positions' unrealised profit. ignition, wvb, TPS still paused (no new pause).

## 2026-12-03 (Thu)
- LIVE noise NQ long | 16:30 US (11:30 NY check) | −51.2 pts / −£0.51 (band/TWAP stop at 18:30) | MFE +100.1 at 17:50, kept 0% | MAE −85.8 at 18:20 | WINNER TURNED LOSER (was up 100 pts, about 2× its final loss, then gave it all back in 40 min) | after exit (bars only to 19:05): low −80, high +19, last −31 → the exit was on the right side this time.
- LIVE TOM GOLD long | entered 30 Nov, held 2 days | +120.95 / +£1.21 (IG limit) | MFE +150.2, kept 81% | MAE −57.1 | clean winner.
- LIVE TOM US500 long | entered 30 Nov, held 2 days | +44.2 / +£0.44 (IG limit) | MFE +69.6, kept 64% | MAE −53.7 | clean winner.
- LIVE TOM FTSE long | entered 30 Nov, held 3 days | +207.7 / +£2.08 (3-day time exit) | no FTSE bars saved for these days, excursions not measured.
- No demo trades closed today. Account £386.19, all books −£113.18; ledgers −£119.65, gap £6.47 within tolerance. ignition, wvb, TPS still paused (no new pause). TOM's first live round: 3 of 3 winners, +£3.73.
- Note: trade_excursions.py still matched 0 trades (does not read noise_trades.csv or the daily books); figures above are from the saved bars by hand.

Today's lesson: noise's second live trade is the opposite of Monday's — this time it had +100 pts open and the band/TWAP stop only fires at the 30-minute checks, so the whole gain went back; log whether a breakeven move after ~+1× the band width would have helped across more trades before changing it.

## 2026-12-04 (Fri)
- LIVE noise NQ short | 15:30 US (10:30 NY check) | −141.4 pts / −£1.41 (band/TWAP stop at 16:30) | MFE +28.4 (first bar only), kept 0% | MAE −152.1 at 16:25 | went more or less straight against (not a winner turned loser) | after exit (2h): rebound +97 to 16:55, then −192 by 18:05, −97 at 18:30 → stopped out at the top of the bounce; the short was right by 18:00 (−259 by the close).
- No demo trades closed today. Daily books: first live IBS position opened 20:37 (US 500 0.01/pt at 7,286.1, stop 6,561.1). Account £384.78, all books −£114.59; ledgers −£121.06, gap £6.47 within tolerance. ignition, wvb, TPS still paused (no new pause).
- Note: runs/ig_demo/last_error.txt (committed today) shows an IG "exceeded-account-historical-data-allowance" error from a demo run; the 21:00 demo run completed normally afterwards.

Today's lesson: noise has now been stopped out at the worst point of a swing on 2 of its 3 live trades (1 Dec long sold near the low, 4 Dec short bought back at the bounce high) — the 30-minute band/TWAP stop is acting as a sell-the-low/buy-the-high exit; test a wider or time-only exit on its backtest before the next change.

## 2026-12-07 (Mon)
- No LIVE trades closed today (IBS US 500 long from 4 Dec still open, 0.01/pt at 7,286.1).
- DEMO range GBPUSD short | 08:00 London open | −6.6 pts / −£0.79 (break) | MFE +6.5, kept 0% | up almost exactly its final loss before losing (borderline winner turned loser) | 2h after exit: +17.3 against the short → exit was right.
- DEMO range NQ long | 14:15 US open | −134.7 pts / −£1.35 (sold/stop) | MFE +59.2 in first bar, kept 0% | up ~44% of final loss, not a full winner-turned-loser | 2h after: −32.7 → exit was right.
- DEMO range US 500 long | 14:30 US open | −31.5 pts / −£5.97 (regime exit after 100 min) | MFE +23.9, MAE −23.9 | up ~76% of final loss before losing | 2h after: +7.2 → small give-back after exit.
- DEMO coil NQ short | 04:15 Asia | −50 / −£0.50 (IG stop) | best +40.7 (81% of the loss) then stopped | post-exit not measured (no excursion row).
- DEMO coil NQ long | 09:25 London | −50 / −£0.50 (IG stop) | best +0.8 → straight to its stop.
- DEMO coil NQ short | 12:45 pre-US | +31.2 / +£0.31 (trail stop) | best +58.7, kept 53%.
- DEMO score NQ shorts ×3 | 14:35, 14:40 US open; 17:00 | −38.9 / −60.0 / +1.2 pts, −£0.98 total (all IG stops within 5–10 min) | the two US-open shorts went straight to their stops.
- Account (eu_close, newest committed): £384.20, all books −£115.13; ledgers −£121.06, gap £5.93 within tolerance. ignition, wvb, TPS still paused (no new pause).
- PROBLEM: the live hand-over run started 19:19 UTC has sat "queued" on GitHub with no runner ever assigned, so no live session since 19:19 — the live US-close daily-book job (15:40 NY) did not run and the IBS position was not checked at the close; the watchdog sees the queued run and does not replace it. The demo chain recovered at 20:18.
- Note: trade_excursions.py still covers only the range ladder (3 of 9 demo trades); coil/score figures above are from their own trade files.

Today's lesson: range ladder 0 for 3 with each trade showing 44–100% of its eventual loss as open profit first — same "gave it back" pattern as noise; add range to the breakeven-after-+1×band test already queued for noise.

## 2026-12-08 (Tue)
- No LIVE trades closed today (IBS US 500 long from 4 Dec still open, 0.01/pt at 7,286.1; US-close IBS check: NQ 0.82, US500 0.85, no new entry).
- DEMO ignition NQ long, 3 tranches opened 7 Dec 20:37 (US evening) | +146.9 / +245.8 / +176.1 pts, +£5.69 total (IG limits at 02:12, 08:01, 13:37) | best open +199 / +298 / +318, kept 74% / 82% / 55% | never more than −16 against | 2h after exits: +31, −57, −32 → first tranche sold a little early, the other two well timed.
- DEMO coil NQ long | 02:30 Asia | −50 / −£0.50 (IG stop) | best +40.2 (80% of the final loss) then stopped | 2h after: +88.5 (high +122) → stopped near the low before the move came (borderline winner turned loser).
- DEMO coil NQ long | 05:05 Asia/pre-London | +36.5 / +£0.36 (trail stop 09:19) | best +64.0, kept 57% | 2h after: −83 → good exit.
- DEMO coil NQ long | 12:00 pre-US | −50.4 / −£0.50 (IG stop) | best +25.9 (51% of loss) | 2h after: −73 → exit was right.
- DEMO range NQ long | 14:15 US open | +63.1 / +£0.63 (limit/stop 14:30) | kept about all of its best | 2h after: −115 → exit was right.
- Account (us_close, newest committed): £384.48, all books −£114.84; ledgers −£121.06, gap £6.22 within tolerance. ignition, wvb, TPS still paused (no new pause). Live runner chain running (17:10 session in progress, next hand-over queued behind it).

Today's lesson: demo had a good day (+£6.04 on 7 trades, 4 winners); the ignition overnight hold carried the day and kept 55–82% of its best — the coil 50-point fixed stop again took out a long that was 80% of the way to a winner-sized move just before an 88-point rise, worth checking an ATR-scaled stop in the coil backtest.

## 2026-12-09 (Wed)
- LIVE noise NQ long | 15:00 US open | −63.8 pts / −£0.64 (band/TWAP stop 15:25) | best +88.7 within 5 min, then −100 against → WINNER TURNED LOSER (small, under £5) | 2h after: −50 → exit itself was right, the problem is giving back +89.
- DEMO noise NQ long | 15:00 US open | −68.4 / −£0.68 | best +77.5 then stopped → winner turned loser (same signal as live) | 2h after: −57.
- DEMO coil NQ short (opened 8 Dec 23:40) | late US/Asia | −50 / −£0.50 (IG stop 00:21) | best +40.1 (80% of the final loss) → borderline winner turned loser.
- DEMO coil NQ short | 01:10 Asia | +27.3 / +£0.27 (trail) | best +54.9, kept 50% | 2h after: +128.5 further in our direction → trail took it out far too early.
- DEMO coil NQ short | 02:20 Asia | +83.0 / +£0.83 (trail) | best +111.2, kept 75% | 2h after: +42 more → slightly early.
- DEMO coil NQ short | 03:25 Asia | +21.4 / +£0.21 (trail) | best +49.5, kept 43% | 2h after: −73 → good exit.
- DEMO coil NQ long | 13:10 pre-US | −50 / −£0.50 (IG stop) | best +12.1, near straight to stop | 2h after: +200 → stopped at the low before the move (third time in two days).
- DEMO score NQ long | 14:35 US open | +84.8 / +£0.85 (stop) | best +154.3, kept 55% | 2h after: −85 → good exit.
- DEMO score NQ long | 15:40 | +1.2 / +£0.01 (stop) | best +66.9, kept 2% → gave back almost all | 2h after: −102 → exiting was right, just late.
- DEMO range GBPUSD short | 07:45 London | +0.5 / +£0.03 | best +3.2 | 2h after: −27 → flat trade.
- Account (us_close 20:40): £379.05, all books −£120.26; ledgers −£121.70, gap £1.44 within tolerance. Today's £5.43 fall in the pot is mostly the open IBS US 500 long (0.01/pt from 7,286.1). ignition, wvb, TPS still paused (no new pause). Demo +£0.02 on 9 trades.

Today's lesson: the coil 50-point fixed stop took out a long just before a 200-point rally — third such case in two days — while its trail stop cut a short that ran another 128 points; both point to sizing coil's stop and trail by ATR (queued for the coil backtest). Noise again gave back a +89 open profit live; the breakeven-after-+1×band test already queued for noise covers it.

## 2026-12-10 (Thu)
- LIVE spike US 500 short (booked late, from 9 Dec) | 19:15 US afternoon | −15.9 pts / −£4.14 (IG stop) | best +5.8, nearly straight to stop | 2h after: −63.6 further against → exit was right.
- LIVE spike US 500 long (booked late, from 9 Dec) | 20:45 US close | +2.3 / +£0.35 (cash close) | best +17.2, kept 13% | 2h after: +17.3 → forced close gave most of it back.
- LIVE spike US 500 short | 15:15 US open | +48.3 / +£5.80 (IG limit) | best +51.8, kept 93% | 2h after: +18.8 more → good exit.
- LIVE spike NQ short | 15:15 US open | +223.0 / +£4.46 (time exit at 130 min) | best +231.8, kept 96% | 2h after: +110.8 more → the time exit left a further move on the table.
- DEMO ignition NQ short | 02:00 Asia | −108.3 / −£1.08 (time cap 390 min) | best +20.1 | 2h after: −92.5 further against → cap exit was right.
- DEMO range GBPUSD long | 12:00 pre-US | +8.4 / +£0.25 | best +11.5, kept 73% | 2h after: −59 → good exit.
- DEMO range US 500 short | 14:30 US open | +34.9 / +£1.40 | at/above its best | 2h after: +94.8 more → sold well early.
- DEMO emac | 14:35 US open | −£2.54 | no excursion data from the script.
- DEMO wvb NQ short (booked late, from 9 Dec) | 20:20 US afternoon | −266 / −£2.66 (IG stop) | best +28.1, nearly straight to stop | 2h after: −312 further against.
- Account (us_close 20:40): £390.30, all books −£109.00; ledgers −£115.23, gap £6.23 within tolerance (open IBS US 500 long). ignition, wvb, TPS still paused (no new pause). Live +£10.26 today from spike; demo −£1.97 on 4 trades.

Today's lesson: spike's two US-open shorts kept 93–96% of their best and made the live book's best day (+£10.26); its NQ time exit at 130 min left another 110 points, worth a backtest of a trail instead of the fixed time exit — no winner turned loser today.

## 2026-12-11 (Fri)
- LIVE IBS US 500 long (first live IBS trade, opened 4 Dec US close 20:40) | −205.8 pts / −£2.06 (5-day time exit) | best +25.5 on 7 Dec, worst −298 → not a winner turned loser; it was under water nearly all week | 2h after: about −17 in the 15 min of bars left → exit fine.
- DEMO ignition NQ long (opened 10 Dec 18:02 US afternoon) | −97.5 / −£0.97 (time cap 10:25) | best +48.7 within 5 min (half the final loss), worst −522 | 2h after: +40 → cap exit near the low but held through a much deeper drop.
- DEMO coil NQ long | 15:25 US open | +68.9 / +£0.69 (trail stop 15:32) | best +96.4, kept 71% | 2h after: +155 more → trail took it out far too early (again, as on 9 Dec).
- DEMO score NQ long | 15:55 US | +1.2 / +£0.01 (IG stop 16:05) | best +41.1, kept 3% | 2h after: +144 → stopped out flat just before a big rise.
- DEMO coil NQ long | 16:25 US | +63.2 / +£0.63 (trail stop 16:34) | best +90.7, kept 70% | 2h after: −27.5 → good exit.
- DEMO wvb NQ long | 16:25 US | −152.1 / −£1.52 (cash close 21:00) | best +53.2 (35% of final loss), worst −204 → not a winner turned loser | post-exit not measurable yet.
- Account (us_close 20:40): £391.65, all books −£107.64; ledgers −£114.09, gap £6.45 within tolerance (no positions open now). ignition, wvb, TPS still paused (no new pause). CON and TT checked at the close, no entry. Demo −£1.16 on 5 trades.

Today's lesson: the coil trail again cut a long at +69 that ran another 155 points, and score was stopped flat before a 144-point rise — two more cases for the ATR-scaled stop/trail test queued for coil; no winner turned loser today.

## 2026-12-14 (Mon)
- LIVE noise NQ long | 15:00 US open | −72.2 pts / −£0.72 (band/TWAP stop, 55 min) | best +57.4 (80% of final loss, short of a winner turned loser), worst −113 | 2h after: −402 further down → stop saved a big loss.
- LIVE noise NQ short | 17:30 US afternoon | −48.6 / −£0.49 (band/TWAP stop, 25 min) | never in profit (best −19.6) → straight to stop | 2h after: −39 further against → exit right.
- DEMO range NQ long | 17:15 US afternoon | −136.5 / −£5.46 (regime exit, 205 min) | best +189.5 at 85 min → WINNER TURNED LOSER (demo) | 2h after: +20 → no recovery missed.
- DEMO wvb NQ long | 14:35 US open | −444.4 / −£4.44 (IG stop, 160 min) | best +133.9 within 5 min (30% of final loss), worst −459 → not a winner turned loser | 2h after: +55.
- DEMO coil x5 (01:18 −£0.50, 08:06 +£0.50, 10:30 +£0.37, 13:42 −£0.50, 17:28 +£0.64) | net +£0.51 | no excursion data from the script for coil.
- Account (us_close 20:40): £390.44, all books −£108.85; ledgers −£115.30, gap £6.45 within tolerance (unchanged from Fri). ignition, wvb, TPS still paused (no new pause). Live −£1.21 today (noise); demo −£9.39 on 7 trades.

Today's lesson: demo range's NQ long was +189 points up and gave it all back plus 136 on the regime exit — range has no profit lock once it is well up; worth testing a breakeven/trail after +1 ATR. Noise's live stops were small and both right (price kept going against).

## 2026-12-15 (Tue)
- LIVE TT US 500 long | entered 14 Dec US close (20:40) | −82.0 pts / −£0.82 (next close, 1 day) | best +47.0 at 07:25 (57% of final loss, short of a winner turned loser), worst −92.5 at 18:55 | 2h after: not measurable yet.
- LIVE CON US 500 long | same entry/exit as TT (7,012.42 → 6,930.34) | −£0.82 (no sleeve in a trade) | same path: best +47, not a winner turned loser.
- No intraday live trades; no demo trades closed today (excursion script: 0 trades since today).
- Account (us_close 20:40): £386.85, all books −£112.37; ledgers −£116.94, gap £4.57 within tolerance (open IBS NQ long from 26,107.5, entered 14 Dec). ignition, wvb, TPS still paused (no new pause). IBS US 500 entry signal skipped (one US index at a time; already holding NQ).

Today's lesson: CON and TT took the identical US 500 long on the same bar, so one idea was booked twice — doubled exposure for no added diversification; worth checking whether the two books should share one slot.

## 2026-12-16 (Wed)
- LIVE coil NQ short | 23:35 (15 Dec) Asia | +36.6 pts / +£0.37 (IG trail stop 00:04) | best +64.3, kept 57% | 2h after: −17.8 against the short → good exit.
- LIVE coil NQ long | 03:40 Asia | +40.1 / +£0.40 (IG trail stop 05:04) | best +68.2, kept 59% | 2h after: not measurable (no bars 03:30–06:45). Row lost from runs/ig_live by the stale-start overwrite (doc 381); taken from runs/ig_live_recon.
- LIVE coil NQ long | 08:45 EU open | −50.0 / −£0.50 (IG stop 10:27) | best +46.7 (93% of final loss) → just short of a winner turned loser; never armed (arms at +47) | 2h after: +64.7 → stopped out before a rise.
- LIVE coil NQ long | 11:10 EU midday | +25.8 / +£0.26 (IG trail stop 11:47) | best +54.3, kept 48% | 2h after: +62.5 more → trail cut it early.
- LIVE coil NQ long | 12:15 EU midday | −50.5 / −£0.51 (IG stop 12:18, 3 min) | best +0.7 → straight to stop | 2h after: +124.6 → stopped on noise before a big rise.
- LIVE coil NQ short | 16:05 US | +39.9 / +£0.40 (IG trail stop 16:15) | best +67.4, kept 59% | 2h after: −205.5 against the short → very good exit.
- LIVE score NQ short | 15:45 US open | +36.2 / +£0.36 (BE/trail stop 16:20) | best ≈+144 (5-min bars), kept ≈25% | 2h after: −125 against the short → exit right, but most of the peak given back.
- LIVE IBS NQ long | entered 14 Dec close 26,107.5 → 26,329.6 at 16 Dec close (close above prior day's high, 2 days) | +222.1 / +£2.22 | yesterday open −179 pts at the close; recovered.
- DEMO coil x4: 23:35 short +£0.30 (best +57, kept 52%); 11:10 long +£0.20 (best +48, kept 41%, then +63 more); 12:15 long −£0.50 (best +1, straight to stop, then +120); 18:40 long +£0.73 (best +100, kept 73%).
- DEMO score x4: 14:35 long −£0.33 (best ≈+15, straight down); 15:10 long −£0.84 (entry slip 12 pts against, best ≈+19); 15:45 short +£0.40 (best ≈+143, kept 28%); 17:10 short +£0.01 (best ≈+46, kept 3%).
- DEMO range: USDJPY L 01:15 +£0.33 (best 40.6, kept 20%, then +30 more); GBPUSD L 07:15 −£0.46 (break); USDJPY S 07:15 −£1.10 (best 5.5) ; plus +£0.55 booked 05:15.
- DEMO wvb: GOLD short 09:20 +42.4 pts / +£42.40 (cash close, kept 95% of best 44.8); USDJPY short 14:25 −24.5 / −£4.66 (best 9.5, worst −26.7). Note the £/pt on demo wvb is far above the 0.01/pt live size — demo £ for wvb not comparable with the others.
- Account (us_close 20:40): £394.69, all books −£104.48 (incl. IBS before its close at the same bar). Ledgers: book_eq −£72.72 + daily −£41.62 = −£114.34 (gap £9.86); with the three live rows lost to the stale start (score +£0.10, +£1.42; coil +£0.40) the true ledger is ≈−£112.4, gap ≈£7.9 — within tolerance, no positions open. book_eq.json repair still due at the weekend (doc 381). ignition, wvb, TPS still paused (no new pause). CON/TT/IBS: no new entries at the close.
- Live today +£3.00 (coil +£0.42 on 6, score +£0.36, IBS +£2.22); demo +£36.6 on 14 (wvb +£37.74 of it).

Today's lesson: both live coil losers today were longs stopped at −50 in the EU session that then rose 65 and 125 points within 2h (one never above +1) — on a 26–29-point ATR the fixed 50-point stop is under 2 ATR and gets hit by noise; more evidence for the ATR-scaled stop test already queued for coil. Score again gave back most of a large peak (kept ~25% of ~144).

## 2026-12-17 (Thu)
- LIVE coil NQ long | 23:10 (16 Dec) Asia | −50.8 / −£0.51 (IG stop 23:31) | best +18.5 → not a winner turned loser | 2h after: +20.7 → stopped before a small recovery.
- LIVE coil NQ long | 00:35 Asia | −50.2 / −£0.50 (IG stop 00:41, 6 min) | best +2.9 → straight to stop | 2h after: +251 → stopped on noise right before a big rise.
- LIVE coil NQ long | 01:45 Asia | +88.9 / +£0.89 (IG trail stop 02:13) | best +116.4, kept 76% | 2h after: +3 (peak +78 within 2h) → fair exit.
- LIVE coil NQ long | 02:40 Asia | −50.6 / −£0.51 (IG stop 03:21) | best +27.4 (54% of loss) → not a winner turned loser | 2h after: +44.6.
- LIVE coil NQ long | 06:00 Asia/pre-EU | +26.5 / +£0.27 (IG trail stop 06:27) | best +54.2, kept 49% | 2h after: +22.7 more → trail cut early.
- LIVE score NQ long | 14:40 US pre-open | +76.6 / +£0.77 (IG stop 14:55) | entry slip 11.7 against | best +148.2, kept 52% | 2h after: +292 more → exit far too early.
- LIVE score NQ long | 15:45 US open | +0.9 / +£0.01 (breakeven stop 16:00) | best +42.9, kept 2% | 55 min after: +178 more → breakeven stop took it out before the run.
- DEMO coil x4: 02:13 +£0.84, 03:21 −£0.50, 08:01 −£0.50, 09:40 +£0.90 (net +£0.74).
- DEMO range: USDJPY L 00:45 +£0.48 (kept 100%); GBPUSD L 08:00 +£0.56; USDJPY L 09:15 −25.6 / −£2.05 (best 4.3, not a winner turned loser; 2h after −34.9 → exit right); FTSE S 12:30 +30.3 / +£4.86 (best 20.1 at close-out level; 2h after −36.2 in trade direction → good exit).
- DEMO wvb: USDJPY S 09:25 +45.5 / +£16.84 (cash close, kept 49% of best 93.6); GOLD L 13:05 −37.6 / −£37.60 (IG stop 15:05, never in profit → straight to stop; 2h after +26.4). Demo wvb £/pt not comparable with live size.
- DEMO score 17:15 +£0.02.
- Account (us_close 20:40): pot £397.74, all books −£101.43 (the runner's pot, not the IG balance — doc 383). Ledgers: book_eq −£71.78 + daily −£41.62 = −£113.40 (gap £11.97); with the rebuilt record (runs/ig_live_recon, −£69.49, holds the 3 rows lost to the stale start) −£111.11, gap £9.68. Yesterday's account figure was taken before IBS's +£2.22 settled, so the like-for-like gap is ≈£7.5 — unchanged; within tolerance, no positions open. book_eq repair still due Saturday (doc 381). ignition, wvb, TPS still paused (no new pause). Entries on.
- Live today +£0.92 (coil +£0.15 on 5 incl. the 23:10 trade, score +£0.78 on 2); demo −£16.55 on 11 (wvb −£20.76).

Today's lesson: score's two live longs kept 52% and 2% of their peaks and then NQ ran another 178–292 points — score's breakeven/tight stop is throwing away the trend days it exists for; the "Score without the breakeven stop" test promised on 15–16 Dec (doc 383) is now the most urgent of the three exit tests. Coil again had a 6-minute straight-to-stop long that preceded a 251-point rise.

## 2026-12-18 (Fri)
NQ trend day: up ≈600 points from the 08:45 low to the 20:30 high, most of it after 14:00.
- LIVE coil NQ short | 01:10 Asia | +24.5 / +£0.24 (IG trail stop 01:35) | best +53.1, kept 46% | 2h after: −2.4 (peak +55.7 more within 2h) → fair exit.
- LIVE coil NQ short | 05:25 Asia/pre-EU | −50.7 / −£0.51 (IG stop 07:15) | best +31.4 (62% of loss) → not a winner turned loser | 2h after: −70 against the short → loss was real.
- LIVE coil NQ long | 08:50 EU open | −50.2 / −£0.50 (IG stop 09:05, 15 min) | best +4.4 → straight to stop | 2h after: +39 (peak +90) → stopped on noise before a rise.
- LIVE coil NQ long | 12:00 EU midday | −52.7 / −£0.53 (IG stop 13:01) | entry slip 12.7 against | best +40.6 (77% of loss) → not a winner turned loser | 2h after: +104 (peak +244) → stopped just before the trend leg.
- LIVE coil NQ long | 14:00 US pre-open | +54.7 / +£0.55 (IG trail stop 14:30) | best +82.2, kept 67% | 2h after: +388 more → trail cut it at the start of the run.
- LIVE score NQ long | 14:40 US pre-open | +56.2 / +£0.56 (IG stop 14:50) | entry slip 9.1 against | best ≈+116 (5-min bars), kept ≈49% | 2h after: +364 more → exit far too early.
- LIVE score NQ long | 15:15 US open | +72.5 / +£0.72 (IG stop 15:35) | entry slip 11.4 in favour | best ≈+144, kept ≈50% | 2h after: +307 more.
- LIVE score NQ long | 15:40 US | +111.0 / +£1.11 (IG stop 16:25) | best ≈+183, kept ≈61% | 2h after: +119 more.
- LIVE score NQ long | 17:05 US afternoon | −87.3 / −£0.87 (IG stop 17:45) | best ≈+4 → straight to stop | 2h after: +67 → bought the afternoon high.
- LIVE score NQ long | 18:00 US afternoon | +16.8 / +£0.17 (IG stop 18:40) | entry slip 17.1 against | best ≈+58, kept ≈29% | 2h after: +52.
- LIVE score NQ long | 20:35 US close | −40.2 / −£0.40 (IG stop 20:55) | best ≈+23 (58% of loss) → not a winner turned loser | 2h after: not measurable (session end).
- DEMO coil x5: 01:10 S +£0.26 (best +54, kept 49%); 05:25 S −£0.50 (best +34); 08:10 L +£0.21 (best +49, kept 43%); 12:05 L −£0.50 (best +6, straight to stop, then +75); 14:00 L +£0.47 (best +74, kept 63%, then +369). Net −£0.06.
- DEMO score x5: 15:10 L +£0.03 (best ≈+148, kept 2%, then +442); 15:25 L −£0.93 (best ≈+29, then +356); 15:40 L +£1.07; 17:05 L −£0.87 (straight to stop); 20:35 L −£0.42. Net −£1.12.
- DEMO range x4, all losers: NQ S ladder 14:15 −£2.89 (two rungs hit their limits, two deeper rungs stopped; ladder best +99 → WINNER TURNED LOSER, demo; then −366 against the short); GBPUSD L 14:30 −£0.98 (regime); FTSE S 14:30 −£1.80 (best +26.4 vs −22.5 → WINNER TURNED LOSER, demo); USDJPY S 15:15 −£0.17 (best +6.6 → winner turned loser, tiny). Net −£5.84. Shorts against a trend day.
- DEMO wvb: GOLD S 09:00 +£9.16 (cash close, kept 31% of best 29.9); USDJPY L 14:40 −£1.03; NQ L 15:45 +231.3 pts / +£4.63 (cash close, kept 93%). Demo wvb £/pt not comparable with live size.
- DEMO ignition NQ S 01:20 +£0.53 (IG limit, kept 11% of best 20.3).
- Account: IG balance £392.83 (book_eq pot.acc, 21:00); runner pot £399.63, all books −£99.54 (us_close 20:40). Ledgers: book_eq −£66.82 + daily −£41.62 = −£108.44, gap £8.90 — within tolerance, no daily position open. ignition, wvb, TPS still paused (no new pause). Entries on.
- Live today +£0.54 on 11 (coil −£0.75 on 5, score +£1.29 on 6); demo +£6.27 on 18.

Today's lesson: on a 600-point trend day score's three winners kept about half their peaks and then NQ ran another 120–360 points; its stop is the bottleneck, now for the third day running. The "Score without the breakeven stop" test (doc 383) should be run before anything else next week. Score's two afternoon longs (17:05, 20:35) bought late highs and lost — a time-of-day cut-off is worth testing alongside.

## 2026-12-21 (Mon)
NQ choppy: up to ≈28,030 in the EU morning, sharp drop of ≈300 points from 14:35 to 15:05, then a range 27,700–27,870.
- LIVE coil NQ long | 02:05 Asia | +28.2 / +£0.28 (IG trail stop 02:15) | best +66.4, kept 42% | 2h after: +99.7 more → trail cut it early.
- LIVE coil NQ long | 05:00 Asia/pre-EU | −52.0 / −£0.52 (IG stop 05:15) | never in profit after the first bar → straight to stop | 2h after: +59.7 → stopped on noise before a rise.
- LIVE coil NQ long | 08:05 EU open | −50.0 / −£0.50 (IG stop 08:25) | best +2.0 → straight to stop | 2h after: +48.0.
- LIVE coil NQ long | 09:35 EU morning | −50.3 / −£0.50 (IG stop 11:05, 85 min) | best +22.8 (45% of loss) → not a winner turned loser | 2h after: −17 → loss was real.
- LIVE coil NQ short | 13:50 US pre-open | −50.0 / −£0.50 (IG stop 14:10) | best −0.7 → straight to stop | 2h after: +166 in the short's favour → stopped by the pre-open spike just before the 300-point drop.
- LIVE score NQ short | 14:40 US pre-open | −41.4 / −£0.41 (IG stop 14:45, 5 min) | best ≈+37 within the entry bar (≈90% of loss, bar order uncertain) → not a winner turned loser | 2h after: +164 in favour → stopped on the spike top, right direction.
- LIVE score NQ short | 14:45 US pre-open | +27.0 / +£0.27 (IG stop 14:55) | best ≈+78 (5-min bars), kept ≈35% | 2h after: +73 more.
- DEMO coil x4: 02:05 L +£0.56 (best +84, kept 67%, then +90); 05:00 L −£0.50 (straight to stop); 08:05 L −£0.50 (straight to stop); 09:35 L −£0.50 (best +20). Net −£0.93 (ledger).
- DEMO score: NQ S 18:30 −£0.48 (best +8.4 → straight to stop; then −46 against).
- DEMO range x4, all winners: FTSE L +£2.70, GBPUSD L +£1.30, GBPUSD S +£0.80, USDJPY L +£1.40; winners kept 87% of best. Net +£6.11 (ledger).
- DEMO wvb: GOLD S 12:30 +£8.30 (cash close, kept 35% of best 23.6); USDJPY S 11:05 −£5.60 (never in profit). Net +£2.68 (ledger).
- Account: IG balance £390.95 (book_eq pot.acc); runner pot £396.78, all books −£102.39 (us_close 20:40). Ledgers: book_eq −£66.41 + daily −£41.62 = −£108.03, gap £5.64 — within tolerance, no daily position open. ignition, wvb, TPS still paused (no new pause); coil live record n22 −£0.09/trade (t −0.91), not paused. Entries on.
- Live today −£1.88 on 7 (coil −£1.74 on 5, score −£0.14 on 2); demo +£7.38 on 11. No winners turned losers.

Today's lesson: three of coil's five live losses went straight to the 50-point stop and price then moved 48–166 points the trade's way — the 13:50 short was stopped by the US pre-open spike just before a 300-point drop, and score's 14:40 short was stopped on the same spike. Coil's stop is too tight for the 13:30–14:45 pre-open window; worth testing a no-entry window (or wider stop) for both engines around the US pre-open.

## 2026-12-22 (Tue)
NQ down day: ≈27,950 at midnight to ≈27,400 by 15:00, a 150-point bounce 15:10–15:25, then lower again to ≈27,340 at 16:20.
- LIVE coil NQ long | 01:50 Asia | −50.2 / −£0.50 (IG stop 02:15) | best +0.1 → straight to stop | 2h after: −127 more → loss was real.
- LIVE coil NQ short | 03:35 Asia | +71.5 / +£0.71 (IG trail stop) | best +100.4, kept 71% | 2h after: +33 more.
- LIVE coil NQ short | 06:40 pre-EU | +29.0 / +£0.29 (IG trail stop) | best +56.7, kept 51% | 2h after: +57 more → trail cut it early.
- LIVE coil NQ short | 08:05 EU open | +24.1 / +£0.24 (IG trail stop, 105 min) | best +52.1, kept 46% (took a 42-pt drawdown first) | 2h after: +45 more.
- LIVE coil NQ short | 12:50 EU midday | +39.1 / +£0.39 (IG trail stop) | best +68.5, kept 57% | 2h after: +40 more.
- LIVE score NQ short | 14:35 US open | −44.4 / −£0.44 (IG stop 14:40, 5 min) | best ≈+33 inside the entry bar (≈74% of loss, bar order uncertain) → not a winner turned loser | 2h after: ≈+123 in the short's favour → stopped on the open spike, right direction. (Missing from trade_excursions output; read from the run log and 5-min bars.)
- LIVE score NQ short | 14:50 US open | −57.4 / −£0.57 (IG stop 14:55, 5 min) | best ≈+34 inside the entry bar (≈59% of loss) → not a winner turned loser | ≈+85 in favour by 16:40 (bars end) → same pattern. (Also missing from trade_excursions.)
- LIVE score NQ short | 15:35 US morning | +0.9 / +£0.01 (IG stop at breakeven 15:45) | best +34.3, kept 3% | 2h after: +109 more → breakeven stop gave the whole move away.
- DEMO coil x5 mirrors live: −£0.50, +£0.70, +£0.70, +£0.22, +£0.36. Net +£1.48 (ledger).
- DEMO range x4, all winners (USDJPY x3, US500 L), kept 92% of best. Net +£2.72 (ledger).
- DEMO score NQ S 14:35 −£0.37 (best +69 vs loss 36.6 inside 5 min → winner turned loser on bar data, tiny; then +114 in favour).
- DEMO wvb GOLD S 10:15 −£23.40 (IG stop after 270 min; best +16.0 = 68% of loss, not a winner turned loser; then +11.9 in favour). Demo wvb now 3 trades −£20.72 this week.
- Account: IG balance £390.23 (book_eq pot.acc); runner pot £396.68, all books −£102.49 (us_close 20:40). Ledgers: book_eq −£66.28 + daily −£41.62 = −£107.90, gap £5.41 — within tolerance. ignition, wvb, TPS still paused (no new pause). Entries on.
- Live today +£0.13 on 8 (coil +£1.13 on 5, score −£1.00 on 3); demo −£19.57 on 11. No live winners turned losers.

Today's lesson: second day running, score's US-open shorts (14:35, 14:50) were stopped inside 5 minutes and price then went 85–125 points their way — the 14:30–15:00 window needs either no entries or a wider first-bar stop (test alongside doc 383's breakeven-stop test). Coil's trail kept about half of each short's peak on a trend day and each ran another 33–57 points. Also: trade_excursions.py dropped two of today's three live score trades, so it needs a fix before Saturday's review.

## 2026-12-23 (Wed)
NQ: ≈27,580 at midnight, low ≈27,290 at 02:30, back to ≈27,550 by 09:00, a 170-point spike in the 14:40 bar to ≈27,680, high ≈27,710 at 15:00, a drop to ≈27,570 at 15:25, ≈27,650 by 17:05.
- LIVE coil NQ short | 02:10 Asia | +69.8 / +£0.70 (IG trail stop, 19 min) | best +95.6, kept 73% | 2h after: price rose 84 → trail exit was well timed.
- LIVE coil NQ long | 09:15 EU morning | −52.4 / −£0.52 (IG stop, 14 min) | never in profit (best −12.8) → straight to stop | 2h after: +22 in the long's favour.
- LIVE coil NQ long | 10:15 EU morning | −50.2 / −£0.50 (IG stop 12:00, 101 min) | best +20.6 (41% of loss) → not a winner turned loser | 2h after: −7.5 → loss was real.
- LIVE coil NQ long | 14:45 US pre-open | −50.3 / −£0.50 (IG stop 14:45:59, under 1 min; 8.4 pts entry slippage) | bought the top of the 170-point 14:40 spike → straight to stop | ≈+42 in the long's favour by 16:45 (rose to 27,710 by 15:00). (Missing from trade_excursions output again; read from coil_trades.csv and 5-min bars.)
- DEMO range x4: USDJPY L 00:00 +£1.20 (kept 94% of best); USDJPY S 05:45 +£0.39; USDJPY S 07:30 +£0.15 (best 6.7, kept 28%); US500 S 18:15 −£0.77 (regime exit; best +6.8 vs loss 5.4 → small winner turned loser). Net +£0.97.
- DEMO wvb: GOLD S 13:40 +£6.21 (cash close, kept 24% of best 25.7; then 16 against); USDJPY L 14:30 +£0.23 (kept 15%). Net +£6.44.
- DEMO score NQ L 17:45 £0.00 (breakeven stop; best +31.8, kept 1%).
- Account: IG balance £393.24 (book_eq pot.acc); runner pot £401.25, all books −£97.84 (us_close 20:40). Ledgers: book_eq −£67.83 + daily −£41.62 = −£109.45, gap £11.61 — the extra ≈£6 over yesterday's £5.41 is the open profit on the three SANTA longs (DAX, FTSE, US500, entered 22 Dec), which is in the account but not yet in any ledger; closed-trade gap unchanged. ignition, wvb, TPS still paused (no new pause). Entries on. One live run failed at 06:40 on IG's historical-data allowance (doc 417); later runs normal.
- Live today −£0.82 on 4 (coil); demo +£7.41 on 7. No live winners turned losers.

Today's lesson: third day running, a live entry in the 14:30–15:00 US pre-open/open window was stopped within minutes and price then went its way — this time coil bought the top of a 170-point bar and was stopped in under a minute. The no-entry window (or wider first-bar stop) test for coil and score should go first in Saturday's review. Demo score's breakeven stop again kept 1% of a 32-point peak (doc 383 test).

## 2026-12-24 (Thu, Christmas Eve; last trading day of the week)
NQ: low ≈27,780 at 01:05, steady climb to ≈27,950 by midday, jump to ≈28,080 around the 14:30 US open, high ≈28,121 at 16:10, ≈28,080 at 17:05 (half-day session).
- LIVE coil NQ long | 01:35 Asia | −50.3 / −£0.50 (IG stop 02:06, 27 min) | best +22.5 (45% of loss) → not a winner turned loser | 2h after: +58.9 in the long's favour → stopped before the rise.
- LIVE coil NQ long | 02:50 Asia | +19.1 / +£0.19 (IG trail stop, 160 min) | best +48.0, kept 40% (took a 36-pt drawdown first) | 2h after: −29.8 → trail exit well timed.
- LIVE coil NQ long | 07:50 pre-EU/EU open | +30.7 / +£0.31 (IG trail stop) | best +58.0, kept 53% | 2h after: +6.1.
- LIVE coil NQ long | 11:05 EU midday | +18.9 / +£0.19 (IG trail stop, 45 min) | best +47.6, kept 40% | 2h after: −17.7 → exit well timed.
- LIVE score NQ long | 14:40 US open | +52.7 / +£0.53 (IG stop 15:00, trailed) | best +72.4, kept 73% | 2h after: +20.7 more.
- LIVE score NQ long | 15:15 US morning | −46.4 / −£0.46 (IG stop 15:25, 10 min; slip +0.9) | best ≈+2.5 → straight to stop | price then rose to 28,121 by 16:10 (+67 from the exit, +20 above entry) → stopped on the 15:20 dip before a rise. (Missing from trade_excursions output again; read from score_trades.csv and 5-min bars.)
- DEMO coil x3: +£0.46, −£0.50 (14:30, pre-open), −£0.50. Net −£0.54 (ledger; not in trade_excursions output).
- DEMO range x6: USDJPY S 05:30 −£0.60 (best +5.3 vs loss 5.0 → tiny winner turned loser); GBPUSD S 14:30 −£1.15 and FTSE S 14:30 −£1.18 (never meaningfully in profit; US-open move against); US500 S 14:45 −£2.27 (break exit, best +4.8); USDJPY L 14:15 +£0.75 (kept 100%); USDJPY S 16:00 +£0.22. Net −£4.23 — three of four losses were shorts opened 14:30–14:45 into the US-open rally.
- DEMO score x3: NQ L 14:35 +£0.67 (best +103.5, kept 64%); NQ L 15:15 −£0.48 (straight to stop, mirrors live); 18:10 −£0.39 (not in trade_excursions output). Net −£0.20.
- DEMO wvb USDJPY L 16:15 −£0.58 (cash close; never in profit). 
- Account: IG balance £397.11 (book_eq pot.acc); runner pot £402.92, all books −£96.09 (us_close 20:40). Ledgers: book_eq −£67.28 + daily −£41.62 = −£108.90, gap £12.81 — closed-trade gap ≈£5.4 as before, the rest (≈£7.4) is open profit on the three SANTA longs (DAX, FTSE, US500), not yet in any ledger. ignition, wvb, TPS still paused (no new pause). Entries on.
- Live today +£0.26 on 6 (coil +£0.19 on 4, score +£0.07 on 2); demo −£5.55 on 13. No live winners turned losers. (Also noted for the week: live noise NQ short 22 Dec 17:30 −£0.74, band/TWAP stop — not in that day's section.)

Today's lesson: the US-open window cut both ways today — score's 14:40 long kept 73% of a 72-point run, but demo range lost on three shorts opened 14:30–14:45 and score's 15:15 long was stopped on a 10-minute dip before a 67-point rise. The 14:30–15:00 no-entry test should be scored engine by engine, not as one blanket rule. trade_excursions.py has now missed live score trades three days in four.

## 2026-12-25 (Fri, Christmas — markets closed)
- No live or demo trades closed today (trade_excursions: 0 trades since 25 Dec).
- Account: runner pot £402.84, all books −£96.09 (us_close 20:40), entries on. Ledgers: book_eq −£67.66 + daily −£41.62 = −£109.28, gap £13.19 — the usual ≈£5.4 closed-trade gap plus open profit on the three SANTA longs (DAX, FTSE, US500). ignition, wvb, TPS still paused; nothing newly paused. Weekly report was sent Thu 24 Dec.

## 2026-12-28 (Mon)
- LIVE coil NQ short | 05:35 Asia | +37.8 / +£0.38 (IG trail stop, 94 min) | best +62.4, kept 61% | 2h after: +18.1 more in the short's favour.
- LIVE coil NQ short | 12:05 EU midday | −50.0 / −£0.50 (IG stop, 50 min) | best +20.5 (41% of loss) → not a winner turned loser | 2h after: −22.6 (price kept rising) → loss was real.
- LIVE coil NQ long | 15:15 US morning | −50.9 / −£0.51 (IG stop in 3.8 min, entry bar) | best +11.2 → straight to stop | 2h after: +14.0 in the long's favour → stopped on the dip before a rise.
- LIVE score NQ long | 14:55 US open | +67.5 / +£0.68 (IG stop, trailed, 25 min) | best +108.3, kept 62% | 2h after: −7.3 → exit well timed.
- DEMO ignition NQ short 06:50 | +98.8 / +£16.80 (IG limit, 5 bars) — best demo trade in weeks (ignition is off live since 28 Nov, doc 285; not in trade_excursions output, read from trades.csv).
- DEMO coil x3: S 05:35 +£0.32 (kept 54%); L 15:15 −£0.50 (straight to stop in 3.9 min, mirrors live; +17 in its favour after); L 18:35 +£0.20 (kept 42%; +52 more after). Net +£0.02.
- DEMO range x7: USDJPY S 01:30 −£1.51 (best +13.0 vs loss 9.4 → winner turned loser); NQ S 14:00 +£3.17; US500 L 14:30 +£0.53; FTSE S 14:30 −£1.41 (never meaningfully up); NQ S 15:15 +£1.80; GBPUSD L 17:30 +£0.27; US500 S 18:30 −£0.35 (best +9.1 vs loss 2.6 → small winner turned loser). Net +£2.50; winners kept 93% of their peaks.
- DEMO score x3 NQ longs (14:50, 19:15, 20:05): +£0.26, +£0.22, +£0.08 — kept 41% of peaks on average; price ran another 40–73 points after each stop.
- Account: IG balance £395.87 (book_eq pot.acc); runner pot £403.50, all books −£95.18 (us_close 20:40). Ledgers: book_eq −£67.61 + daily −£41.62 = −£109.23, gap £14.05 — the usual ≈£5.4 closed-trade gap plus open profit on the four open daily positions (SANTA DAX, FTSE, US500; CON US500), not yet in any ledger. ignition and wvb paused (manual / drift); TPS live n4 −£9.26/trade, not paused; nothing newly paused. Entries on.
- Live today +£0.05 on 4 (coil −£0.63 on 3, score +£0.68 on 1); demo +£19.88 on 14. No live winners turned losers.

Today's lesson: coil's 15:15 long was stopped inside 4 minutes on both live and demo and then went its way, while score's 14:55 long caught 108 points — the 14:30–15:30 window again hurts coil and helps score, so the no-entry window test should be engine by engine (coil first). Demo score's trailing stop kept well under half of three rising-market longs.

## 2026-12-29 (Tue)
- LIVE coil NQ long | 01:50 Asia | +41.5 / +£0.42 (IG trail stop, 99 min) | best +69.6, kept 60% | 2h after: −3.2 → exit well timed.
- LIVE coil NQ long | 05:15 Asia | −50.1 / −£0.50 (IG stop, 226 min) | best +27.3 (55% of loss) → not a winner turned loser | 2h after: −87.7 → loss was real.
- LIVE coil NQ short | 13:40 pre-US open | −50.3 / −£0.50 (IG stop, 28 min) | best +0.1 → straight to stop | 2h after: +32.1 in the short's favour → stopped before the move it wanted.
- LIVE score NQ long | 15:00 US open | −30.7 / −£0.31 (IG stop, 10 min) | best +25.0 (81% of loss) → not a winner turned loser | 2h after: −32.1 → loss was real.
- LIVE CON US500 long (daily) | entered 28 Dec close | 7,420.1 → 7,392.9 / −£0.27 (1 day).
- DEMO coil x4: L 01:50 +£0.40 (kept 59%); S 13:40 −£0.50 (straight to stop, mirrors live; +43 in its favour after); S 17:05 +£0.20 (kept 42%; +71 more after); S 18:35 +£0.26 (kept 48%). Net +£0.36.
- DEMO range x9 (ledger): winners kept 93% of peaks; GBPUSD L 16:00 −£1.69 (never meaningfully up); NQ L 18:15 −£0.84 (regime exit; best +33.7 vs loss 24.7 → winner turned loser); US500 L 15:00 −£0.53 (best +13.8 vs loss 3.4 → winner turned loser). Net +£0.04.
- DEMO score x3 NQ shorts: 17:10 −£0.39 (straight to stop; price then fell 143 in its favour); 17:30 +£0.51 (kept 66%); 19:05 +£0.06 (kept 19%). Net +£0.18.
- DEMO wvb x2 longs: GOLD 08:10 −£14.50 (best +4.4); NQ 14:35 −£14.15 (−236 pts, best +0.9, held 285 min). Net −£28.65 — never in profit; wvb rightly stays paused live.
- Account: runner pot £401.99, all books −£96.59 (us_close 20:40), entries on. Ledgers: book_eq −£67.96 + daily −£41.89 = −£109.85, gap £13.26 — the usual ≈£5.4 closed-trade gap plus open profit on the three SANTA longs (DAX, FTSE, US500). ignition and wvb paused (manual / drift); nothing newly paused (TPS n4 −£9.26/trade, coil n44 −£0.06/trade, not paused).
- Live today −£1.16 on 5 (coil −£0.58 on 3, score −£0.31 on 1, CON −£0.27); demo −£28.07 on 18. No live winners turned losers.

Today's lesson: the two stops that hit on the entry side of a move (live and demo coil 13:40 short, demo score 17:10 short) both then ran 30–140 points their way — a 50-point NQ stop is inside normal noise right before and after the US open; worth testing a wider stop or a later entry for coil in 13:30–15:30. Demo wvb's −£28.65 on two never-profitable longs confirms the drift pause.

## 2026-12-30 (Wed)
- LIVE coil NQ long | 01:45 Asia | −50.5 / −£0.51 (IG stop, 130 min) | best +12.7 (25% of loss) → not a winner turned loser | 2h after: +104.2 in the long's favour → stopped before the move it wanted.
- LIVE coil NQ long | 05:05 Asia | +32.6 / +£0.33 (IG trail stop, 15 min) | best +60.4, kept 54% | 2h after: −10.8 → exit well timed.
- LIVE coil NQ long | 09:05 Europe | +40.3 / +£0.40 (IG trail stop, 170 min) | best +67.3, kept 60% | 2h after: +24.3 more.
- LIVE coil NQ long | 12:45 pre-US open | −50.5 / −£0.51 (IG stop, 95 min) | best +7.7 → nearly straight to stop | 2h after: −256.3 → loss was real, stop saved a lot.
- LIVE coil NQ short | 15:30 US open | +124.8 / +£1.25 (IG trail stop, 3 min, entry bar only) | best +151.9, kept 82% | 2h after: +54.6 more.
- LIVE score NQ short | 15:30 US open | +113.1 / +£1.13 (IG stop, 15 min) | best +140.4, kept 81% | 2h after: +114.3 more.
- No daily-book trades closed (SANTA DAX/FTSE/US500 still open).
- DEMO: no trades closed. Every demo entry was refused by the 5x exposure cap — coil 05:00, 15:25, 15:30, 18:10; score ~10 signals 14:35–19:15; wvb NQ and US500 brackets 14:35. So demo missed the 15:30 shorts live caught. Cause not visible from the logs (no demo position in range/wvb state); the demo cap seems to see open exposure that isn't there, or demo daily-book positions are counting — check in the Saturday review. Also IG historical-data allowance exceeded on the demo key (falls back to 1-min bars) and a 403 at 05:51.
- Account: runner pot £404.10, all books −£94.40 (us_close 20:40), entries on. Ledgers: book_eq −£65.53 + daily −£41.89 = −£107.42, gap £13.02 — the usual ≈£5.4 closed-trade gap plus open profit on the three SANTA longs. ignition and wvb paused (manual / drift); nothing newly paused (coil n50 −£0.02/trade, score n39 +£0.17/trade, TPS n4 −£9.26/trade).
- Live today +£2.09 on 6 (coil +£0.96 on 5, score +£1.13 on 1); demo £0 on 0. No live winners turned losers.

Today's lesson: the US-open shorts (coil and score at 15:30) were the day — both kept 80%+ and price ran another 55–115 points after; meanwhile demo was blind all day because its exposure cap refused everything, so the demo record this week understates coil/score. Fix the demo cap reading before trusting demo comparisons.

## 2026-12-31 (Thu, New Year's Eve; last trading day of the week — 1 Jan closed)
- LIVE coil NQ short | 01:15 Asia | −50.0 / −£0.50 (IG stop, 85 min) | best +12.5 (25% of loss) → not a winner turned loser | 2h after: +33.0 in the short's favour → stopped before the move it wanted.
- LIVE coil NQ short | 06:05 Asia/pre-Europe | +45.6 / +£0.46 (IG trail stop, 82 min) | best +72.3, kept 63% | 2h after: +30.2 more.
- LIVE coil NQ short | 08:10 Europe open | −51.1 / −£0.51 (IG stop, 109 min) | best +29.0 (57% of loss) → not a winner turned loser | 2h after: +77.8 in the short's favour → stopped before the move it wanted.
- LIVE coil NQ short | 11:55 EU midday | +20.7 / +£0.21 (IG trail stop, 25 min) | best +46.6, kept 44% | 2h after: −51.3 → exit well timed.
- LIVE score NQ short | 15:05 US open | +59.9 / +£0.60 (IG stop, trailed, 20 min) | best +140.0, kept 43% | 2h after: +254.1 more → trail cut a big move.
- LIVE score NQ short | 15:35 US open | −1.3 / −£0.01 (IG stop, 5 min) | best +46.6 → winner turned loser (tiny, −£0.01) | 2h after: +219.8 more in its favour.
- No daily-book trades closed. TOM opened DAX and GOLD longs at the closes; SANTA DAX/FTSE/US500 still open.
- DEMO: no trades closed — every demo signal (score, noise, coil) refused by the 5x exposure cap again, second day running. Demo error file from 07:42 shows a runner start-up traceback (ig_runner.py __init__). Demo record this week therefore understates coil/score.
- Account: runner pot £402.26, all books −£96.16 (us_close 20:40), entries on; IG balance £395.94 (book_eq pot.acc). Ledgers: book_eq −£65.44 + daily −£41.89 = −£107.33, gap £11.17 — the usual ≈£5.4 closed-trade gap plus open profit on SANTA (and the two new TOM longs), not in any ledger. ignition and wvb paused (manual / drift); nothing newly paused (coil n55 −£0.03/trade, score n44 +£0.18/trade, TPS n4 −£9.26/trade).
- Live today +£0.25 on 6 (coil −£0.34 on 4, score +£0.59 on 2); demo £0 on 0. One live winner turned loser (score 15:35, −£0.01).

Today's lesson: the NQ fall after the US open ran 220–250 points beyond both score exits — score's trail took 43% of the first short and the re-entry was stopped for −£0.01 after being +46.6. Two coil shorts were also stopped 30–80 points before the move came. The stops/trails are too tight for the US-open move; test a looser trail for score after 15:00 alongside the coil no-entry window test.

## 2027-01-01 (Fri, New Year's Day — markets closed)
- No live or demo trades closed (trade_excursions: 0 trades since 1 Jan). SANTA DAX/FTSE/US500 and TOM DAX/GOLD longs still open.
- Account: runner pot £401.40, all books −£96.90 (us_close 20:40), entries on; −£0.86 since last night with no trades — overnight funding on the five open daily-book longs. Ledgers: book_eq −£65.03 + daily −£41.89 = −£106.92, gap £10.02 — the usual ≈£5.4 closed-trade gap plus open SANTA/TOM profit. ignition and wvb paused (manual / drift); nothing newly paused (TPS n4 −£9.26/trade, TOM n3 +£1.24/trade).
- Changes made today (not trades): IBS US 500 entry threshold 0.20 → 0.15 live (DK approved 21:14); noise momentum early close on demo only.
- Week Mon 28 Dec–Thu 31 Dec final ledger: live coil 18 −£0.34, score 18 +£1.96, noise 3 +£1.01, CON 1 −£0.27 = +£2.36; demo range 15 +£2.54, coil 7 +£0.38, ignition 1 +£16.80, score 6 +£0.74, wvb 2 −£28.65.
