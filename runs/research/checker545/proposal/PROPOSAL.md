# Proposal 545 - ONF (demo-only overnight fear-night book) exempt from the one-US-index rule
ONF = buy US Tech 100 about 20 minutes before the US cash close when the daily RSI(2) is under 10, sell at the next 09:35 New York open (doc 284: 60 trades 2020-26 on
Dukascopy, +110 points a night net, 73% won, t 3.3; Alpaca QQQ +29bp a night, every year positive). On demo since 28 Nov. Its first signal came on 31 Dec 2026 and was
refused: "SKIP ONF NQ: already holding US500 (one US index at a time)" - the Santa book held US 500. So five weeks of demo produced no ONF evidence.
Change (src/ig_daily_books.py, two tuples on the one-US-index rule): ONF neither is blocked by nor blocks another US-index position, as CON/TT/BBD/RSI4D already are.
ONF is not in config/live_pot.json, so on LIVE the BOOKS dict never contains ONF, no ONF position can exist, and the two tuples are only ever tested against other books.
Claim to verify: LIVE behaviour is byte-identical; on DEMO the only change is that ONF can open beside another US-index position and other books can open beside ONF.
