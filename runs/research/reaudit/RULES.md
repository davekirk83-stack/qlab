# Re-audit of closed ideas - rules, 2 Jan 2027 (DK: "Imagine what else you've missed with this approach"; doc 557 rule; DK 4 Dec: close only what lost money or was an error)

Source list: runs/research_register.csv (10 Nov 2026: 142 tests, 128 FAIL at a t-bar of about 3.8). The 128 reduce to these distinct ideas that MADE MONEY:
 A pre-FOMC drift on US indexes (Lucca & Moench 2015)      B TPS short ladder below the 200-day            C BTC liquidity ladder / grid family
 D RSI(4) dip on single shares                              E outside-day / inside-day, 5 days              F Donchian 55 long, crypto spot
 G bear-rally fade below the 200-day                        H Crabel NR7 breakout                            I Connors RSI(2) on shares, 5-worst reversal on shares
Already carried elsewhere (checked in the repo, not re-run here): B = TPSS on demo (src/ig_daily_books.py); C = DK v2 / range book on Revolut X paper; D and I =
shares, too big for IG at this pot, screener paper ledger (doc 545).
Re-run now on current data, each at the source's rule, IG costs (index 1bp round trip + 1.9bp a night; crypto 10bp a side on spot), periods as stated per idea,
worst stretch: A, E, F, G, H. Made money after costs in the recent period as well as overall -> paper ledger. Lost after costs -> stays closed, with the numbers.
A: long at the close before a scheduled FOMC decision day, out at the decision-day close; SPX, NDX, DJI, RUT; 2000-2011 (the paper's window), 2012-2019, 2020-2026.
   Second attempt (the paper's actual window is 2pm the day before to 2pm on the day): on QQQ 1-minute 2016-26, 14:00 NY the day before to 13:55 on the day.
