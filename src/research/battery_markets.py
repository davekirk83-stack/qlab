"""Doc 500 part 2 - the same 19 setups and the same round-2 refinements OUTSIDE crypto (DK 28 Dec 22:13 Barbados: "Presumably those techniques would also
apply outside of crypto"). RULES FIXED BEFORE THE RUN. Nothing was tuned on these markets, so every number here is out of sample for the rules.
MARKETS (Dukascopy 1-minute, 2020 - Nov 2026, made into 15-minute bars; Sunday-evening bars dropped so a day is a full Mon-Fri UTC day):
  indices  US Tech 100, US 500, Wall Street, Russell 2000, Germany 40, FTSE 100     metals/oil  gold, silver, US crude, Brent     FX  EURUSD GBPUSD USDJPY AUDUSD
SCALING: the cards' percentage thresholds were written for crypto (about 4% average daily range). Each market's log prices are stretched by
  s = 4% / its own median daily range, the signals are found on the stretched series, and each trade is converted back to the real price before R is computed.
COSTS as dealt at IG, each side: indices 0.01%, gold 0.01%, silver and oil 0.03%, FX 0.005%; plus 0.02% of the position per calendar day held (financing).
BASE, REFINEMENTS, CONTROL: exactly as src/research/battery_improve2.py (round number 02 left out: its levels mean nothing on a stretched price).
Shown for every setup: pooled 2020-23 | pooled 2024-26 | indices | metals and oil | FX. A setup TRAVELS if the base or a refinement is positive in both
periods and in at least two of the three groups AND beats the control of its direction in both periods. 55 looks: three or four will pass by luck."""
import warnings; warnings.filterwarnings("ignore")
import glob, sys, numpy as np, pandas as pd
G = dict(indices=("USATECHIDXUSD", "USA500IDXUSD", "USA30IDXUSD", "USSC2000IDXUSD", "DEUIDXEUR", "GBRIDXGBP"), metals_oil=("XAUUSD", "XAGUSD", "LIGHTCMDUSD", "BRENTCMDUSD"), fx=("EURUSD", "GBPUSD", "USDJPY", "AUDUSD"))
RAW = {**{m: 0.0001 for m in G["indices"]}, "XAUUSD": 0.0001, "XAGUSD": 0.0003, "LIGHTCMDUSD": 0.0003, "BRENTCMDUSD": 0.0003, **{m: 0.00005 for m in G["fx"]}}; RAWFIN = 0.00018; FXFIN = 0.00005;   # fix after run 1: FX was charged the index financing rate (0.02% a day); IG FX overnight is about a quarter of that
SC = {}; COSTS = {}
def LOAD(sym):
    fs = sorted(glob.glob(f"data_dukas/{sym}_*1m.csv.gz")); d = pd.concat([pd.read_csv(f, index_col=0, parse_dates=True) for f in fs]); d = d[~d.index.duplicated()].sort_index(); d = d[(d.index >= "2020-01-01") & (d.index.dayofweek < 5)]
    d = d.resample("15min").agg({"open": "first", "high": "max", "low": "min", "close": "last", "vol": "sum"}).dropna(); d.index = d.index.tz_localize("UTC")
    dl = d.resample("1D").agg({"high": "max", "low": "min", "close": "last"}).dropna(); s = 0.04 / float(((dl.high - dl.low) / dl.close).median()); SC[sym] = s; COSTS[sym] = s * RAW[sym]; p0 = d.close.iloc[0]
    for c in ("open", "high", "low", "close"): d[c] = 100 * np.exp(s * np.log(d[c] / p0))
    return d
src = open("src/research/battery_improve2.py").read(); head = src.split('print("building 10 coins')[0]
a = "d = load(sym)"; assert a in head; head = head.replace(a, "d = LOAD(sym)")
a = 'wide, False, 1)'; assert a in head; head = head.replace(a, 'wide, False, 1, COSTS[sym])')
a = "out[nm] = dict(K=K, KX=KX,"; assert a in head
head = head.replace(a, 'q = np.abs(e - wide) / e; ratio = np.maximum(1 + SD * (R + 2 * COSTS[sym] / q) * q, 1e-6); s_ = SC[sym]; rq = np.abs(1 - (wide / e) ** (1 / s_)); R = (SD * (ratio ** (1 / s_) - 1) - 2 * RAW[sym] - (FXFIN if sym in G["fx"] else RAWFIN) * ((tt[KX] - tt[KE]) / np.timedelta64(1, "D"))) / rq; ' + a)
head = head.replace('.split("COINS = (")[0])', '.split("COINS = (")[0].replace("b - a < 90", "b - a < 40"))').replace("if b - a < 90: continue", "if b - a < 40: continue")   # fix after run 1: index days have fewer than 90 bars, so the day-based setups had no index trades
exec(head)
exec(("@njit\ndef sim_all" + open("src/research/battery_improve.py").read().split("def sim_all")[1].split("MAIN = (")[0]).replace("@njit(cache=True)", "@njit").replace("maker, mode):", "maker, mode, CST):", 1))
ALL = sum(G.values(), ()); D = {}; ORVD = {}
for c in ALL:
    D[c], ORVD[c] = build(c); print(f"  built {c}: stretch {SC[c]:.1f}x, cost a side after stretch {COSTS[c] * 100:.3f}%", flush=True)
for c in D:
    for x in D[c].values(): x["F"]["top3"] = np.ones(len(x["K"]), bool)
exec("SPEC = [" + src.split("SPEC = [")[1].split('print("\\ncolumns')[0])
SPEC = [(n, [r for r in refs if "top 3" not in r[0]]) for n, refs in SPEC if not n.startswith("02")]
def tr(coins, nm, fn=None):
    Rs, ts = [], []
    for c in coins:
        x = D[c].get(nm)
        if x is None: continue
        ok = x["base"].copy()
        if fn is not None: ok &= fn(x["F"], x["SD"])
        kp = greedy(x["K"], x["KX"], ok); Rs.append(x["R"][kp]); ts.append(x["t"][kp])
    return (np.concatenate(Rs), np.concatenate(ts)) if Rs else (np.array([]), np.array([], "datetime64[ns]"))
def five(nm, fn=None):
    R, t = tr(ALL, nm, fn); return [R[t < mid], R[t >= mid]] + [tr(G[g], nm, fn)[0] for g in G]
def show(x): return " | ".join(f"{len(r):5d} {r.mean():+.2f}R" if len(r) else "    0   n/a" for r in x)
print("\ncolumns: all 14 markets 2020-23 | 2024-26 | indices | metals and oil | FX   (trades, net R a trade after spread and financing)")
CL = five("control long"); CS = five("control short"); print(f"{'CONTROL random long, same trend state':46s} {show(CL)}"); print(f"{'CONTROL random short, same trend state':46s} {show(CS)}"); wins = []
def judge(nm, lab_, r, short):
    ctl = CS if short else CL; ok = min(len(r[0]), len(r[1])) >= 40 and r[0].mean() > max(0, ctl[0].mean()) and r[1].mean() > max(0, ctl[1].mean()) and sum(len(x) >= 20 and x.mean() > 0 for x in r[2:]) >= 2
    if ok: wins.append((nm, lab_, r))
    return "<== TRAVELS" if ok else ""
for nm, refs in SPEC:
    short = any(w in nm for w in ("short", "head", "failed breakout", "support turns")); b = five(nm); print(f"\n{nm}\n  {'BASE':44s} {show(b)} {judge(nm, 'base', b, short)}")
    for lab_, alt, fn in refs:
        r = five(alt or nm, fn); print(f"  {lab_:44s} {show(r)} {judge(nm, lab_, r, short and 'LONG' not in lab_)}")
print("\nTRAVELS:"); [print(f"  {n} / {l}: {len(r[0]) + len(r[1])} trades, {np.concatenate(r[:2]).mean():+.2f}R; 2024-26 {r[1].mean():+.2f}R; win {(np.concatenate(r[:2]) > 0).mean():.0%}") for n, l, r in wins]
print("\nBY MARKET, base of the setups that travel (net R a trade, trades):")
for n in sorted({w[0] for w in wins}): print(f"  {n}: " + ", ".join(f"{c[:8]} {tr((c,), n)[0].mean():+.2f} ({len(tr((c,), n)[0])})" for c in ALL))
