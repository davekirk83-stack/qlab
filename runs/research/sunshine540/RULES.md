# Doc 540 rules (written 1 Jan 2027 before any weather or result was looked at)
IDEA (mine, not in the docs): mood and weather. Published: Hirshleifer & Shumway 2003 (sunshine in the exchange city and the day's index return). Mechanism: traders' mood/risk appetite; no forced flow. Tested as a tradable rule, not a correlation.
SIGNAL (known before entry): mean hourly cloud cover (Open-Meteo archive, ERA5 reanalysis) over the two hours before the exchange open, in the exchange city's local time. Sunny = mean cloud <= 30%; cloudy = >= 70%; in between = no view.
MARKETS/CITIES: SPX (primary, New York); confirmation on other cities: NDX/DJI/RUT share New York weather so are NOT independent (reported, not counted); FTSE (London), DAX (Frankfurt), CAC (Paris), N225 (Tokyo) = the unseen confirmation set.
RETURN: open-to-close log return in bp from data_daily OHLC. Cost 1.5bp round trip on US indices, 2.0bp on the others, charged on traded days.
RULE A (book): long the index open-to-close on sunny days, flat otherwise.
TESTS: (T1) mean(open-close) sunny minus cloudy, AFTER removing calendar-month means (season control), per market. (T2) Rule A net of cost, per year-half. (T3) permutation: shuffle sunny/cloudy labels within calendar month 2,000 times, p of the observed T1.
SPLIT: TRAIN 2000-2012, TEST 2013-Nov 2026; TEST halves 2013-19 / 2020-26. Verdict on TEST only.
PASS MARKS (answer 1, money): Rule A net mean per trade > 0 on SPX TEST and in both TEST halves. Answer 2 (beyond luck): T1 t>=2 on SPX TEST and T3 p<0.05, and T1>0 on at least 3 of the 4 other cities in TEST.
If answer 1 is met, the event/calendar check (event_check_trades.py) is run on the trade list. If SPX loses money net in TEST, the idea is closed.
Every setting above is final; no variant is run unless written here first.

## ADDENDUM 1 (1 Jan 2027, written before any weather series was loaded; the hourly download was blocked by Open-Meteo's daily quota until about 23:00 UTC)
STAGE 1 (existence test, NOT tradable): use the whole-day mean cloud cover of the exchange city (Open-Meteo daily `cloud_cover_mean`, same day as the return) in place of the two-hour pre-open mean. Same thresholds (sunny <=30, cloudy >=70), same splits, same T1/T3, same cities. It includes afternoon cloud, so Rule A under stage 1 is a look-ahead upper bound and is reported as such, not as a result.
Stage-1 gate: if T1 on SPX TEST is not positive with t >= 1.5, the idea is CLOSED as "no effect to trade" (the tradable version cannot beat its upper bound). If it is, STAGE 2 (the original rule, two hours before the open, hourly data) runs once the quota resets, and only stage 2 can pass the marks above.
