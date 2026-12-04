"""Doc 322 (4 Dec 2026): NM RUNNER. Pre-registered BEFORE the first run (rules, costs, pass marks below; committed first).
MECHANISM / SOURCE: doc 321 (Hyperliquid leaderboard): the top index traders make their money in a handful of multi-day holds; our intraday books are flat by
the close and cap every winner at hours. Doc 296 tested only a one-night carry (+1.3pp/yr). Question: when noise momentum (NM, US Tech 100, as the IG runner trades
it) ends the day in the market at the 15:50+ close, does keeping that position on with a trailing stop for several days add money beyond the one-night carry and
beyond the plain drift of QQQ?
RULES: qualifying day = an NM trade (engine trade list, 5-min, TWAP, VWAP-band stop, 100% notional, 3% brake) whose exit is >= 15:50 NY. Position = the NM side
(long only, or both sides for R3), 1x notional, opened at that day's close. On each later daily close j (<= maxd days): update best close; trail = best -/+ k x ATR14
(daily true range, mean of 14 days ending the entry day, fixed at entry). If close_j breaches the trail -> exit at the NEXT day's OPEN (conservative). If j = maxd -> exit at close_j.
A new qualifying close while a runner is open is ignored (no stacking of runners). Increments are added to the NM daily returns on the date earned.
COSTS: no extra spread (the exit spread NM would have paid at 16:00 is paid on the eventual exit instead; checker-accepted treatment in doc 296); funding 1.9bp per CALENDAR night held
(weekend = 3 nights, more conservative than doc 296 which charged one night). Gap risk overnight is un-stopped.
VARIANTS (3 new + baseline): R0 carry-1 (maxd 1, no trail, long, = doc 296 with calendar-day funding; baseline, not a new variant); R1 long k=1.5 maxd=5; R2 long k=3.0 maxd=10; R3 both sides k=1.5 maxd=5.
SPLIT: train 2016-2022 picks the variant (highest train per-trade excess t among R1-R3); verdict on test 2023-01-01..Nov 2026 ONLY.
DRIFT CONTROL: excess per trade = trade net return - nights_held_calendar-adjusted... computed as (days held) x (mean QQQ close-to-close daily return over the same period), so a long bias alone cannot pass.
PASS MARKS (all required, test period): P1 per-trade excess mean > 0 and t >= 2.0; P2 book(NM + runner) beats book(NM + R0) by >= 0.8pp/yr with Sharpe >= and max DD no worse than -12%;
P3 gates.evaluate on the full-period book passes with n_variants = 6 (3 new + the 3 of doc 296); P4 >= 60% of test calendar years positive for the increment.
Register: idea 'NM runner'."""
import sys, os, pandas as pd, numpy as np, warnings, math; warnings.filterwarnings("ignore")
here = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [here, os.path.join(here, "strategies")]
from core import Engine, Instrument; from noise_momo import NoiseMomo, precompute; import gates, register, retest_intraday as RI
FUND = 1.9e-4; SPLIT = pd.Timestamp("2023-01-01")
x = pd.read_csv("data_alpaca/QQQ_1m.csv.gz", index_col=0); x.index = pd.to_datetime(x.index, utc=True, format="ISO8601"); P = precompute(x)
x5 = x.resample("5min", label="left", closed="left").agg({"open": "first", "high": "max", "low": "min", "close": "last"}).dropna().assign(vol=1.0)
R = Engine(x5, Instrument("QQQ", "XNYS", spread_bp=0.87), NoiseMomo(P, stop="vwap", sizing="base", brake=True), 100000, 4.0).run()
T = R["trades"]; r = RI.daily_ret(R)
D = pd.read_csv("data_alpaca/QQQ_1day.csv.gz", index_col=0); D.index = pd.to_datetime(D.index, utc=True, format="ISO8601").tz_convert("America/New_York").normalize().tz_localize(None)
cc = D.close.pct_change(); drift_by_period = lambda a, b: cc[(cc.index >= a) & (cc.index < b)].mean()
tr = (pd.concat([D.high - D.low, (D.high - D.close.shift()).abs(), (D.low - D.close.shift()).abs()], axis=1).max(axis=1)); atr = tr.rolling(14).mean()
tx = pd.to_datetime(T["exit_t"]).dt.tz_convert("America/New_York")
eod = T[(tx.dt.hour * 60 + tx.dt.minute >= 15 * 60 + 50)].copy(); eod["day"] = pd.to_datetime(eod["exit_t"]).dt.tz_convert("America/New_York").dt.normalize().dt.tz_localize(None)
def run_variant(name, sides, k, maxd):
    inc = pd.Series(0.0, index=r.index); trades = []; busy_until = -1; idx = D.index
    for _, t in eod.sort_values("day").iterrows():
        d = t["day"]; s = int(np.sign(t["side"]))
        if d not in idx or s not in sides: continue
        i = idx.get_loc(d)
        if i <= busy_until or i + 1 >= len(idx) or np.isnan(atr.iloc[i]): continue
        best = D.close.iloc[i]; a = atr.iloc[i]; ret = 0.0; held = 0; exit_i = None
        for j in range(i + 1, min(i + maxd, len(idx) - 1) + 1):
            nights = (idx[j] - idx[j - 1]).days; prev = D.close.iloc[j - 1]
            # earn close_{j-1} -> close_j
            e = s * (D.close.iloc[j] / prev - 1) - FUND * nights
            inc.loc[idx[j]] += e; ret += e; held += nights
            best = max(best, D.close.iloc[j]) if s > 0 else min(best, D.close.iloc[j])
            breach = (D.close.iloc[j] < best - k * a) if s > 0 else (D.close.iloc[j] > best + k * a)
            exit_i = j
            if breach and j < len(idx) - 1:                              # exit at next open: overnight close_j -> open_{j+1}
                nights = (idx[j + 1] - idx[j]).days; e2 = s * (D.open.iloc[j + 1] / D.close.iloc[j] - 1) - FUND * nights
                inc.loc[idx[j + 1]] += e2; ret += e2; held += nights; exit_i = j + 1; break
            if j == i + maxd: break
        busy_until = exit_i if exit_i is not None else i
        trades.append(dict(day=d, side=s, ret=ret, days=held))
    return inc, pd.DataFrame(trades)
V = {"R0 carry-1": ((1,), 0.0, 1), "R1 long k1.5 max5": ((1,), 1.5, 5), "R2 long k3 max10": ((1,), 3.0, 10), "R3 both k1.5 max5": ((1, -1), 1.5, 5)}
def tstat(x): x = pd.Series(x).dropna(); return float(x.mean() / x.std() * math.sqrt(len(x))) if len(x) > 2 and x.std() > 0 else 0.0
res = {}; rows = []
for nm, (sides, k, md) in V.items():
    if md == 1:  # carry-1 has no trail: exits at next close
        k = 1e9
    inc, tt = run_variant(nm, sides, k, md); res[nm] = (inc, tt)
    for per, (a, b) in (("train", ("2016-01-01", SPLIT)), ("test", (SPLIT, "2027-01-01"))):
        z = tt[(tt.day >= a) & (tt.day < b)]; dr = drift_by_period(a, b)
        z = z.assign(excess=z.ret - z.days / 1.0 * dr * (252 / 365.25))   # drift per calendar day = daily mean x 252/365.25
        rows.append(dict(variant=nm, period=per, n=len(z), mean_bp=round(z.ret.mean() * 1e4, 1), excess_bp=round(z.excess.mean() * 1e4, 1), t_excess=round(tstat(z.excess), 2), avg_days=round(z.days.mean(), 1) if len(z) else 0))
O = pd.DataFrame(rows); pd.set_option("display.width", 250); print(O.to_string(index=False)); O.to_csv("runs/research/nm_runner_pertrade.csv", index=False)
tr_t = {n: O[(O.variant == n) & (O.period == "train")].t_excess.iloc[0] for n in V if n != "R0 carry-1"}; pick = max(tr_t, key=tr_t.get); print("train pick:", pick, tr_t)
def book(n): return r + res[n][0]
def stats(b, lab):
    b = b[b.index >= "2016-01-01"]; eq = (1 + b).cumprod(); yrs = (b.index[-1] - b.index[0]).days / 365.25
    return dict(book=lab, annual=round(eq.iloc[-1] ** (1 / yrs) - 1, 4), sharpe=round(b.mean() / b.std() * math.sqrt(252), 2), maxdd=round((eq / eq.cummax() - 1).min(), 3))
for lab, b in (("NM alone", r), ("NM + R0 carry-1", book("R0 carry-1")), (f"NM + {pick}", book(pick))):
    for per, m in (("test", b.index >= SPLIT), ("all", b.index >= "2016-01-01")): 
        s = stats(b[m], lab); s["period"] = per; print(s)
pt = res[pick][1]; ptest = pt[pt.day >= SPLIT]; ex = O[(O.variant == pick) & (O.period == "test")].iloc[0]
test_inc = res[pick][0][res[pick][0].index >= SPLIT]; yrs_pos = (test_inc.groupby(test_inc.index.year).sum() > 0).mean()
b_p, b_0 = book(pick), book("R0 carry-1"); sp, s0 = stats(b_p[b_p.index >= SPLIT], "p"), stats(b_0[b_0.index >= SPLIT], "0")
g = gates.evaluate(b_p, len(pt) + len(T), 6)
P1 = ex.excess_bp > 0 and ex.t_excess >= 2.0; P2 = (sp["annual"] - s0["annual"] >= 0.008) and sp["sharpe"] >= s0["sharpe"] and sp["maxdd"] >= -0.12; P3 = g["passed"]; P4 = yrs_pos >= 0.6
print(dict(pick=pick, P1=P1, P2=P2, P3=P3, P4=P4, test_annual_gain=round(sp["annual"] - s0["annual"], 4), test_years_pos=round(float(yrs_pos), 2), gates=g))
verdict = "PASS" if (P1 and P2 and P3 and P4) else "FAIL"; print("VERDICT", verdict)
for n in V:
    ex_ = O[(O.variant == n) & (O.period == "test")].iloc[0]
    register.log(idea="NM runner", variant=n, market="US Tech 100", data="Alpaca SIP 1m->5m + 1Day", period="2016-2026 (test 2023-26)", costs="IG 0.87bp + 1.9bp/calendar night", trades=int(ex_.n), annual=float(ex_.mean_bp) / 1e4, t_month=float(ex_.t_excess), verdict=(verdict if n == pick else ("BASELINE" if n.startswith("R0") else "NOT-PICKED")), reason=f"test per-trade excess {ex_.excess_bp}bp t {ex_.t_excess}", doc="322", script="src/engine/nm_runner.py")
pd.DataFrame({n: res[n][0] for n in V}).to_csv("runs/research/nm_runner_increments.csv"); res[pick][1].to_csv("runs/research/nm_runner_trades.csv", index=False)
