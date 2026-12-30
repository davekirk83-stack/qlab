"""Doc 530 (30 Dec 2026): NOISE MOMENTUM with the noise area sized by the VIX, not only by the trailing average move. ORIGINAL IDEA (daily session).
RULES AND PASS MARKS ARE COMMITTED BEFORE THE FIRST RUN. Nothing below is changed after seeing results except bugs, which are listed in the doc.

WHERE IT CAME FROM / WHY IT SHOULD WORK
Noise momentum (live, US Tech 100) trades when price leaves a 'noise area': sigma(t) = mean over the last 14 days of |price(t)/open - 1|, band = max(open, prev close) x (1 + sigma).
The band is a forecast of how far price wanders on a day with no news. Its input is 14 days of PAST moves, so it is wrong exactly when the market's mood has just changed:
after volatility jumps (VIX up on the day before) the band is too narrow, ordinary wandering crosses it, the book buys the noise and is stopped; after volatility dies away the band
is too wide and real trends are missed. The VIX is the options market's forecast of the size of the move, set by people paying for protection, and it is known before the 09:30 open (the previous close
is used: no look-ahead). Scaling the band by how far the VIX has moved from its own 14-day average puts the forward-looking part into the forecast.
(Not in earlier docs: 519 stood aside by opening strength; 342 used the VIX curve on dip books; 290 braked after a 3% day. Searched 30 Dec.)

RULE (primary, nothing fitted): F(d) = clip( VIX(d-1) / mean(VIX over the 14 trading days ending d-1), 0.75, 1.33 );  sigma'(t) = sigma(t) x F(d); everything else is the live rule exactly
(TWAP stop, band 1.0, 100% notional, 3% brake, IG 0.87bp spread on QQQ), the engine and the data of docs 288/296/nm_exit_fixes (QQQ 1-min 2016 - Nov 2026 -> 5-min).
Clip bounds were set before running from the spread of the ratio (about the 5th/95th percentile band); they are not tuned.
SENSITIVITY (reported, never selected): S1 unclipped; C1 CONTROL = inverse scaling sigma/F (if it is the vol information that matters, the inverse must be worse than the baseline).
UNSEEN MARKETS: SPY (spread 1.2bp), IWM (spread 2.0bp, assumed) with the same F (VIX is the S&P's gauge). Baselines there are weak/untested: only the CHANGE versus each market's own baseline is read.
PERIODS: TRAIN 2016-2021 (descriptive), TEST 2022 - Nov 2026 (verdict), halves 2016-20 / 2021-26, hold-out May 2024 on.

QUESTION 1 (did it make money): annual return, Sharpe, worst month, max drawdown, worst year, trades, per-trade bp - variant against baseline, every period.
QUESTION 2 (proven beyond luck/benchmark): paired daily difference (variant - baseline) t-stat; mechanism check; control.
PASS MARKS (all on QQQ unless stated):
  M1 money: variant annual > baseline in TEST AND in both halves AND variant TEST annual > 0.
  M2 risk: variant worst month no worse than baseline worst month by more than 0.5 percentage points; max DD no worse by more than 1 percentage point.
  M3 mechanism: baseline per-trade return in the HIGH ratio tercile (F raw top third of days) lower than in the LOW tercile, in TRAIN and in TEST.
  M4 control: inverse-scaled variant has lower annual return than the baseline over the full period.
  M5 confirm: on SPY or IWM the variant's Sharpe exceeds that market's baseline Sharpe over the full period.
  M6 paired t of daily (variant - baseline) over TEST reported; >= 1.0 counts as 'supported', < 1.0 'not supported'. Not a gate: with ~1,200 test days almost nothing reaches 2.
  ADOPT FOR DEMO if M1-M4 and one of M5/M6 hold. A miss on M1 in only one half stays IN TESTING and is refined; it is closed only if the variant LOSES money against the baseline in TEST.
CALIBRATION must print +13.2%/yr, Sharpe 1.65, max DD -8.4% for the baseline (QQQ). Output: runs/research/nm_vix_bands.csv; trade lists runs/research/nm_vix_bands_trades_<sym>_<variant>.csv (t0,t1,bp) for the event check."""
import sys, os, math, numpy as np, pandas as pd, warnings; warnings.filterwarnings("ignore")
root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path[:0] = [os.path.join(root, "src", "engine"), os.path.join(root, "src", "engine", "strategies")]
os.chdir(root)
from core import Engine, Instrument
from noise_momo import NoiseMomo, precompute
import retest_intraday as RI

def vix_ratio():
    v = pd.read_csv("data_macro/VIXCLS.csv"); v.columns = ["d", "v"]; v["d"] = pd.to_datetime(v.d); v["v"] = pd.to_numeric(v.v, errors="coerce")
    v = v.dropna().set_index("d").v
    R = v / v.rolling(14, min_periods=14).mean()          # ratio using data up to and including the observation date
    return R.shift(1)                                       # value used on day d = ratio at the previous observation (no look-ahead)

class NMVix(NoiseMomo):
    def __init__(self, P, Rsr, mode="clip", **kw):
        super().__init__(P, stop="vwap", sizing="base", brake=True, **kw); self.mode = mode; self.Rsr = Rsr
    def on_session_start(self, c):
        super().on_session_start(c)
        if not self.ok: return
        d = c.t.tz_convert("America/New_York").normalize().tz_localize(None)
        r = self.Rsr.get(d, np.nan)
        if not (r == r): r = 1.0                                  # no VIX history: leave the band alone
        f = {"clip": min(1.33, max(0.75, r)), "raw": r, "inv": 1.0 / min(1.33, max(0.75, r))}[self.mode]
        self.sig = self.sig * f

def stats(r, T):
    mo = r.groupby(r.index.to_period("M")).sum(); e = (1 + r).cumprod(); yr = r.groupby(r.index.year).sum()
    return dict(annual=r.mean() * 252, sharpe=(r.mean() / r.std() * math.sqrt(252)) if r.std() > 0 else 0, worst_month=mo.min(), maxdd=(e / e.cummax() - 1).min(),
                worst_year=yr.min(), trades=len(T), per_trade_bp=T.ret.mean() * 1e4 if len(T) else 0)

def run(sym, x5, P, Rsr, spread, modes):
    inst = Instrument(sym, "XNYS", spread_bp=spread); out = {}
    for mode in modes:
        strat = NoiseMomo(P, stop="vwap", sizing="base", brake=True) if mode == "base" else NMVix(P, Rsr, mode)
        R = Engine(x5, inst, strat, 100000, 4.0).run(); r = RI.daily_ret(R); T = R["trades"].copy()
        T["ret"] = T.pnl / (T.entry * T["size"]); T["t1"] = pd.to_datetime(T.exit_t); T["t"] = T.t1.dt.tz_convert(None)
        out[mode] = (r, T)
    return out

PER = {"FULL": ("2016-01-01", "2027-01-01"), "TRAIN 16-21": ("2016-01-01", "2022-01-01"), "TEST 22-26": ("2022-01-01", "2027-01-01"),
       "H1 16-20": ("2016-01-01", "2021-01-01"), "H2 21-26": ("2021-01-01", "2027-01-01"), "HOLDOUT 24-05+": ("2024-05-01", "2027-01-01")}

def main():
    Rsr = vix_ratio(); rows = []; tr_store = {}
    for sym, spread, modes in (("QQQ", 0.87, ["base", "clip", "raw", "inv"]), ("SPY", 1.2, ["base", "clip"]), ("IWM", 2.0, ["base", "clip"])):
        x = pd.read_csv(f"data_alpaca/{sym}_1m.csv.gz", index_col=0); x.index = pd.to_datetime(x.index, utc=True, format="ISO8601"); P = precompute(x)
        x5 = x.resample("5min", label="left", closed="left").agg({"open": "first", "high": "max", "low": "min", "close": "last"}).dropna().assign(vol=1.0)
        res = run(sym, x5, P, Rsr, spread, modes)
        rb, Tb = res["base"]; e = (1 + rb).cumprod(); yrs = (rb.index[-1] - rb.index[0]).days / 365.25
        print(f"{sym} CALIBRATION baseline: {e.iloc[-1]**(1/yrs)-1:+.1%}/yr (CAGR) daily-mean x252 {rb.mean()*252:+.1%} Sharpe {rb.mean()/rb.std()*math.sqrt(252):.2f} maxDD {(e/e.cummax()-1).min():.1%} trades {len(Tb)}"
              + ("  [target +13.2%, 1.65, -8.4%]" if sym == "QQQ" else ""), flush=True)
        for mode, (r, T) in res.items():
            t0 = pd.to_datetime(T.entry_t, utc=True) if "entry_t" in T else T.t1
            pd.DataFrame({"t0": t0.values, "t1": T.t1.values, "bp": (T.ret * 1e4).values}).to_csv(f"runs/research/nm_vix_bands_trades_{sym}_{mode}.csv", index=False)
            for pn, (a, b) in PER.items():
                rr = r[(r.index >= a) & (r.index < b)]; tt = T[(T.t >= a) & (T.t < b)]
                if len(rr) < 20: continue
                rows.append(dict(sym=sym, variant=mode, period=pn, days=len(rr), **{k: round(v, 4) for k, v in stats(rr, tt).items()}))
        # paired difference variant - baseline
        for mode in modes[1:]:
            d = (res[mode][0] - rb).dropna()
            for pn in ("FULL", "TEST 22-26", "H1 16-20", "H2 21-26"):
                a, b = PER[pn]; dd = d[(d.index >= a) & (d.index < b)]
                rows.append(dict(sym=sym, variant=mode + "-base", period=pn + " paired", days=len(dd), annual=round(dd.mean() * 252, 4), sharpe=round(dd.mean() / dd.std() * math.sqrt(len(dd)), 2)))
        if sym == "QQQ":
            # mechanism: baseline per-trade return by raw-ratio tercile
            Rr = Rsr.reindex(Tb.t.dt.normalize(), method=None).values if False else Rsr.reindex(Tb.t.dt.normalize()).values
            Tb = Tb.assign(R=Rr).dropna(subset=["R"]); q1, q2 = Tb.R.quantile([1/3, 2/3])
            for pn in ("FULL", "TRAIN 16-21", "TEST 22-26"):
                a, b = PER[pn]; g = Tb[(Tb.t >= a) & (Tb.t < b)]
                for lab, sel in (("LOW third (VIX below its 14d mean)", g.R <= q1), ("MIDDLE third", (g.R > q1) & (g.R <= q2)), ("HIGH third (VIX above its 14d mean)", g.R > q2)):
                    rows.append(dict(sym="QQQ", variant="base by ratio tercile", period=pn, days=int(sel.sum()), per_trade_bp=round(g[sel].ret.mean() * 1e4, 2), annual=np.nan, sharpe=np.nan, worst_month=lab))
            print(f"ratio terciles: low<= {q1:.3f}, high> {q2:.3f}; share of days clipped: {(Rsr.reindex(Tb.t.dt.normalize()).values<0.75).mean():.2%} / {(Rsr.reindex(Tb.t.dt.normalize()).values>1.33).mean():.2%}")
    O = pd.DataFrame(rows); pd.set_option("display.width", 250, "display.max_rows", 500); print(O.to_string(index=False)); O.to_csv("runs/research/nm_vix_bands.csv", index=False)

if __name__ == "__main__": main()
