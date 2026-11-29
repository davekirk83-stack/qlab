"""Zarattini & Aziz (2023) "Can Day Trading Really Be Profitable?" - 5-minute opening range breakout on QQQ, as published:
first 5-minute candle (09:30-09:35 ET) up -> buy at 09:35; down -> short; open == close -> no trade.
Stop: the first candle's low (long) / high (short). Target: 10 x the entry-stop distance. Otherwise exit at the 16:00 close.
Size: lose 1% of current capital at the stop, max 4x leverage; $25,000 start; commission $0.0005/share; no spread/slippage.
Published, Jan 2016 - Feb 2023: CAGR 33.2% (QQQ buy-and-hold 14.9%), 1,795 trades; replications report ~+0.13 R/trade gross, ~24% hit."""
import math
from core import Order

class ORB:
    def __init__(self, or_minutes=5, target_R=10.0, risk_frac=0.01, bar_minutes=1):
        self.k = or_minutes // bar_minutes; self.tR, self.rf = target_R, risk_frac
    def on_session_start(self, c): self.hi, self.lo, self.o = -math.inf, math.inf, None; self.done = False
    def on_bar(self, c):
        if self.done: return
        o, h, l, cl = c.bar()
        if c.session_bar == 0: self.o = o
        self.hi, self.lo = max(self.hi, h), min(self.lo, l)
        if c.session_bar == self.k - 1:                     # opening range complete; order fills at the next bar's open (09:35)
            self.done = True
            if cl > self.o: side, stop = 1, self.lo
            elif cl < self.o: side, stop = -1, self.hi
            else: return
            c.place(Order(side, "market", stop=stop, target_R=self.tR, risk_frac=self.rf, tag="ORB"))
