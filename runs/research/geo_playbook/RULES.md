# Geopolitical playbook map — rules fixed before any price is looked at (30 Dec 2026)

DK 30 Dec 11:11 Barbados: "We need to be able to capitalise on geopolitical moves and how the market tends to react, and over what period"; 11:13: "Yes please. Study previous military crises and strikes and how the market reacts."

A MAP, not a trade test: measure first, then say what looks tradeable. Any trade rule that comes out of it is registered and judged separately.

## Two event lists
1. **Named list** (`events.csv`, 58 events, 1986–2026): military strikes, war outbreaks, armed crises and the major terror attacks, written from memory of the published lists (CFRA/Stovall, LPL, Deutsche Bank, RBC, doc 439 and checker 439's additions) BEFORE looking at prices. `date` = the first US trading day on which markets could react (a weekend or after-the-close event goes to the next session). Each market uses its first close on or after that date, measured from its last close before.
   Types, fixed here: `kind` strike (limited strikes or a raid) / war (invasion or open-ended campaign) / crisis (stand-off, shoot-down, rupture, no campaign) / terror; `us_role` striker / target / none; `region` mideast / other; `supply` 1 if it is in or directly threatens a large oil producer or a tanker route; `announced` 1 if a public ultimatum, deadline, authorising vote or explicit warning of the strike came first.
   Cuba (28 Dec 2026) is on the list but has no forward returns yet; it is shown, not averaged.
2. **Objective list** (not chosen by me): Caldara–Iacoviello daily geopolitical-risk index, acts component (`data_risk/gpr_daily.csv`, 1985–21 Dec 2026). Event = a day on which GPRD_ACT is at least 3 times its own trailing 30-day average (excluding the day) and at least 200; one event per 30 days (the first). Newspapers print the day after, so the market day is the trading day BEFORE the index date (or that date if it is not a trading day... the last trading day strictly before the index date), and "on the day" is measured over that day and the next together.

## Markets (daily closes; what the repo and FRED have)
S&P 500 (1927–), Nasdaq Composite (1971–), VIX (1990–), Brent spot (1987–) and WTI spot (1986–), gold (2000–), US 10-year and 2-year yield (changes in points), dollar index (Fed major-currencies to 2019 spliced by returns to the broad index from 2006), yen and Swiss franc per dollar (haven test), bitcoin (2014–), DAX and FTSE (2000–).

## Measures
- The move ON the day (previous close to event-day close).
- From the event-day close: +1, +5, +10, +20, +40, +60 trading days. Each compared with the same market's ordinary move over that horizon (all days since the series began in the event era), and the share of events above zero.
- For shares: the lowest and highest close within 20 days of the event close, and whether the on-day move was fully recovered.
- Splits (fixed here): kind; us_role striker v not; supply 1 v 0; region; announced 1 v 0; and by the size of the first-day reaction in the market itself (largest third against the rest), which is known at the close and so usable.
- First half v second half of the events by date for every headline figure.

## What counts as a playbook line (fixed here)
A line "after event type X, market M moves D over H days" is **supported** only if, on the named list: the average excess over ordinary is in direction D with |t| of 2 or more, the same sign in both halves by date, at least 60% of events in direction D, and the objective list shows the same sign for the whole sample. **In testing** if it made money (right sign, positive after a notional 0.1% cost) but misses a mark. Otherwise **no pattern**. With about 10 splits and 14 markets and 7 horizons, chance alone will produce some |t| of 2: lines are read as groups that make sense together, and every supported line then goes to the independent checker with its own event additions.
