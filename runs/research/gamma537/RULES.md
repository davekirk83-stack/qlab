# Doc 537 - the dip books on negative-gamma days: rules fixed before the run (31 Dec 2026)

Fault (checker 529, confirmed in the code): `src/ig_daily_books.py` open_pos() halves the stake it COUNTS on a negative-gamma day but, in live
mode, not the stake it PLACES, and then skips the entry because the placed stake is bigger than the counted one. So live takes no RSI4, RSI4L or TPS
index entry on those days, where doc 260's rule was "half risk". Dealer gamma on the S&P is negative tonight (-11.7bn), so this is live now.

Replay: `replay537.py` = checker 529's `replay529b.py` (the live runner driven day by day; minimum lots scaled so one lot is the same share of the
pot on every date as today; account reset to 395 pounds each January; IG spread "lo"; financing at the policy rate + 2.5%) with the gamma rule
switched on by date from SqueezeMetrics' history (the reading of the day before, as live uses). 1 Jun 2011 - 20 Nov 2026 (the history's span).
Config: today's config/live_pot.json.
Four modes:
 LIVE      the code as it stands (skips)
 OFF       no gamma rule: trade as on any other day
 HALF      what the rule intended: half the stake in whole minimum lots; a one-lot trade stays one lot
 HALFSKIP  half where that is at least one lot, otherwise skip
Measured: profit a year in pounds (each year from 395), by halves (2011-18, 2019-26), worst year, lowest point inside any year against the
floor room (102.84 pounds), trades taken; and the result of the gamma-day dip trades themselves against other days.
PASS MARKS for changing the live runner (all needed): the mode beats LIVE by 5 pounds a year or more on average AND is ahead in both halves;
its worst year is no more than 10 pounds worse than LIVE's; its lowest point inside any year stays above the floor (does not use more than
102.84 pounds of room). If none passes, the live behaviour stays and only the log wording is corrected to say the skip is deliberate.
Any change to the live runner goes to the independent checker as an exact patch before it is committed.
