# 503 — US spot Bitcoin ETF flows as a lead for Bitcoin (29 Dec 2026): follow-through over 3 days made money, unproven; stays in testing on paper

Live pot: runs/ig_live/book_eq.json pot.acc = £397.01 (day 2026-12-29; started £493.68 on 2026-11-10). Script src/research/btc_etf_flow_503.py (rules and pass marks committed before the first run; one later commit only extended the data, rules unchanged). Outputs runs/research/etf513/. Checker (own code, rules only): runs/research/checker503/chk.py, out.txt.

## Where the idea came from (original, not in docs or the register before today)
Spot-bitcoin ETFs create and redeem shares every day, so authorised participants must buy or sell real bitcoin to match. Investors herd, so flows run in streaks. The flow is only published after the US close (the data's price mark is ~21:00 UTC), so the only tradeable question is: does a big in/outflow day predict the next days? Different actor, data and market from anything in docs 1-502 (no prior script used data_etf). Idea for crypto, paper tracking (IG/Revolut-style costs assumed 20bp round trip + 3bp a night).

## Data
data_etf/etf_flows_tftc_2026-12-29.json (758 trading days, 11 Jan 2024 – 24 Dec 2026, free, CC-BY, tftc.io). The first run used the older file through 22 Oct 2026 (714 days); the 5 signals after 22 Oct are unseen data (H3).

## Rules (fixed before running; four variants tried in total)
z = (flow − mean of prior 60 days)/std of prior 60 days. Enter at the NEXT day's mark, one position at a time. F1: z≥+1 long, z≤−1 short, hold 1 day. F3: same, hold 3 days. C: z≤−2 long, hold 3 days.

## 1. Did it make money?
| Net bp per trade after 20bp + 3bp/night | n | All | H1 Jan24–Jun25 | H2 Jul25–Oct26 | H3 unseen Oct–Dec26 |
|---|---|---|---|---|---|
| F1 follow, 1 day | 123 | −23.8 | −60.3 | +16.6 | −67.6 |
| **F3 follow, 3 days** | 92 | **+75.8** | −5.1 | +137.7 | +253.9 (n 5) |
| C buy capitulation | 17 | −39.8 | +366 (n 6) | −277 (n 10) | −101 (n 1) |
- F1 and C lost money: not worth pursuing. F1's shorts lose (−89bp, t −2.1).
- **F3 made money**: +6,969bp summed over 92 trades (long legs +47.7, short legs +102.6 per trade; 54% win). By year: 2024 −12, 2025 +129, 2026 +108 bp per trade. Worst trade −1,069bp, best +1,976bp; worst stretch of the running total −5,112bp (about a −73% giveback of the gain, so large and lumpy). Buying every day for 3 days earns +16.7bp gross, so the drift tilt explains little of F3's +107.8bp gross.
- Mixed shape: the short leg loses at 1 and 2 days then pays at 3+ days (checker's horizon table), so the signal is not a clean 1-day lead; the longs' excess grows with hold (+10 at 1d, +23 at 3d, +119 at 7d), which looks like flow-driven momentum.
## 2. Proven? No. 
F3 pooled t 1.28 (checker: same); 2024 was negative (−12bp per trade, 30 trades). With 3 years there is one regime change (BTC fell through late 2025 to 2026), overlapping holds shrink the real sample, and 4 variants were tried. This is a lead, not a result. **Verdict: F1 CLOSED (lost money); C CLOSED (lost money, n 17); F3 IN TESTING, PAPER TRACKING.** Not demo-built, not live.
- **Checker reproduced every number** (n, gross, net, halves, legs, benchmarks exactly). No look-ahead: signal at the T mark uses flows to T; entry is T+1 (checker notes this is conservative, since the flow is public after the close).
- **Event/calendar check (F3 trades):** ex-ante, trades opened with a payrolls day within 2 days ahead (n 11) average −160bp against +108 for the rest, worse in BOTH halves; any of CPI/FOMC/payrolls (n 29) −37 vs +128, both halves. Sitting out lifts the sum from +6,969 to +8,726 (payrolls) and +8,043 (any). **Proposal only**: not confirmed on other data, so not applied. Only October is negative in both halves (n 10). Entry weekday: Tuesday +212 (n 32), Monday −58 (n 15): noise-level.

## Paper ledger (rules unchanged)
Each new flow day with |z|≥1: record side, entry = next day's 21:00 UTC mark, exit 3 trading days later, using tftc.io data.json (reachable, updates daily). Judge after 20 signals. Next: re-pull the file weekly, and test the same signal on the BTC perpetual funding/open-interest data (data_binance) to see whether it is flow or just momentum.
