"""Doc 362 - AuclairsDad's exit SHAPE on the live noise-momentum book. DK 6 Dec 16:53 "Can we apply any of our new techniques to other books?", 17:03 "Continue".
His exit (docs 351-353): a wide hard stop S; no break-even step; a trailing stop that only arms once the trade is 0.94 x S in favour (47 of 50 points)
and then sits 0.55 x S behind the best price (27.5 of 50), moved in real time. On NQ his S of 50 points is R times the 5-minute ATR(20), where
R = 50 / (median 5-minute ATR20 of US Tech 100, 1 Jan 2024-20 Nov 2026, complete bars) - computed by this script and printed, not chosen.
FIXED BEFORE THE RUN. Harness, data, costs, calibration and ADOPT rule are those of src/research/nm_exit_fixes.py (weekly review 5 Dec, checker VALID):
QQQ 1-min 2016-Nov 2026 -> 5-min bars, the live rule exactly as the IG runner trades it, IG spread 0.87 bp, 100% notional, 3% brake.
  B0  live rule (must reproduce yesterday's row: 2,372 trades, +12.76%/yr, Sharpe 1.65).
  A1  his exit INSTEAD of the band/TWAP stop: S = R x ATR20(5-min) at entry as a resting stop; arms at +0.94 S, trails 0.55 S behind the best price
      (5-minute bar extremes); the opposite-band reversal and the 16:00 close stay.
  A2  his exit ADDED to the live rule: the band/TWAP stop at the half-hour checks stays, plus the same resting stop and late trail.
ADOPT (unchanged): annual return up AND both halves (2016-20, 2021-26) up AND worst month not worse than B0. Sharpe, max drawdown and the
post-publication hold-out (May 2024 on) reported. This is a LIVE book: nothing changes on it from this test alone - a pass goes to DK with the numbers
and to the independent checker first. Money first."""
import sys, os, math, numpy as np, pandas as pd, warnings; warnings.filterwarnings("ignore")
root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); os.chdir(root)
sys.path[:0] = [os.path.join(root, "src", "engine"), os.path.join(root, "src", "engine", "strategies"), os.path.join(root, "src", "research")]
from core import Engine, Instrument
from noise_momo import precompute
import retest_intraday as RI, nm_exit_fixes as NX, nq_complete
ARM, TRAIL = 0.94, 0.55

class NMAD(NX.NMExit):
    def __init__(self, P, atr, R, keep_live, **kw):
        super().__init__(P, mode="live" if keep_live else "time", **kw); self.atr = atr; self.R = R; self.key = None
    def on_bar(self, c):
        o, h, l, cl = c.bar(); p = c.position
        if p is None: self.key = None
        else:
            k = (p.side, p.entry)
            if k != self.key:
                a = self.atr.get(c.t); self.key = k; self.S = self.R * float(a) if a is not None and np.isfinite(a) else None; self.best = p.entry; self.stp = None
                if self.S: self.stp = p.entry - p.side * self.S; c.move_stop(self.stp)
            if self.S:
                self.best = max(self.best, h) if p.side > 0 else min(self.best, l)
                if (self.best - p.entry) * p.side >= ARM * self.S:
                    new = self.best - p.side * TRAIL * self.S
                    if (new - self.stp) * p.side > 0: self.stp = new; c.move_stop(new)
        super().on_bar(c)

def main():
    nb = nq_complete.bars5(None, "2023-12-15", "2026-11-20 22:00"); h, l, cc = nb.high.values, nb.low.values, nb.close.values; pc = np.r_[cc[0], cc[:-1]]
    tr = np.maximum(h - l, np.maximum(abs(h - pc), abs(l - pc))); a = pd.Series(tr).ewm(alpha=1 / 20, adjust=False).mean().values[nb.index >= "2024-01-01"]; R = 50.0 / float(np.median(a))
    print(f"his stop in ATRs: 50 pts / median 5-min ATR20 {np.median(a):.2f} = R {R:.2f}", flush=True)
    x = pd.read_csv("data_alpaca/QQQ_1m.csv.gz", index_col=0); x.index = pd.to_datetime(x.index, utc=True, format="ISO8601"); P = precompute(x)
    x5 = x.resample("5min", label="left", closed="left").agg({"open": "first", "high": "max", "low": "min", "close": "last"}).dropna().assign(vol=1.0)
    H, L, C = x5.high.values, x5.low.values, x5.close.values; PC = np.r_[C[0], C[:-1]]; atr = pd.Series(pd.Series(np.maximum(H - L, np.maximum(abs(H - PC), abs(L - PC)))).ewm(alpha=1 / 20, adjust=False).mean().values, index=x5.index).shift(1)
    inst = Instrument("QQQ", "XNYS", spread_bp=0.87); rows = []
    for lab, mk in (("B0 live rule", lambda: NX.NMExit(P, mode="live")), ("A1 his exit instead of band/TWAP stop", lambda: NMAD(P, atr, R, False)), ("A2 his exit added to the live rule", lambda: NMAD(P, atr, R, True))):
        Rr = Engine(x5, inst, mk(), 100000, 4.0).run(); r = RI.daily_ret(Rr); T = Rr["trades"].copy(); T["ret"] = T.pnl / (T.entry * T["size"]); T["t"] = pd.to_datetime(T.exit_t).dt.tz_convert(None)
        mo = r.groupby(r.index.to_period("M")).sum(); e = (1 + r).cumprod()
        def per(a_, b_):
            rr = r[(r.index >= a_) & (r.index < b_)]; return rr.mean() * 252, (rr.mean() / rr.std() * math.sqrt(252)) if rr.std() > 0 else 0
        h1 = per("2016-01-01", "2021-01-01"); h2 = per("2021-01-01", "2027-01-01"); ho = per("2024-05-01", "2027-01-01")
        rows.append(dict(variant=lab, trades=len(T), win=round((T.ret > 0).mean(), 3), per_trade_bp=round(T.ret.mean() * 1e4, 2), annual=round(r.mean() * 252, 4), sharpe=round(r.mean() / r.std() * math.sqrt(252), 2),
                         worst_month=round(mo.min(), 4), maxdd=round((e / e.cummax() - 1).min(), 4), h1_annual=round(h1[0], 4), h1_sharpe=round(h1[1], 2), h2_annual=round(h2[0], 4), h2_sharpe=round(h2[1], 2),
                         holdout_annual=round(ho[0], 4), holdout_sharpe=round(ho[1], 2), exits=T.reason.value_counts().to_dict() if "reason" in T else ""))
        print(rows[-1], flush=True)
    O = pd.DataFrame(rows); b = O.iloc[0]; O["adopt"] = [(q.annual > b.annual and q.h1_annual > b.h1_annual and q.h2_annual > b.h2_annual and q.worst_month >= b.worst_month) if i else None for i, q in O.iterrows()]
    pd.set_option("display.width", 320); print(O.drop(columns=["exits"]).to_string(index=False)); O.to_csv("runs/research/nm_exit_ad_shape.csv", index=False)
if __name__ == "__main__": main()
