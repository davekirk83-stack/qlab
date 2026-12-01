"""Doc 301: AuclairsDad's layered NQ system rebuilt on REAL order flow (QQQ tick-signed buy/sell volume, 5-min bars, NY cash session).
Every threshold is a rolling PERCENTILE of its own past (prior 20 sessions only), so a setting means the same thing in 2016 and 2026.
Layers (his published architecture):
  REGIME  slope t-stat of the last 12 completed 30-min closes; hysteresis - switch on above the 80th pct of |t|, off below the 50th
  SETUP   compression: 20-bar range / ATR at or below its 30th pct, and volume decay (6-bar volume below its 40th pct)
  TRIGGER ignition: bar range >= 80th pct, one-sided flow (signed delta share >= 80th pct of |share| in the trade's direction),
          close in the outer 30% of the bar in that direction, and agreement with the regime direction (if regime gating is on)
  PATHS   'breakout' = setup within the last 6 bars + trigger;  'conviction' = trigger with delta share >= 95th pct (no setup needed)
  GOVERNORS max 8 entries/day, 3-bar cooloff after an exit, daily loss cap 3R, no entries in the first 15 min or after 15:30, flat 15:55
  EXITS (chosen first): hard stop S x ATR; breakeven after +B x ATR; trail T x ATR; target 9 ATR; time cap H bars
"""
import math, numpy as np, pandas as pd
from core import Order

def flow_bars(m1):
    """1-min flow rows (UTC) -> 5-min bars with vol, delta, share."""
    g = m1.resample("5min", label="left", closed="left")
    b = pd.DataFrame({"open": g.open.first(), "high": g.high.max(), "low": g.low.min(), "close": g.close.last(), "vol": g.vol.sum(),
                      "buy": g.buy.sum(), "sell": g.sell.sum()}).dropna(subset=["open"])
    b["delta"] = b.buy - b.sell; b["share"] = b.delta / b.vol.replace(0, np.nan); return b

def context(b, win_bars=78 * 20):
    """Per-bar features and their rolling past-only percentile thresholds."""
    c = b.close; tr = np.maximum(b.high - b.low, np.maximum((b.high - c.shift()).abs(), (b.low - c.shift()).abs()))
    X = pd.DataFrame(index=b.index); X["atr"] = tr.rolling(14).mean(); X["rng"] = b.high - b.low
    X["share"] = b.share; X["ash"] = b.share.abs(); X["cl_loc"] = (c - b.low) / (b.high - b.low).replace(0, np.nan)
    X["comp"] = (b.high.rolling(20).max() - b.low.rolling(20).min()) / X.atr
    X["v6"] = b.vol.rolling(6).sum()
    c30 = c.resample("30min").last().dropna(); y = c30.values; tt = np.full(len(y), np.nan); xs = np.arange(12.0)
    for i in range(12, len(y)):
        w = y[i - 12:i]; A = np.vstack([xs, np.ones(12)]).T; coef, res, *_ = np.linalg.lstsq(A, w, rcond=None)
        resid = w - A @ coef; se = math.sqrt((resid ** 2).sum() / 10) / math.sqrt(((xs - xs.mean()) ** 2).sum()); tt[i] = coef[0] / se if se > 0 else 0
    X["reg_t"] = pd.Series(tt, index=c30.index).reindex(b.index, method="ffill").shift(1)   # completed buckets only
    q = lambda s, p: s.shift(1).rolling(win_bars, min_periods=win_bars // 2).quantile(p)
    for pp in (60, 70, 80, 90): X[f"rng{pp}"] = q(X.rng, pp / 100); X[f"ash{pp}"] = q(X.ash, pp / 100)
    X["ash95"] = q(X.ash, 0.95); X["comp30"] = q(X.comp, 0.3); X["v640"] = q(X.v6, 0.4)
    X["regt80"] = q(X.reg_t.abs(), 0.8); X["regt50"] = q(X.reg_t.abs(), 0.5)
    return X

class ADFlow:
    def __init__(self, X, paths=("breakout", "conviction"), regime=True, stop=2.0, be=1.0, trail=1.0, target=9.0, hold=36, side="both", rq=80, aq=80, loc=0.7, fade=False):
        self.X, self.paths, self.regime_on = X, paths, regime; self.S, self.B, self.T, self.tgt, self.H, self.sidem = stop, be, trail, target, hold, side
        self.A = {k: X[k].values for k in X.columns}; self.rq, self.aq, self.loc, self.fade = rq, aq, loc, fade
    def on_session_start(self, c):
        self.n = 0; self.cool = 0; self.dayR = 0.0; self.reg = 0; self.setup_age = 99; self.held = 0; self.eq0 = c.equity
    def on_bar(self, c):
        A = self.A; i = c.i; o, h, l, cl = c.bar(); atr = A["atr"][i]
        tny = c.t.tz_convert("America/New_York"); m = tny.hour * 60 + tny.minute + 5
        # regime with hysteresis
        rt, on, off = A["reg_t"][i], A["regt80"][i], A["regt50"][i]
        if not np.isnan(rt) and not np.isnan(on):
            if self.reg == 0 and abs(rt) >= on: self.reg = int(np.sign(rt))
            elif self.reg != 0 and (abs(rt) < off or np.sign(rt) != self.reg): self.reg = 0
        # setup
        if not np.isnan(A["comp30"][i]) and A["comp"][i] <= A["comp30"][i] and A["v6"][i] <= A["v640"][i]: self.setup_age = 0
        else: self.setup_age += 1
        p = c.position
        if p is not None:
            self.held += 1; mv = p.side * (cl - p.entry)
            if self.B and mv >= self.B * self._atr: c.move_stop(max(p.stop, p.entry) if p.side > 0 else min(p.stop, p.entry))
            if self.T and mv >= self.B * self._atr:
                t = cl - p.side * self.T * atr; c.move_stop(max(p.stop, t) if p.side > 0 else min(p.stop, t))
            if self.held >= self.H or m >= 955: c.flatten("time")
            return
        if self.cool: self.cool -= 1
        if m >= 955 or c.last_bar_of_session: return
        if self.cool or self.n >= 8 or m < 585 or m > 930 or np.isnan(atr) or np.isnan(A[f"rng{self.rq}"][i]): return
        if (c.equity - self.eq0) <= -3 * 0.01 * self.eq0: return            # daily loss cap 3R
        sh = A["share"][i]
        if np.isnan(sh) or A["rng"][i] < A[f"rng{self.rq}"][i]: return
        side = int(np.sign(sh))
        if abs(sh) < A[f"ash{self.aq}"][i]: return
        loc = A["cl_loc"][i]
        if np.isnan(loc) or (side > 0 and loc < self.loc) or (side < 0 and loc > 1 - self.loc): return
        if self.sidem == "long" and side < 0: return
        if self.regime_on and self.reg != side: return
        path = None
        if "any" in self.paths: path = "TRG"
        elif "breakout" in self.paths and self.setup_age <= 6: path = "BRK"
        elif "conviction" in self.paths and abs(sh) >= A["ash95"][i]: path = "CNV"
        if path is None: return
        if self.fade: side = -side; path = "FADE"                      # his 4th algo type: mean reversion where the surge exhausts
        st = cl - side * self.S * atr; tg = cl + side * self.tgt * atr
        c.place(Order(side, "market", stop=st, target=tg, risk_frac=0.01, tag=path)); self.n += 1; self.held = 0; self.cool = 3; self._atr = atr
