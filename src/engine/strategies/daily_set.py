"""Doc 293 batch B (+ E trend following): the failed daily ideas rebuilt as engine strategies on each market's own daily bars
(indices: own cash session; 24-hour markets: New York calendar day). Orders decided on the close fill at the NEXT day's open.
Size: 100% of equity in notional (explicit size), IG spread + overnight funding from the Instrument.
Shared improvement menu: filt none | trend (only with the side of the close vs its 100-day mean) | calm (skip when the 20-day realised
vol is above 1.5x its 1-year median) ; side both | long."""
import math, numpy as np, pandas as pd
from core import Order

def ctx(D):
    c = D.close; r = c.pct_change(); out = pd.DataFrame(index=D.index)
    d = c.diff(); u = d.clip(lower=0).ewm(alpha=0.5, adjust=False).mean(); dn = (-d.clip(upper=0)).ewm(alpha=0.5, adjust=False).mean(); out["rsi2"] = 100 - 100 / (1 + u / dn)
    out["ma5"] = c.rolling(5).mean(); out["ma100"] = c.rolling(100).mean(); out["ma20"] = c.rolling(20).mean(); out["sd20"] = c.rolling(20).std()
    for n in (10, 20, 55, 63): out[f"hi{n}"] = D.high.rolling(n).max(); out[f"lo{n}"] = D.low.rolling(n).min()
    for n in (10, 20, 30, 50): out[f"ema{n}"] = c.ewm(span=n, adjust=False).mean()
    out["mom63"] = c.pct_change(63); out["mom126"] = c.pct_change(126)
    v = r.rolling(20).std(); out["wild"] = v > 1.5 * v.rolling(250, min_periods=120).median()
    return out

class DBase:
    exits = ("base",)
    def __init__(self, X, filt="none", side="both", exit="base"):
        self.X, self.filt, self.sidem, self.exit = X, filt, side, exit; self.held = 0
    def row(self, c): return self.X.iloc[c.i]
    def ok(self, c, side):
        x = self.row(c)
        if self.sidem == "long" and side < 0: return False
        if self.filt == "trend" and (pd.isna(x.ma100) or np.sign(c.bar()[3] - x.ma100) != side): return False
        if self.filt == "calm" and bool(x.wild): return False
        return True
    def go(self, c, side, tag):
        p = c.position
        if p is not None and p.side == side: return
        if p is not None: c.flatten("reverse")
        c.cancel_all(); c.place(Order(side, "market", size=c.equity / c.bar()[3], tag=tag)); self.held = 0
    def flat(self, c, why):
        if c.position is not None: c.flatten(why)

class Dip(DBase):
    """S3-style dip: RSI(2) < 10 -> long next open (shorts: RSI(2) > 90); exit at the first close back through the 5-day mean (base) |
    the same or after 10 days (cap10) | after 3 days (d3)."""
    exits = ("base", "cap10", "d3")
    def on_bar(self, c):
        x = self.row(c); cl = c.bar()[3]; p = c.position
        if p is not None:
            self.held += 1
            if (self.exit != "d3" and p.side * (cl - x.ma5) > 0) or (self.exit == "cap10" and self.held >= 10) or (self.exit == "d3" and self.held >= 3): self.flat(c, "exit"); return
            return
        if pd.isna(x.rsi2) or pd.isna(x.ma5): return
        if x.rsi2 < 10 and self.ok(c, 1): self.go(c, 1, "DIP")
        elif x.rsi2 > 90 and self.ok(c, -1): self.go(c, -1, "DIP")

class Donchian(DBase):
    """Turtle-style breakout: close above the prior 20-day high -> long; below the 20-day low -> short; exit on the opposite 10-day channel
    (base) | opposite 20-day channel (d20) | 55-day entry with 20-day exit (s55)."""
    exits = ("base", "d20", "s55")
    def on_bar(self, c):
        X = self.X; i = c.i
        if i < 60: return
        cl = c.bar()[3]; n_in = 55 if self.exit == "s55" else 20; n_out = 10 if self.exit == "base" else 20
        hi = X[f"hi{n_in}"].iloc[i - 1]; lo = X[f"lo{n_in}"].iloc[i - 1]; xhi = X[f"hi{n_out}"].iloc[i - 1]; xlo = X[f"lo{n_out}"].iloc[i - 1]
        p = c.position
        if p is not None and ((p.side > 0 and cl < xlo) or (p.side < 0 and cl > xhi)): self.flat(c, "channel exit"); p = None
        if p is None:
            if cl > hi and self.ok(c, 1): self.go(c, 1, "DON")
            elif cl < lo and self.ok(c, -1): self.go(c, -1, "DON")

class Bollinger(DBase):
    """Bollinger mean reversion: close below the lower 20-day 2-sd band -> long, exit at the middle band (base) | upper band (far);
    shorts mirror. Variant 'break': breakout instead (close above the upper band -> long, exit at the middle)."""
    exits = ("base", "far", "break")
    def on_bar(self, c):
        x = self.row(c); cl = c.bar()[3]
        if pd.isna(x.sd20): return
        up, lo, mid = x.ma20 + 2 * x.sd20, x.ma20 - 2 * x.sd20, x.ma20; p = c.position
        if p is not None:
            tgt = (up if p.side > 0 else lo) if self.exit == "far" else mid
            if self.exit == "break":
                if p.side * (cl - mid) < 0: self.flat(c, "mid")
            elif p.side * (cl - tgt) >= 0: self.flat(c, "target")
            return
        if self.exit == "break":
            if cl > up and self.ok(c, 1): self.go(c, 1, "BB")
            elif cl < lo and self.ok(c, -1): self.go(c, -1, "BB")
        else:
            if cl < lo and self.ok(c, 1): self.go(c, 1, "BB")
            elif cl > up and self.ok(c, -1): self.go(c, -1, "BB")

class MACross(DBase):
    """Always-in moving-average trend: long when EMA fast > EMA slow, else short (or flat if side=long). exits pick the pair: 10/30 | 20/50 (base) | 30/50"""
    exits = ("base", "10_30", "30_50")
    def on_bar(self, c):
        x = self.row(c); f, s = {"base": (20, 50), "10_30": (10, 30), "30_50": (30, 50)}[self.exit]
        if c.i < 60: return
        side = 1 if x[f"ema{f}"] > x[f"ema{s}"] else -1
        if self.ok(c, side): self.go(c, side, "MAX")
        else: self.flat(c, "filter")

class TSMOM(DBase):
    """Time-series momentum (Moskowitz et al.): hold the sign of the past 63-day (base) or 126-day (m126) return, re-decided weekly (Fridays);
    'both' variant uses the agreement of the two."""
    exits = ("base", "m126", "both")
    def on_bar(self, c):
        x = self.row(c)
        if c.t.dayofweek != 4 and c.position is not None: return
        m = {"base": np.sign(x.mom63), "m126": np.sign(x.mom126), "both": np.sign(x.mom63) if np.sign(x.mom63) == np.sign(x.mom126) else 0}[self.exit]
        if pd.isna(m) or m == 0: self.flat(c, "no signal"); return
        side = int(m)
        if self.ok(c, side): self.go(c, side, "TSM")
        else: self.flat(c, "filter")

class QHigh(DBase):
    """Quarter-high breakout (long only by design; shorts = quarter-low break): close above the prior 63-day high -> long, exit on a close below the 20-day
    low (base) | the 10-day low (tight) | after 20 days (d20)."""
    exits = ("base", "tight", "d20")
    def on_bar(self, c):
        X = self.X; i = c.i
        if i < 70: return
        cl = c.bar()[3]; p = c.position
        if p is not None:
            self.held += 1; lo = X["lo10" if self.exit == "tight" else "lo20"].iloc[i - 1]; hi = X["hi10" if self.exit == "tight" else "hi20"].iloc[i - 1]
            if (self.exit == "d20" and self.held >= 20) or (self.exit != "d20" and ((p.side > 0 and cl < lo) or (p.side < 0 and cl > hi))): self.flat(c, "exit")
            return
        if cl > X.hi63.iloc[i - 1] and self.ok(c, 1): self.go(c, 1, "QH")
        elif cl < X.lo63.iloc[i - 1] and self.ok(c, -1): self.go(c, -1, "QH")

DSTRATS = {"Dip": Dip, "Donchian": Donchian, "Bollinger": Bollinger, "MACross": MACross, "TSMOM": TSMOM, "QHigh": QHigh}
