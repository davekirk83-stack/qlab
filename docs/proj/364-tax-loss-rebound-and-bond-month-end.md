# 364 — Two new forced-flow ideas, 7 Dec 2026: tax-loss rebound (shares) and bond month-end extension (IN TESTING, neither a pass)

Rules and pass marks committed before the run (commit 767570b; one bug fixed after, see below). Live pot for reference: runs/ig_live/book_eq.json pot.acc = 378.45 (day 2026-12-07).
Scripts: src/research/tax_loss_rebound.py, src/research/bond_month_end.py. Checker code: runs/research/checker364a/, checker364b/ (written from the rules before reading my scripts).

## A. Tax-loss selling then rebound (share account held ~1 month; or IG share bets)
**Where it came from / why:** US holders sell the year's losers before 31 Dec for tax, and funds drop losers before year-end reports. Calendar-driven selling, not information, so the losers should be pushed down to mid-Dec and bounce when it stops. **Rule:** S&P 500 members at 30 Nov (point-in-time), bottom 10% by year-to-date return, equal weight, buy close 15 Dec, sell close 15 Jan; 40bp round trip (assumed). TRAIN 2006-15, TEST 2016-25.
**Bug found and fixed (mine):** the first run dropped 2006, 2017, 2023 because the FTSE files add UK-only days (US holidays) to the calendar; fixed by using US days only. Rules unchanged.
### 1. Did it make money?
| | years | losers net | abnormal vs universe | winners abnormal | hit | worst year |
|---|---|---|---|---|---|---|
| TRAIN 2006-15 | 10 | +0.79% | +0.09% | -0.15% | 70% | -13.8% (2007) |
| TEST 2016-25 | 10 | **+3.83%** (+3.29% as spread bet) | +2.13% | +1.35% | 80% | -2.7% |
| TEST 2016-20 / 2021-25 | 5 / 5 | +4.78% / +2.88% | +2.63% / +1.63% | +1.15% / +1.55% | 100% / 60% | |
Placebo windows (same losers held 30-330 days later): real beats 21 of 21 (placebos -1.04% to +1.96%). Per window year in pounds: about £3.83 per £100 in a month; on the £378 pot that is about £14 if fully invested (a share account, not a spread-bet leg).
### 2. Proven? No. Registered marks M1, M2 met on paper (t of yearly abnormal 3.25 on TEST). Checker reproduced every figure exactly, and found:
- **Not specific to losers:** winners also beat the universe (+1.35%), losers minus winners only +0.78% (t 0.70); in 2021-25 it is +0.09%. A plain top-volatility decile gives +3.08% abnormal, 90% hit in TEST (train -0.49%). Beta-adjusted losers abnormal +1.76% (t 2.66). So it is a December-January high-volatility/high-beta bounce in a bull run; nothing in train.
- Survivorship: price files cover 56% of members in train, 80% in test; almost none of the missing names left the index within 2 months, so the window return is little affected, but who enters the loser decile is.
- Only 10 test years; most of the t comes from 2016-20.
**Verdict: IN TESTING (made money in test, worst year -2.7%; not shown to be a tax-loss effect). Event/month check: not meaningful (single fixed Dec-Jan window, 21-day hold).**

## B. Bond index month-end extension (IG spread bet on the 10-year T-note, one day a month)
**Why:** bond index funds must buy newly issued bonds and extend duration at the month-end close; a dated, price-insensitive bid. **Rule:** long the last trading day's close-to-close, 1.5bp cost (assumed); primary excludes Feb/May/Aug/Nov (assumed roll months). TRAIN 2000-12, TEST 2013-26.
### 1. Did it make money?
| TNOTE | months | net per trade | hit | rank of last day among 21 end positions |
|---|---|---|---|---|
| TRAIN (excl) | 99 | +10.61bp | 62% | 1 |
| TEST (excl) | 111 | **+2.36bp** | 51% | 3 |
| TEST 2013-19 / 2020-26 | 56 / 55 | +5.35 / **-0.69bp** | | 2 / 8 |
| TEST all months | 166 | +3.55bp (checker, Nov 2026 partial dropped) | 53% | 2 |
IEF 2016-26 +6.18bp net (59% hit); TLT +5.83bp (all of it in 2016-19). S&P 500 on the same day is the opposite (-5.1bp, last of 21), so it is not general month-end drift. Money: 2.4bp on a day is about £0.50 a year per £1,000 of notional... in practice a few pounds a year on this pot: too small to matter alone.
### 2. Proven? No. Checker reproduced all numbers; t on NET returns is 1.06 (TEST excl), 1.81 (all months), my script printed gross t (1.73/2.51), which flattered it. Permutation p about 0.014 for the rank. Further checker findings: the roll premise is wrong (rolls land in Mar/Jun/Sep/Dec around the 20th-23rd, not month end; excluding Feb/May/Aug/Nov removes the best months, W1 +9bp there); the effect is a 3-day block (last 3 days +13.7bp, rank 1 of 19 blocks) not one day; strongest Jan-Jul, negative Aug-Nov (descriptive); gain is mostly in-session on TNOTE.
**Verdict: IN TESTING. Made money in total but M1 fails the second half (-0.69bp net on the primary; positive in both halves on all months), and it has faded (gross +6.85bp 2013-19, +0.81bp 2020-26).**

## Next
1. Tax-loss: build the paper ledger for the 2026 window (formation 30 Nov, buy 15 Dec, sell 15 Jan). Stock files end 9 Nov, so the 30 Nov ranking needs a refresh first (not done today). Also repeat with a size-neutral or small-cap universe (tax-loss effect is documented to be bigger there) and with a vol-matched control, to see whether any loser-specific part exists.
2. Bond: re-register as the last-3-days block on all months with net-t reported, TNOTE + IEF, and re-check roll dates; paper-track.
3. Machinery: demo runner is hitting IG's history allowance (doc 363) - cut its history requests.
4. Untried: EIA oil inventories, VIX-expiry Wednesday, earnings-announcement premium (needs earnings dates per stock), Russell reconstitution (needs membership lists).
