"""Weekly review 5 Dec 2026: NOISE MOMENTUM exit candidates (live book, US Tech 100).
Why: 3 live trades 1-4 Dec, all stopped by the band/TWAP stop at a 30-minute check: 1 Dec sold near the low, 3 Dec gave back +100 pts,
4 Dec short bought back at the bounce high. Question: does a wider / time-only / breakeven exit beat the live rule on FULL history?

BASELINE = the live rule exactly as the IG runner trades it (doc 288/290/297; src/ig_noise_engine.py): QQQ 1-min 2016-Nov 2026 -> 5-min bars,
TWAP (vol=1), band 1.0, stop long < max(UB,TWAP) / short > min(LB,TWAP) checked at HH:00/HH:30, 100% notional, 3% brake, IG 0.87bp spread.
CALIBRATION: must reproduce doc 296/292: +13.2%/yr, Sharpe 1.65, worst DD -8.4%.
VARIANTS (exits only; entries unchanged; each labelled - only V2 is a published form of the source, the paper's 'base' opposite-band stop):
  V1 time-only: no band/TWAP stop; exit on the opposite-band reversal or at the close.
  V2 band-only stop: stop at the opposite band (the paper's base version) - wider.
  V3 grace 60: band-only stop for the first 60 min after entry, then the live band/TWAP stop.
  V4 breakeven at check: once a 30-min check shows open profit >= 1 band width (sigma x open), a resting stop sits at entry (IG stop order, intrabar).
  V5 breakeven intrabar: same, armed as soon as a 5-min bar's high/low reaches +1 band width.
JUDGED: per-trade return in % of notional (no fixed stop so no R; the book trades a fixed 100% notional, so % notional = % of book),
daily book returns -> annual, Sharpe, worst month, max DD; both halves (2016-2020 / 2021-2026) and hold-out (2024-05 on, post-publication).
Checker 5 Dec: VALID (all four verdicts); "annual" = daily mean x 252 (CAGR of the calibration run is 13.25%); Sharpe is the fair comparison as variants differ in volatility.
ADOPT only if mean improves AND both halves improve AND worst month is not worse.
Output: runs/research/nm_exit_fixes.csv (+ per-trade baseline percentiles for the live-vs-backtest check)."""
import sys, os, math, numpy as np, pandas as pd, warnings; warnings.filterwarnings("ignore")
root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path[:0] = [os.path.join(root, "src", "engine"), os.path.join(root, "src", "engine", "strategies")]
os.chdir(root)
from core import Engine, Instrument, Order
from noise_momo import NoiseMomo, precompute
import retest_intraday as RI

class NMExit(NoiseMomo):
    def __init__(self, P, mode="live", **kw):
        super().__init__(P, stop="vwap", sizing="base", brake=True, **kw); self.mode = mode
    def on_session_start(self, c):
        super().on_session_start(c); self.ent_m = None; self.be = False; self.bw = None
    def on_bar(self, c):
        o, h, l, cl = c.bar(); tny = c.t.tz_convert("America/New_York")
        m = tny.hour * 60 + tny.minute - 570 + c.e.bm - 1
        if self.o is None: self.o = o
        self.pv += (h + l + cl) / 3; self.v += 1.0
        p = c.position; cur = p.side if p is not None else 0
        if cur == 0: self.ent_m = None; self.be = False
        elif self.ent_m is None: self.ent_m = m; self.bw = getattr(self, 'next_bw', None)
        # V5: intrabar breakeven arming (5-min bar extreme reaches +1 band width)
        if self.mode == "be_bar" and cur != 0 and not self.be and self.ok and self.bw:
            fav = (h - p.entry) if cur > 0 else (p.entry - l)
            if fav >= self.bw: self.be = True; c.move_stop(p.entry)
        if not self.ok or m < 29 or (m + 1) % 30 != 0 or m >= 389 or c.last_bar_of_session: return
        s = self.sig[m]; ub = max(self.o, self.pc) * (1 + self.vm * s); lb = min(self.o, self.pc) * (1 - self.vm * s)
        vwap = self.pv / self.v if self.v > 0 else cl
        sig = 1 if cl > ub else -1 if cl < lb else 0
        stopped = 0
        if cur != 0:
            live_lvl = max(ub, vwap) if cur > 0 else min(lb, vwap)
            band_lvl = lb if cur > 0 else ub
            held = m - (self.ent_m if self.ent_m is not None else m)
            if self.mode in ("live", "be_check", "be_bar"): lvl = live_lvl
            elif self.mode == "time": lvl = None
            elif self.mode == "band": lvl = band_lvl
            elif self.mode == "grace60": lvl = band_lvl if held < 60 else live_lvl
            if self.mode == "be_check" and not self.be and self.bw and (cl - p.entry) * cur >= self.bw:
                self.be = True; c.move_stop(p.entry)
            if lvl is not None and ((cur > 0 and cl < lvl) or (cur < 0 and cl > lvl)):
                c.flatten("stop"); stopped, cur = cur, 0
        if sig != 0 and sig != cur and sig != stopped:
            if cur != 0: c.flatten("reverse")
            if stopped or cur != 0: self.ent_m = None; self.be = False     # checker 5 Dec: reset per-trade state on every new entry (stop-and-reverse too)
            self.next_bw = s * self.o                                       # band width in points at the entry decision
            c.cancel_all(); c.place(Order(sig, "market", size=c.equity * self.lev / self.o, tag="NM"))

def main():
    x = pd.read_csv("data_alpaca/QQQ_1m.csv.gz", index_col=0); x.index = pd.to_datetime(x.index, utc=True, format="ISO8601"); P = precompute(x)
    x5 = x.resample("5min", label="left", closed="left").agg({"open": "first", "high": "max", "low": "min", "close": "last"}).dropna().assign(vol=1.0)
    inst = Instrument("QQQ", "XNYS", spread_bp=0.87); rows = []; base_T = None
    # calibration: the unmodified live-rule class
    Rc = Engine(x5, inst, NoiseMomo(P, stop="vwap", sizing="base", brake=True), 100000, 4.0).run(); rc = RI.daily_ret(Rc)
    eq = (1 + rc).cumprod(); yrs = (rc.index[-1] - rc.index[0]).days / 365.25
    print(f"CALIBRATION (NoiseMomo class): {eq.iloc[-1]**(1/yrs)-1:+.1%}/yr Sharpe {rc.mean()/rc.std()*math.sqrt(252):.2f} maxDD {(eq/eq.cummax()-1).min():.1%} trades {len(Rc['trades'])}  [target +13.2%, 1.65, -8.4%]", flush=True)
    for mode, lab in (("live", "B0 live rule (subclass)"), ("time", "V1 time-only"), ("band", "V2 band-only stop"), ("grace60", "V3 grace 60 min"),
                      ("be_check", "V4 breakeven at check"), ("be_bar", "V5 breakeven intrabar")):
        R = Engine(x5, inst, NMExit(P, mode=mode), 100000, 4.0).run(); r = RI.daily_ret(R); T = R["trades"].copy()
        T["ret"] = T.pnl / (T.entry * T["size"]); T["t"] = pd.to_datetime(T.exit_t).dt.tz_convert(None)
        if mode == "live": base_T = T
        mo = r.groupby(r.index.to_period("M")).sum()
        def per(a, b):
            rr = r[(r.index >= a) & (r.index < b)]; tt = T[(T.t >= a) & (T.t < b)]
            return rr.mean() * 252, (rr.mean() / rr.std() * math.sqrt(252)) if rr.std() > 0 else 0, tt.ret.mean() * 1e4
        h1 = per("2016-01-01", "2021-01-01"); h2 = per("2021-01-01", "2027-01-01"); ho = per("2024-05-01", "2027-01-01")
        e = (1 + r).cumprod()
        rows.append(dict(variant=lab, trades=len(T), win=round((T.ret > 0).mean(), 3), per_trade_bp=round(T.ret.mean() * 1e4, 2),
                         annual=round(r.mean() * 252, 4), sharpe=round(r.mean() / r.std() * math.sqrt(252), 2), t_month=round(RI.mt(r), 2),
                         worst_month=round(mo.min(), 4), maxdd=round((e / e.cummax() - 1).min(), 4),
                         h1_annual=round(h1[0], 4), h1_sharpe=round(h1[1], 2), h1_bp=round(h1[2], 2),
                         h2_annual=round(h2[0], 4), h2_sharpe=round(h2[1], 2), h2_bp=round(h2[2], 2),
                         holdout_annual=round(ho[0], 4), holdout_sharpe=round(ho[1], 2), holdout_bp=round(ho[2], 2)))
        print(rows[-1], flush=True)
    O = pd.DataFrame(rows); b = O.iloc[0]
    O["adopt"] = [(r_.annual > b.annual and r_.h1_annual > b.h1_annual and r_.h2_annual > b.h2_annual and r_.worst_month >= b.worst_month) if i else None for i, r_ in O.iterrows()]
    pd.set_option("display.width", 300); print(O.to_string(index=False)); O.to_csv("runs/research/nm_exit_fixes.csv", index=False)
    # live vs backtest: per-trade distribution and losing streaks of the live rule
    q = base_T.ret.quantile([0.05, 0.1, 0.25, 0.5, 0.75, 0.9]).mul(100).round(3).to_dict()
    loss = (base_T.ret < 0).astype(int).values; streak3 = sum(1 for i in range(len(loss) - 2) if loss[i:i + 3].sum() == 3) / max(1, len(loss) - 2)
    first3 = [base_T.ret.iloc[i:i + 3].sum() for i in range(len(base_T) - 2)]
    print("baseline per-trade % notional quantiles:", q, "| loss rate", round(loss.mean(), 3), "| share of 3-trade runs all losers", round(streak3, 3),
          "| 3-trade sum 5th pct %", round(np.percentile(first3, 5) * 100, 3), "| live 1-4 Dec 3-trade sum %", round((-171.9 / 27368.4 - 51.2 / 27652.3 - 141.4 / 26899.2) * 100, 3))
    base_T.assign(year=base_T.t.dt.year).to_csv("runs/research/nm_exit_fixes_base_trades.csv", index=False)

if __name__ == "__main__": main()
