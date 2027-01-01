# Proposal 544 - defect D1: the book log is cut to its last 500 entries, and the live loss limits of Score and Coil are summed from that log
src/ig_book.py line 47 keeps only the last 500 log rows. ig_score_engine.live_lost() and ig_coil_engine.live_lost() add up their own rows in that log and stop the
book when the total is at or below minus the limit in config/live_pot.json (book_loss_limits_gbp). Once more than 500 rows exist, the oldest drop out and the
total is wrong (a book past its loss limit could restart, or a profitable book could be stopped). Live log today: 146 rows since 10 Nov (about 3 a trading day).
Change: one token, [-500:] -> [-5000:] (proposal/ig_book_patched.py). Nothing else. About 4-5 years of room at the present rate.
