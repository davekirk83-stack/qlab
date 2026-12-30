"""What each setting does at today's pot (401.99) and prices (28 Dec 2026 closes): stake, stop risk and notional per book and market,
using the runner's own rules (size_for / fit / IBS exception), minimum stake 0.01."""
import sys, math, pandas as pd, numpy as np
sys.dont_write_bytecode = True
POT = 401.99; LOC = {"US500": "SPX", "NQ": "NDX", "WALLST": "DJI", "GOLD": "GOLD", "DAX": "DAX", "FTSE": "FTSE"}
def atr(n):
    d = pd.read_csv(f"/home/claude/qlab/data_daily/{LOC[n]}.csv", index_col=0); tr = np.maximum(d.high - d.low, np.maximum((d.high - d.close.shift()).abs(), (d.low - d.close.shift()).abs()))
    return float(tr.rolling(20).mean().iloc[-1]), float(d.close.iloc[-1])
def fit(risk, cap, stop, a, mn=0.01):
    want = risk * POT / stop; sz = max(mn, math.floor(want * 100) / 100)
    if sz <= want * 1.0001: return sz, stop, ""
    st2 = round(min(stop, 2 * a), 1)
    if mn * st2 <= cap * POT: return mn, st2, "min lot, 2 ATR stop"
    return None, st2, "REFUSED (min lot over the limit)"
print(f"pot {POT}; one row per market; cells = stake/pt, pounds lost at the stop (% of pot), position as a multiple of the pot")
for mult, nm in ((3, "RSI4 / RSI4L (3 ATR stop)"), (5, "TOM / SANTA / IBS-US500 (5 ATR stop)")):
    print("\n" + nm)
    for n in LOC:
        a, px = atr(n); row = f"  {n:7s} price {px:8.0f} ATR {a:6.0f}: "
        for risk in (0.02, 0.025, 0.03, 0.04):
            sz, st, note = fit(risk, risk, mult * a, a)
            row += f"| {100*risk:.1f}%: " + (f"{sz:.2f}/pt, {sz*st:5.1f} ({100*sz*st/POT:.1f}%), {sz*px/POT:.2f}x {note}" if sz else f"{note} ({0.01*st:.1f} = {100*0.01*st/POT:.1f}%)")
        print(row)
a, px = atr("NQ"); print(f"\nIBS US Tech 100 (exception, one lot whatever the setting): 0.01/pt, 5 ATR stop {5*a:.0f} pts = {0.05*a:.1f} pounds ({100*0.05*a/POT:.1f}% of pot), {0.01*px/POT:.2f}x; NOT counted in the index risk cap")
for risk, cap in ((0.02, 0.08), (0.03, 0.12), (0.04, 0.16)): print(f"index risk cap {cap:.0%} = {cap*POT:.0f} pounds on the five indices at once; plus gold (RSI4, RSI4L, TOM: {risk:.0%} each, not capped), plus the IBS exception lot ({0.05*a:.0f}) -> possible loss with every stop hit about {cap*POT + 3*risk*POT + 0.05*a:.0f} pounds = {100*(cap*POT + 3*risk*POT + 0.05*a)/POT:.0f}% of the pot (room to the floor 102.84 = 25.6%)")
