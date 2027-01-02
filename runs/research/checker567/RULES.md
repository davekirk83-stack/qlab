# Checker 567 — demo overnight engine: two fixes carried over from checker 566 (2 Jan 2027)
Proposal: proposal/ig_overnight_engine.py would replace src/ig_overnight_engine.py (3 changed lines). Nothing else changes.
F1: the engine returned at the top of on_bar5 when US Tech 100 was marked disabled for the session, so an open overnight position was not sold at the next open. Fix: the disabled flag gates entries only.
F2: a close order IG did not accept was booked as closed (exit nan, state cleared) while the position stayed open. Fix: keep the position and try again on the next bar.
Pass: both faults reproduced on the current file and gone on the proposal; entries and exits otherwise identical bar for bar over a replay (buy on the bar ending 15:55 New York above the 200-day on weeknights, sell on the first bar of the next session); no path to live as things stand; no new way to crash or to trade twice.
