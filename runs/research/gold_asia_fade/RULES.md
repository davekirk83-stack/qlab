# Doc 543 - gold: fade the big jumps in Asian hours. Rules fixed 1 Jan 2027 before the build
Lead from checker 539 (K10, 240 min fade +21bp net, n 88, both halves; found on a grid, so it is NOT yet evidence).
Data: Dukascopy 1-minute XAUUSD 2020-2026 (build 2020-2022; judged 2023-2026 once); XAGUSD (silver) all years = unseen market, run once with the chosen gold version.
Jump: 5-minute change at least K x the average absolute 5-minute change of the previous 7,200 bars (lagged 5 bars). Asian hours = 22:00-07:00 UTC. At most one per 4 hours.
Trade: against the jump, entered at the close one minute after the alarm bar.
Build phase (2020-22 only), at most three revisions, looking at the trades: K in 6/8/10; exit = fixed hold 60/120/240/480 min, or at 07:00 UTC, or target at the pre-jump price
(full retrace) / half retrace with the time exit as backstop; stop = none, or 1x / 2x the jump size beyond entry. Pick ONE version on 2020-22.
Cost a side: gold 1.5bp (IG spot gold about 0.3-0.5 wide in Asian hours on ~3,500 = 0.9-1.4bp round trip, plus slippage), silver 3bp.
Control (matched drift): the same side, same clock minute, same exit rule, on each of the previous 20 trading days (no alarm needed). The trade must beat its control.
Pass marks on the judged sample: net > 0; t >= 2 across days; mean above control with t >= 2 on the difference; shorts after up-jumps net >= 0 on their own
(gold tripled, so longs alone prove nothing); silver net > 0.
Made money but misses a mark -> paper ledger, not closed. Lost money after the build -> closed with the trades shown.
