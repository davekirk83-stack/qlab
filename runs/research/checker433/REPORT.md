# Checker 433 - oil Monday short and gold overnight (independent code: check.py, output.txt)
Data to 21 Dec 2026, from May 2006. Monday = close of previous trading day to Monday close. bp = 0.01%.

## 1 Reproduction and the short net of cost
- USO: 976 Mondays, -17.3bp gross, median -8.9bp, win 47%, up 6 of 21 years; 2006-12 -21.5 / 2013-19 -22.4 / 2020-26 -8.2. Matches.
- BNO: 781 Mondays, -13.6bp gross. Matches.
- The t values do NOT match as a gross figure: t across years is -2.25 (USO) and -1.26 (BNO). The claimed -2.9 / -1.8 are the t of the long AFTER a 5bp cost, which flatters a short.
- USO short, 4bp, no financing: +13.3bp a trade, +6.2% a year, t +1.7, 13/21 years; periods +17.5 / +18.4 / +4.2.
- USO short, 4bp plus 7.5bp weekend financing: +5.8bp a trade, +2.7% a year, t +0.75, 11/21 years; periods +10.0 / +10.9 / -3.3.
- BNO short: +9.6bp (t +0.8, 8/17 years) without financing; +2.1bp (t +0.1) with it.
- Worst single Monday for the short -12.2% (16 Sep 2019, Saudi attack); also -8.7%, -8.5% (13 Jul 2026). Trade sd 2.6%.
- Max drawdown of the short (sum of returns, 1x): -100% without financing, -122% with, running 27 Apr 2020 to 20 Jul 2026.

## 2 Fund or commodity
- Front futures Mondays: WTI -9.8bp (t -1.3), Brent -17.3bp (t -2.25, 5/20 years). DBO -8.2bp (t -1.4). Same sign everywhere, weaker on WTI futures.
- Rolls: days where future and fund differ by >1.5% are 18% Mondays (WTI) and 20% (Brent) against 19% expected - no Monday bunching.
- USO Mondays on business days >10: -20.4bp; days 1-10: -14.2bp. Not a roll-window effect.
- Not just decay: USO other four weekdays average +4.2bp; Monday minus others -21.5bp (t -2.4). BNO -22.3bp (t -2.35).
- USO: the whole fall is the weekend gap (Fri close to Mon open -16.8bp); Monday's New York session -0.6bp. BNO gap -9.3, session -4.2.

## 3 General Monday effect?
- No. Same Mondays: S&P +2.6bp, GLD 0.0bp.
- USO Mondays when S&P fell -65bp (n 444), when it rose +23bp (n 532). Oil falls harder on down-Mondays than on other down-days (-29 to -51bp). Net of S&P beta the Monday figure is -18.9bp (t -2.5).

## 4 Robustness
- USO by year (bp): 06 -27, 07 -23, 08 -29, 09 -50, 10 +20, 11 -23, 12 -19, 13 -10, 14 -44, 15 -68, 16 -37, 17 -23, 18 -2, 19 +27, 20 -118, 21 +35, 22 +6, 23 +18, 24 +18, 25 -3, 26 -10 (45-48 Mondays each, 32 in 2006).
- Last 5 years +6.8bp (long gains, short loses); last 2 years -5.2bp, median +51bp.
- Excluding the 10 worst Mondays: USO -5.3bp (t -0.9), 2020-26 becomes +19.6bp; BNO -0.9bp. 2020-26 rests entirely on Mar-Apr 2020. Excluding 10 worst and 10 best: -13.3bp.
- Monday is the worst weekday in 2006-12 and 2013-19 and in 2020-26 for USO; for BNO it ties with Thursday in the first period.
- Shuffle of weekday labels inside each week, 1000 runs: a random "Monday" this bad 0.4% (USO), 0.1% (BNO); ANY weekday this bad 2.1% / 1.9%. Across the 3 markets looked at, roughly 5%.

## 5 Holidays
- The first run used calendar Mondays only (holiday weeks skipped). First trading day of week: USO -18.6bp (n 1078, t -2.4); the 102 non-Monday first days -30.9bp (median -0.7bp, noisy). Ordinary Tuesdays -4.1bp. So it is a "first day after the weekend" effect.

## 6 Gold
- GLD from May 2006: close-to-open +4.2bp (t +3.3, 16/21 years), open-to-close -0.4bp. Matches.
- By period, night: +6.4 / +0.1 / +6.2; day: -0.1 / -0.4 / -0.7.
- Night after 1bp: +3.2bp, +7.9%/yr, t +2.5, 15/21 years, 2013-19 -0.9bp. After 2bp: +2.2bp, +5.4%/yr, t +1.7, 13/21, 2013-19 -1.9bp.
- It is gold's whole return (buy and hold +9.4%/yr) earned at night; it paid nothing in 2013-19 when gold went nowhere, and max drawdown is -55% to -66%. No edge over holding gold; financing on a long would take more.

## Verdict
- Oil Monday short: WEAKER, not tradeable as proposed. The fall is real in the history (fund and futures, not rolls, not decay, not the stock market) but the fair t is about -2.2, it has not worked since mid-2020 outside four crash Mondays, and after 4bp plus weekend financing the short earns +5.8bp a trade (t +0.75) against a 2.6% trade sd and -12% weekend gap risk.
- Gold overnight: STANDS as a fact, FAILS as a trade distinct from simply holding gold.
