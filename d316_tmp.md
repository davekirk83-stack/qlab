# 316 — Cash-hours idea on the other intraday books: already true; demo reality check (3 Dec 2026, 17:44)

DK 17:44: "Go on with that for now" (cash-hours filter on spike / range ladder).
- **Moot as a test:** the spike engine is already cash session only (09:30–16:00 NY, 15-min bars); the range ladder already trades US Tech 100 only in NY hours (13–20 UTC). Noise momentum is cash-hours by design. Nothing to filter.
- **Range ladder, demo since 26 Oct (runs/ig_demo/range_trades.csv): 38 trades, +£43, 53% win.** NQ +£59 (10 trades, of which one +£36.8), FTSE −£12.5, US500 −£6.3, GBPUSD +£1.3, USDJPY +£1.2. By week: +68 (26 Oct), then −20, −4, −1, +0.4, −0.2: **all the profit is the first week; since then it is −£25.** "Regime" exits −£23 on 5 trades.
- **Spike live (runs/ig_live/spike_trades.csv): 2 trades; first −£13.7 (NQ short 19 Nov, stopped, −229 pts).**
- Reading: neither is evidence of an edge; both are too few trades. No change made. Next candidate must be a genuinely new signal, not a re-filter.
