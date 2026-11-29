"""Doc 293 (DK 29 Nov 21:28 "Retest every failed idea" / "And look for ways in which they might be improved sufficiently to pass"):
the failed US-index day-trading ideas rebuilt as engine strategies, each with the same pre-declared improvement menu.
All run on 5-min cash-session bars (QQQ = US Tech 100 proxy, SPY = US500 proxy) at IG spread, flat by the close.

Shared improvement menu (decided on the PREVIOUS close only):
  filt  none | trend (trade only in the direction of the close vs its 20-day mean) | brake (skip the day after a 3%+ move)
        | calm (skip when yesterday's range > 2x its 20-day average)
  side  both | long (long trades only)
Each strategy also has its own exit variants (listed on the class)."""
import math, numpy as np, pandas as pd
from core import Order

def daily_context(x5):
    """x5: 5-min bars of the cash session (UTC). Returns per-NY-date: prev close, prev range, ma20 of closes (to prev), big move yday, calm flag."""
    ny = x5.tz_convert("America/New_York"); d = ny.groupby(ny.index.date).agg(o=("open", "first"), h=("high", "max"), l=("low", "min"), c=("close", "last"))
    d.index = pd.to_datetime(d.index); rng = d.h - d.l
    out = pd.DataFrame(index=d.index)
    out["pc"] = d.c.shift(1); out["prng"] = rng.shift(1); out["ma20"] = d.c.rolling(20).mean().shift(1)
    out["big"] = (d.c.pct_change().abs() > 0.03).shift(1).fillna(False)
    out["wild"] = (rng > 2 * rng.rolling(20).mean()).shift(1).fillna(False)
    out["r5"] = d.c.pct_change(5).shift(1)
    return out

class Base:
    exits = ("base",)
    def __init__(self, C, filt="none", side="both", exit="base", **kw):
        self.C, self.filt, self.sidem, self.exit = C, filt, side, exit; self.kw = kw
    def day_row(self, c):
        d = pd.Timestamp(c.t.tz_convert("America/New_York").date())
        return self.C.loc[d] if d in self.C.index else None
    def allowed(self, side):
        r = self.row
        if r is None or any(pd.isna(r[k]) for k in ("pc", "prng", "ma20")): return False
        if self.sidem == "long" and side < 0: return False
        if self.filt == "trend" and np.sign(r.pc - r.ma20) != side: return False
        if self.filt == "brake" and bool(r.big): return False
        if self.filt == "calm" and bool(r.wild): return False
        return True
    def on_session_start(self, c):
        self.row = self.day_row(c); self.o = None; self.hi = -math.inf; self.lo = math.inf; self.done = False; self.state = {}
    def track(self, c):
        o, h, l, cl = c.bar()
        if self.o is None: self.o = o
        self.hi, self.lo = max(self.hi, h), min(self.lo, l)
        return o, h, l, cl
    def minute(self, c):          # minutes after 09:30 at this bar's CLOSE
        t = c.t.tz_convert("America/New_York"); return t.hour * 60 + t.minute - 570 + c.e.bm

class WVB(Base):
    """Williams volatility breakout: at the open, buy stop open + k x prev range / sell stop open - k x prev range, stop at the other side (OCO).
    exits: base (flat at close) | t2 (target 2R) | be (stop to breakeven at +1R)"""
    exits = ("base", "t2", "be")
    def on_bar(self, c):
        o, h, l, cl = self.track(c); k = self.kw.get("k", 0.5)
        p = c.position
        if p is not None and self.exit == "be" and p.risk_pts == p.risk_pts:
            if p.side * (cl - p.entry) >= p.risk_pts: c.move_stop(p.entry)
        if self.done or c.session_bar != 0 or self.row is None or pd.isna(self.row.prng): return
        self.done = True; up = self.o + k * self.row.prng; dn = self.o - k * self.row.prng
        tR = 2.0 if self.exit == "t2" else math.nan
        if self.allowed(1): c.place(Order(1, "stop", level=up, stop=dn, target_R=tR, risk_frac=0.01, tag="WVB"))
        if self.allowed(-1): c.place(Order(-1, "stop", level=dn, stop=up, target_R=tR, risk_frac=0.01, tag="WVB"))

class OpenFade(Base):
    """Fade the first move of the day (doc 22 / 244): at 10:00, trade against the 09:30->10:00 move if it is > 0.25 x prev range;
    target = back to the 09:30 open; stop = the 09:30-10:00 extreme in the move's direction; exit at 11:30.
    exits: base | eod (no time cap) | half (target halfway back)"""
    exits = ("base", "eod", "half")
    def on_bar(self, c):
        o, h, l, cl = self.track(c); m = self.minute(c)
        if c.position is not None and self.exit != "eod" and m >= 120: c.flatten("11:30"); return
        if self.done or m != 30 or self.row is None: return
        self.done = True; mv = cl - self.o
        if abs(mv) < 0.25 * self.row.prng: return
        side = -int(np.sign(mv))
        if not self.allowed(side): return
        stop = self.hi if side < 0 else self.lo
        if abs(cl - stop) <= 0: return
        tgt = self.o if self.exit != "half" else cl - mv / 2
        c.place(Order(side, "market", stop=stop, target=tgt, risk_frac=0.01, tag="FADE"))

class LastHalfHour(Base):
    """Gao et al. intraday momentum: at 15:30 go with the sign of (prev close -> 10:00 return) [base] or (prev close -> 15:30) [late];
    flat at the close. No stop (exit is 30 min later). exits: base | late"""
    exits = ("base", "late")
    def on_bar(self, c):
        o, h, l, cl = self.track(c); m = self.minute(c)
        if m == 30: self.state["r1"] = cl / self.row.pc - 1 if self.row is not None and not pd.isna(self.row.pc) else float("nan")
        if self.done or m != 360 or self.row is None: return
        self.done = True; r = (cl / self.row.pc - 1) if self.exit == "late" else self.state.get("r1", 0.0)
        if r != r: return
        side = int(np.sign(r))
        if side == 0 or not self.allowed(side): return
        c.place(Order(side, "market", size=c.equity / cl, tag="LHH"))

class VWAPFade(Base):
    """VWAP fade (doc 283's crowned-then-killed idea): after 10:30, when price is > k x the day's running stdev of (price - TWAP) away
    from TWAP, fade back to TWAP; stop at 2x that distance; exit by 15:30. One trade a day. exits: base | eod"""
    exits = ("base", "eod")
    def on_session_start(self, c):
        super().on_session_start(c); self.tp = []
    def on_bar(self, c):
        o, h, l, cl = self.track(c); m = self.minute(c); self.tp.append((h + l + cl) / 3)
        if c.position is not None and self.exit == "base" and m >= 360: c.flatten("15:30"); return
        if self.done or m < 60 or m > 330 or self.row is None: return
        tw = float(np.mean(self.tp)); sd = float(np.std(np.array(self.tp) - tw)) or 1e-9; k = self.kw.get("k", 2.0)
        dev = cl - tw
        if abs(dev) < max(k * sd, 0.0015 * cl): return
        side = -int(np.sign(dev))
        if not self.allowed(side): return
        self.done = True; c.place(Order(side, "market", stop=cl + np.sign(dev) * abs(dev), target=tw, risk_frac=0.01, tag="VWAPF"))

class GapFade(Base):
    """Fade the opening gap: gap (open vs prev close) between 0.3% and 1.5% -> trade toward the prev close at 09:35;
    target = prev close; stop = 1 x gap beyond the open; exit at close. exits: base | half (target half the gap)"""
    exits = ("base", "half")
    def on_bar(self, c):
        o, h, l, cl = self.track(c)
        if self.done or c.session_bar != 0 or self.row is None or pd.isna(self.row.pc): return
        self.done = True; g = self.o / self.row.pc - 1
        if not (0.003 <= abs(g) <= 0.015): return
        side = -int(np.sign(g))
        if not self.allowed(side): return
        tgt = self.row.pc if self.exit == "base" else self.o - (self.o - self.row.pc) / 2
        c.place(Order(side, "market", stop=self.o + np.sign(g) * abs(self.o - self.row.pc), target=tgt, risk_frac=0.01, tag="GAPF"))

class Ignition(Base):
    """Ignition v1 without true delta (QQQ has no tick-rule delta in 1-min SIP bars): a 5-min bar with range >= 1.25 x the prior-20 average,
    direction = the candle, EMA20 vs EMA50 agree; stop 0.2% (~45 NQ pts) -> breakeven at +1/3 of the stop -> trail 1 ATR -> target 9 ATR, cap 36 bars,
    max 8 trades/day. exits: base | nobe (no breakeven) | wide (stop 0.35%)"""
    exits = ("base", "nobe", "wide")
    def on_session_start(self, c):
        super().on_session_start(c); self.n = 0; self.cool = 0
    def on_bar(self, c):
        o, h, l, cl = self.track(c); e = c.e; i = c.i
        if i < 60: return
        H, L, C = e.H, e.L, e.C
        rng = H[i] - L[i]; avg = float(np.mean(H[i - 20:i] - L[i - 20:i])); atr = avg
        p = c.position
        if p is not None:
            if not hasattr(self, "_e20"): pass
            fav = p.side * (cl - p.entry)
            if self.exit != "nobe" and fav >= p.risk_pts / 3: c.move_stop(max(p.stop, p.entry) if p.side > 0 else min(p.stop, p.entry))
            if fav >= p.risk_pts / 3:
                tr = cl - p.side * atr
                c.move_stop(max(p.stop, tr) if p.side > 0 else min(p.stop, tr))
            self.state["held"] = self.state.get("held", 0) + 1
            if self.state["held"] >= 36: c.flatten("cap"); self.state["held"] = 0
            return
        self.state["held"] = 0
        if self.cool > 0: self.cool -= 1; return
        if self.n >= 8 or c.last_bar_of_session or rng < 1.25 * avg or cl == o: return
        e20 = pd.Series(C[i - 59:i + 1]).ewm(span=20, adjust=False).mean().iloc[-1]; e50 = pd.Series(C[i - 59:i + 1]).ewm(span=50, adjust=False).mean().iloc[-1]
        side = 1 if cl > o else -1
        if np.sign(e20 - e50) != side or not self.allowed(side): return
        sp = (0.0035 if self.exit == "wide" else 0.002) * cl
        self.n += 1; self.cool = 3
        c.place(Order(side, "market", stop=cl - side * sp, target=cl + side * 9 * atr, risk_frac=0.01, tag="IGN"))

class Spike(Base):
    """Spike continuation (on 5-min bars x3 = 15-min blocks approximated by 5-min bars with 3x the scale): a 5-min bar with range >= 3 x the
    mean 5-min cash range of the previous 5 sessions; the NEXT bar extends the spike's extreme by > 0.25 x its range and closes beyond the spike close
    -> enter with the spike; stop at the confirming bar's opposite extreme; target 1 x spike range; exit after 24 bars (2h). exits: base | t2 | hold (EOD)"""
    exits = ("base", "t2", "hold")
    def on_session_start(self, c):
        super().on_session_start(c); self.cand = None; self.held = 0
        e = c.e; i = c.i; s = e.sess
        # mean 5-min range over the previous 5 sessions
        j = i - 1; seen = 0; tot = 0.0; cnt = 0; cur = s[i]
        while j >= 0 and seen < 5:
            if s[j] != cur: cur = s[j]; seen += 1
            if seen >= 1 and seen <= 5: tot += e.H[j] - e.L[j]; cnt += 1
            j -= 1
        self.ref = tot / cnt if cnt > 100 else math.nan
    def on_bar(self, c):
        o, h, l, cl = self.track(c)
        if c.position is not None:
            self.held += 1
            if self.exit != "hold" and self.held >= 24: c.flatten("2h")
            return
        if self.ref != self.ref: return
        if self.cand is not None:
            so, sh_, sl_, sc, sr = self.cand; self.cand = None
            side = 1 if sc > so else -1
            ext = (h - sh_) if side > 0 else (sl_ - l)
            if ext > 0.25 * sr and side * (cl - sc) > 0 and self.allowed(side) and not c.last_bar_of_session:
                stop = l if side > 0 else h
                if abs(cl - stop) > 0:
                    self.held = 0
                    c.place(Order(side, "market", stop=stop, target=cl + side * (2 if self.exit == "t2" else 1) * sr, risk_frac=0.01, tag="SPK"))
            return
        if h - l >= 3 * self.ref and cl != o: self.cand = (o, h, l, cl, h - l)

STRATS = {"WVB": WVB, "OpenFade": OpenFade, "LastHalfHour": LastHalfHour, "VWAPFade": VWAPFade, "GapFade": GapFade, "Ignition": Ignition, "Spike": Spike}
