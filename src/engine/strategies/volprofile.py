"""Doc 293 batch E: volume-profile day trades on US Tech 100 / US500 proxies (QQQ/SPY 5-min with real SIP volume).
Prior session's profile: volume at price (typical price, 0.05% bins) -> POC (highest-volume bin) and value area (70% of volume around the POC).
  VAFILL (Dalton's "80% rule"): the session opens outside yesterday's value area, then a 5-min bar closes back inside it after 10:00 ->
         trade toward the far side of the value area; stop at the session's extreme beyond the open; flat at close.
  VABREAK: the session opens inside the value area, and a 30-min block (6 bars) closes entirely outside it -> go with it; stop at the POC;
           target 2R; flat at close.
Menu: filt none|trend|brake|calm, side both|long, exits base|poc (target the POC instead of the far edge / 1R for VABREAK)."""
import math, numpy as np, pandas as pd
from core import Order
from intraday_set import Base

def profiles(x5):
    ny = x5.tz_convert("America/New_York"); out = {}
    tp = (ny.high + ny.low + ny.close) / 3
    for d, g in ny.groupby(ny.index.date):
        t = tp.loc[g.index]; v = g.vol.values
        if v.sum() <= 0: continue
        step = float(t.mean()) * 0.0005; b = np.round(t.values / step).astype(int)
        s = pd.Series(v).groupby(b).sum(); b0 = int(s.index.min()); a = np.zeros(int(s.index.max()) - b0 + 1); a[s.index.values - b0] = s.values
        k = int(a.argmax()); lo = hi = k; tot = a.sum(); acc = a[k]
        while acc < 0.7 * tot and (lo > 0 or hi < len(a) - 1):          # expand toward the heavier neighbour, never past the range
            nl = a[lo - 1] if lo > 0 else -1.0; nh = a[hi + 1] if hi < len(a) - 1 else -1.0
            if nh >= nl: hi += 1; acc += nh
            else: lo -= 1; acc += nl
        poc, lo, hi = k + b0, lo + b0, hi + b0
        out[pd.Timestamp(d)] = (poc * step, lo * step, hi * step)
    P = pd.DataFrame(out, index=["poc", "val", "vah"]).T.sort_index(); return P.shift(1)    # yesterday's profile for today

class VAFill(Base):
    exits = ("base", "poc")
    def __init__(self, C, P, **kw): super().__init__(C, **kw); self.P = P
    def on_session_start(self, c):
        super().on_session_start(c); d = pd.Timestamp(c.t.tz_convert("America/New_York").date()); self.pr = self.P.loc[d] if d in self.P.index else None
    def on_bar(self, c):
        o, h, l, cl = self.track(c); m = self.minute(c)
        if self.done or self.pr is None or self.pr.isna().any() or m < 30 or c.last_bar_of_session: return
        poc, val, vah = self.pr
        if val <= self.o <= vah: self.done = True; return
        if not (val < cl < vah): return
        self.done = True; side = 1 if self.o < val else -1
        if not self.allowed(side): return
        stop = self.lo if side > 0 else self.hi; tgt = (vah if side > 0 else val) if self.exit == "base" else poc
        if side * (tgt - cl) > 0 and side * (cl - stop) > 0: c.place(Order(side, "market", stop=stop, target=tgt, risk_frac=0.01, tag="VAF"))

class VABreak(Base):
    exits = ("base", "poc")
    def __init__(self, C, P, **kw): super().__init__(C, **kw); self.P = P
    def on_session_start(self, c):
        super().on_session_start(c); d = pd.Timestamp(c.t.tz_convert("America/New_York").date()); self.pr = self.P.loc[d] if d in self.P.index else None; self.blk = []
    def on_bar(self, c):
        o, h, l, cl = self.track(c)
        if self.done or self.pr is None or self.pr.isna().any() or c.last_bar_of_session: return
        poc, val, vah = self.pr
        if c.session_bar == 0 and not (val <= self.o <= vah): self.done = True; return
        self.blk.append((h, l))
        if len(self.blk) < 6: return
        bh = max(b[0] for b in self.blk[-6:]); bl = min(b[1] for b in self.blk[-6:])
        side = 1 if bl > vah else -1 if bh < val else 0
        if not side: return
        self.done = True
        if not self.allowed(side): return
        R = abs(cl - poc); tgt = cl + side * (2 if self.exit == "base" else 1) * R
        if R > 0: c.place(Order(side, "market", stop=poc, target=tgt, risk_frac=0.01, tag="VAB"))
