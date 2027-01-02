# Nikkei SQ day opening-auction fade (doc 565) - rules fixed 2 Jan 2027 BEFORE the run

**Where it comes from / why it should work.** Nikkei 225 futures and options settle on the SQ (Special Quotation) value, which is computed from the
FIRST traded price of each of the 225 stocks on the morning of SQ day (2nd Friday of each month; quarterly "major SQ" in Mar/Jun/Sep/Dec is when the futures
expire as well as the options). Arbitrageurs, option hedgers and index-linked books holding expiring positions must trade AT the opening auction whatever the
price, so the opening print carries a one-off imbalance that is not information. Once the auction is done the forced flow is gone, so the opening jump should
give back in the following hours. Not in any earlier doc (search 2 Jan 2027: VIX-expiry Wednesday doc 367 is the US analogue and lost; no Nikkei SQ test).
IG instrument: Japan 225 spread bet (daily bet, one intraday trade). Data: Dukascopy Japan 225 CFD 1-minute, bid only (data_dukas/JPNIDXJPY_*_1m.csv.gz + fill file), UTC.

## Trade (fade)
- SQ day = 2nd Friday of the month; if TSE is closed that day (no row in data_daily/N225.csv) the previous trading day.
- ref = close of the last 1-minute bar stamped before 00:00 UTC (09:00 JST) that day, must be within 60 min of 00:00.
- signal s = close(bar 00:04) - ref (first five minutes of the cash session). Need bars 00:04, 00:05 and 02:24 present; else skip the day.
- Enter at the OPEN of bar 00:05 (so the signal window ends before the entry bar), direction = -sign(s) (fade). If s = 0 skip.
- Exit at the CLOSE of bar 02:24 (11:24 JST, end of morning session). Variant T2 (reported, not primary): exit at close of bar 05:54.
- Cost: 5bp round trip (primary; the spread at the open is wider than average and the data is bid only). Shown also at 3bp and 8bp.
- No stop, no sizing; returns in bp of entry price.

## Samples
- PRIMARY: major SQ (Mar, Jun, Sep, Dec). SECONDARY: all 12 months. TRAIN 2013-2019, TEST 2020-Nov 2026 (verdict on TEST and on both halves).
- CONTROLS (same rule, same costs): all other trading days; other Fridays (not SQ).
- MIRROR (go with the move) reported only as a lead, never as a result.

## Pass marks
- Answer 1 (made money?): PRIMARY net mean > 0 in TRAIN and in TEST (and by year-half), with n >= 25 each. Report worst trade, worst run of 5 trades, and money at IG minimum stake.
- Answer 2 (beyond luck?): TEST net t >= 2.0 and SQ-day result above the control-day result. With n < 100 this is expected to fail and does not close the idea.
- Any pass goes to the independent checker (own code) before being reported.
