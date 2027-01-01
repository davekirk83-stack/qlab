# Doc 539 - geopolitical events: the first hours. Rules fixed before any minute price is looked at (1 Jan 2027)

DK 30 Dec: "We need to be able to capitalise on geopolitical moves and how the market tends to react, and over what period". Doc 532 (checked): the
dependable part of the reaction is on the day itself. This asks whether it can be caught.

Data: Dukascopy 1-minute mids, 2020 - late 2026: gold, Brent, US crude, US 500, US Tech 100, Germany 40, dollar-yen, dollar-franc.

## Part 1 - the events themselves
`event_times.csv`: 27 events since 2020 that broke while markets were open, with the time of the first headline (UTC) written from memory BEFORE
looking at prices, and a confidence flag (high / medium = within about 30 minutes; low = could be an hour or more out). Events that broke at a
weekend or on a holiday (Hamas 7 Oct 2023, Iran 13 Apr 2024, Israel-Iran 26 Oct 2024, US-Iran 21 Jun 2025, Venezuela 3 Jan 2026, the Gulf war
28 Feb 2026 and others) are NOT in this part: nothing can be dealt until the reopen, and the reopening gap is the whole first move.
Measured: each market's move from its last price before the headline to +1, +5, +15, +60 and +240 minutes, signed in the expected direction
(gold up, oil up, shares down, dollar-yen and dollar-franc down), high/medium-confidence events separately.

## Part 2 - the practical question: a price alarm, on every day (not only event days)
ALARM (per market): the 5-minute change is K or more times that market's usual 5-minute change (the average size of a 5-minute change over the
previous 5 days of data), K = 6, 8 and 10; data continuous over those 5 minutes (no session gap); at most one alarm per market per 4 hours.
Alarms inside 5 minutes of a scheduled release time (08:30, 10:00, 14:00 and 14:30 New York; 10:30 New York on Wednesdays for oil) are counted
separately as "scheduled": a watch can rule those out by the clock.
TRADE on each alarm, fixed here: enter one minute after the alarm at that minute's price, WITH the move; stop at the price from before the move
(5 minutes before the alarm); out after 60 minutes (and a 240-minute version). Costs a side: gold 1bp, oil 2bp, indexes 0.87bp, currencies 0.5bp.
All alarms count, false ones included. The opposite trade (fade) is the same numbers with the sign turned and the cost taken again.
Reported: alarms a month; per trade after cost, t with one observation per day, 2020-22 against 2023-26, unscheduled against scheduled.
For the 27 events: on how many did an alarm fire within 4 hours of the headline, in which market first, how many minutes after it, how much of
the move from the pre-headline price to +240 minutes had already gone by the alarm, and what the alarm trade made.

## What counts
A lead worth building (then the independent check, then a paper ledger fed by a live alarm): an alarm trade that is positive after cost on
unscheduled alarms in both halves with t of 2 or more. Anything that made money but misses goes on paper. If following loses and fading makes
money on the same marks, that is the lead instead.
