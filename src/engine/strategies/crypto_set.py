"""Doc 293 batch C: the failed crypto ideas rebuilt as engine strategies on 15-min bars (24/7, positions may run across days).
Costs are set on the Instrument (perp venue ~10 bp round trip; Revolut X spot taker ~28 bp round trip, long only).
Shared menu: filt none | trend (only with the side of the close vs its ~4h-EMA200 equivalent: EMA 3200 of 15-min closes) | calm (skip when the
1-day realised vol is above 2x its 30-day median) ; side both | long."""
import math, numpy as np, pandas as pd
from core import Order

def ctx(x):
    c = x.close; r = c.pct_change(); out = pd.DataFrame(index=x.index)
    tr = np.maximum(x.high - x.low, np.maximum((x.high - c.shift()).abs(), (x.low - c.shift()).abs())); out["atr"] = tr.rolling(14).mean()
    out["ema_t"] = c.ewm(span=3200, adjust=False).mean(); out["ema20"] = c.ewm(span=20, adjust=False).mean(); out["ema50"] = c.ewm(span=50, adjust=False).mean()
    v = r.rolling(96).std(); out["wild"] = (v > 2 * v.rolling(96 * 30, min_periods=96 * 10).median()).fillna(False)
    out["r1"] = r; out["r4"] = c.pct_change(4)                       # 15-min and 1-hour returns
    d = c.diff(); u = d.clip(lower=0).ewm(alpha=1 / 2, adjust=False).mean(); dn = (-d.clip(upper=0)).ewm(alpha=1 / 2, adjust=False).mean(); out["rsi2"] = 100 - 100 / (1 + u / dn)
    out["lo20"] = x.low.rolling(20).min().shift(1); out["hi20"] = x.high.rolling(20).max().shift(1)
    out["lo96"] = x.low.rolling(96).min().shift(1); out["hi96"] = x.high.rolling(96).max().shift(1)
    return out

class CBase:
    exits = ("base",)
    def __init__(self, X, filt="none", side="both", exit="base"):
        self.X, self.filt, self.sidem, self.exit = X, filt, side, exit; self.held = 0; self.cool = 0
        self.A = {k: X[k].values for k in X.columns}
    def ok(self, c, side):
        i = c.i; cl = c.bar()[3]
        if self.sidem == "long" and side < 0: return False
        if self.filt == "trend" and np.sign(cl - self.A["ema_t"][i]) != side: return False
        if self.filt == "calm" and bool(self.A["wild"][i]): return False
        return not np.isnan(self.A["atr"][i])
    def manage(self, c, cap, trail_atr=None):
        p = c.position
        if p is None: return False
        self.held += 1; i = c.i; cl = c.bar()[3]
        if trail_atr:
            t = cl - p.side * trail_atr * self.A["atr"][i]; c.move_stop(max(p.stop, t) if p.side > 0 else min(p.stop, t))
        if self.held >= cap: c.flatten("time")
        return True
    def enter(self, c, side, stop, target=math.nan, tag=""):
        self.held = 0; c.place(Order(side, "market", stop=stop, target=target, risk_frac=0.01, tag=tag))

class PumpChase(CBase):
    """Chase a 1-hour move > 4 ATR(15m)... in its direction: enter next open, stop 2 ATR, trail 3 ATR; cap 24h (base) | 6h (short) | no trail, 2R target (t2)."""
    exits = ("base", "short", "t2")
    def on_bar(self, c):
        A = self.A; i = c.i; cl = c.bar()[3]
        if self.manage(c, 24 if self.exit == "short" else 96, None if self.exit == "t2" else 3.0): return
        if self.cool: self.cool -= 1; return
        mv = A["r4"][i] * cl; atr = A["atr"][i]
        if np.isnan(atr) or abs(mv) < 4 * atr: return
        side = int(np.sign(mv))
        if not self.ok(c, side): return
        self.cool = 8; st = cl - side * 2 * atr
        self.enter(c, side, st, cl + side * 4 * atr if self.exit == "t2" else math.nan, "PUMP")

class EMACross(CBase):
    """15-min EMA 20/50 cross: enter on the cross; stop 2 ATR; trail 3 ATR (base) | exit on the opposite cross (rev) | 4h cap (cap)."""
    exits = ("base", "rev", "cap")
    def on_bar(self, c):
        A = self.A; i = c.i; cl = c.bar()[3]
        if i < 2: return
        up = A["ema20"][i] > A["ema50"][i]; was = A["ema20"][i - 1] > A["ema50"][i - 1]
        p = c.position
        if p is not None:
            if self.exit == "rev" and (p.side > 0) != up: c.flatten("cross")
            self.manage(c, 16 if self.exit == "cap" else 10 ** 9, 3.0 if self.exit == "base" else None); return
        if up == was: return
        side = 1 if up else -1
        if self.ok(c, side): self.enter(c, side, cl - side * 2 * A["atr"][i], tag="EMAX")

class Cascade1h(CBase):
    """Hourly cascade bounce: 1-hour fall > 3% -> buy next open; target +1.5%, stop -2%, cap 12h (base) | target the mean of the last 20 bars (mean) |
    require the low to sit within 0.3% of the prior day's low (level)."""
    exits = ("base", "mean", "level")
    def on_bar(self, c):
        A = self.A; i = c.i; o, h, l, cl = c.bar()
        if self.manage(c, 48): return
        if self.cool: self.cool -= 1; return
        if A["r4"][i] > -0.03: return
        if self.exit == "level" and not (abs(l / A["lo96"][i] - 1) < 0.003): return
        if not self.ok(c, 1): return
        self.cool = 8; tgt = cl * 1.015 if self.exit != "mean" else float(np.mean(c.e.C[i - 20:i]))
        self.enter(c, 1, cl * 0.98, tgt, "CASC")

class RSI2MR(CBase):
    """RSI(2) mean reversion on 15-min: RSI2 < 5 -> long, > 95 -> short; exit when RSI2 crosses 50 (base) | after 8 bars (d8) | ATR 1.5 target (t)."""
    exits = ("base", "d8", "t")
    def on_bar(self, c):
        A = self.A; i = c.i; cl = c.bar()[3]; p = c.position
        if p is not None:
            if self.exit == "base" and p.side * (A["rsi2"][i] - 50) > 0: c.flatten("rsi50")
            self.manage(c, 8 if self.exit == "d8" else 32); return
        r = A["rsi2"][i]
        if np.isnan(r): return
        side = 1 if r < 5 else -1 if r > 95 else 0
        if side and self.ok(c, side): self.enter(c, side, cl - side * 3 * A["atr"][i], cl + side * 1.5 * A["atr"][i] if self.exit == "t" else math.nan, "RSI2")

class SFP(CBase):
    """Swing failure pattern (Gooner SFP): the bar trades below the prior 20-bar low and closes back above it -> long (mirror for shorts);
    stop below the wick; target 2R (base) | 3R (t3) | the opposite 20-bar extreme (range)."""
    exits = ("base", "t3", "range")
    def on_bar(self, c):
        A = self.A; i = c.i; o, h, l, cl = c.bar()
        if self.manage(c, 96): return
        lo, hi = A["lo20"][i], A["hi20"][i]
        if np.isnan(lo): return
        if l < lo < cl and self.ok(c, 1):
            st = l - 0.1 * A["atr"][i]; R = cl - st; tgt = hi if self.exit == "range" else cl + (3 if self.exit == "t3" else 2) * R
            if R > 0: self.enter(c, 1, st, tgt, "SFP")
        elif h > hi > cl and self.ok(c, -1):
            st = h + 0.1 * A["atr"][i]; R = st - cl; tgt = lo if self.exit == "range" else cl - (3 if self.exit == "t3" else 2) * R
            if R > 0: self.enter(c, -1, st, tgt, "SFP")

class DayBreak(CBase):
    """Directional breakout of the prior 24h range (the alt directional short / long): close beyond the 96-bar high/low -> go with it;
    stop at the middle of the range; trail 3 ATR (base) | hold 24h (d1) | 2R target (t2)."""
    exits = ("base", "d1", "t2")
    def on_bar(self, c):
        A = self.A; i = c.i; cl = c.bar()[3]
        if self.manage(c, 96 if self.exit == "d1" else 10 ** 9, 3.0 if self.exit == "base" else None): return
        if self.cool: self.cool -= 1; return
        hi, lo = A["hi96"][i], A["lo96"][i]
        if np.isnan(hi): return
        mid = (hi + lo) / 2; side = 1 if cl > hi else -1 if cl < lo else 0
        if side and self.ok(c, side):
            self.cool = 16; R = abs(cl - mid); self.enter(c, side, mid, cl + side * 2 * R if self.exit == "t2" else math.nan, "DBRK")

CSTRATS = {"PumpChase": PumpChase, "EMACross": EMACross, "Cascade1h": Cascade1h, "RSI2MR": RSI2MR, "SFP": SFP, "DayBreak": DayBreak}
