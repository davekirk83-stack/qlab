# Proposal 529 — risk per trade on the daily books, 2% -> 3% or 4% (30 Dec 2026)

Registered before the check. Nothing live is changed by this proposal.

## Why
DK 29 Dec: "Find ways to make me money. You decide." and 21:22 "I still need you to earn money".
The daily books (RSI4, RSI4L, TPS, TOM, SANTA, IBS, CON, TT) have the long checked record. At a pot of about
£395 the 2% risk-per-trade rule refuses most trades above IG's minimum stake risk, so open exposure is a
median of well under 1x the pot against the 5x limit (checker 527).

## The change proposed (config/live_pot.json only)
- `risk_per_trade`, `max_risk_at_min_stake` and the `risk_tiers` rows under a £2,500 pot: 0.02 -> 0.04 (milder: 0.03)
- `index_risk_cap`: 0.08 -> 0.16 (milder: 0.12), kept at four trades' worth as now
- Unchanged: exposure_x 5, day_stop 0.04, floor, TPS settings, IBS exception, book loss limits, intraday books.
Files: `live_pot_r2.json` (today), `live_pot_r3.json`, `live_pot_r4.json`.

## First replay (the proposer's, not checked)
`runs/research/checker470/replay_fix.py 1 <from> <to> <out> <cfg> 400`, pot £400, outputs `out_<n>_<years>.json`.
2019–26, before spread and financing:
| Risk | £400 becomes | a year | worst year | worst fall | days day stop blocked entries | peak exposure |
|---|---|---|---|---|---|---|
| 2% | £1,625 | +19.2% | +£2 | -13.8% | 2 | 3.9x |
| 4% | £3,638 | +31.8% | -£41 | -24.1% | 40 | 5.4x |
| 6% | £5,249 | +38.0% | -£99 | -36.6% | 64 | 5.4x (not proposed) |
2010–18 runs for 2/3/4% are in this folder for the checker (not looked at by the proposer before registering).

## Known history the checker must weigh
Checker 470 (26 Dec) approved index_risk_cap 0.08 and refused 0.10: at 0.10 exposure passed 5x on 3 days and
the gain vanished at the real pot after costs.

## Pass marks (fixed now)
A version is approved only if ALL hold, on the checker's own figures after costs:
1. Profit after spread and financing is higher than at 2% in BOTH 2010–18 and 2019–26.
2. The 5x exposure limit is never passed at entry, and peak exposure through price movement is explained.
3. Chance of the account reaching the floor (about £293 from £395) within 12 months is under 5%, and under 10% within 24 months (month-block bootstrap), and the worst historical start date does not reach it.
4. No code path reads risk in a way the config change misses or breaks (IBS exception, TPS, intraday books, day stop).
If only 3% meets them, 3%. If neither, no change.

## Addendum after registering: all six replays (proposer's reading, before costs)
| Years | Risk | £400 becomes | a year | worst year | worst fall | peak exposure | days over 5x | days day stop blocked |
|---|---|---|---|---|---|---|---|---|
| 2010–18 | 2% | £1,623 | +16.9% | +£26 | -14.8% | 4.55x | 0 | 6 |
| 2010–18 | 3% | £3,025 | +25.2% | -£39 | -20.5% | 4.98x | 0 | 26 |
| 2010–18 | 4% | £4,066 | +29.4% | -£85 | -24.9% | 5.00x | 1 | 60 |
| 2019–26 | 2% | £1,625 | +19.2% | +£2 | -13.8% | 3.95x | 0 | 2 |
| 2019–26 | 3% | £2,672 | +26.8% | -£24 | -18.9% | 4.92x | 0 | 10 |
| 2019–26 | 4% | £3,638 | +31.8% | -£41 | -24.1% | 5.37x | 2 | 40 |
