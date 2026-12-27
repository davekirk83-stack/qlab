"""Doc 479 (27 Dec 2026) - commodities and non-US indices: the rules that fit them, not the US dip rule.  FIXED BEFORE THE RUN.
DK 26 Dec 23:27, after the dip rules failed on commodities, Europe and Asia: "I feel like you can work on these and get them into profit".
Published work (Fuertes, Miffre and Rallis 2010; Moskowitz, Ooi and Pedersen 2012; Chaves and Viswanathan 2016): on commodity FUTURES what pays is momentum and
the term structure (carry); short-term buying of dips does not. Time-series momentum was strong before 2009 and weaker after.
PART A - COMMODITIES, on the commodity ETFs in data_commod (their returns include the cost of rolling futures, which a front-month price series hides).
 Monthly decision on the last trading day, held for the next month:
  M1 trend, long or short:  long if the ETF's 12-month return is above zero, else short
  M2 trend, long or flat
  M3 carry, long or short:  roll yield = ETF 12-month return minus the front-month futures 12-month return; long if above zero (backwardation), else short
  M4 both agree:            long if trend and carry both say long, short if both say short, else flat
  M5 trend, vol-scaled:     as M1 with stake = 15% / trailing 60-day annualised volatility, capped at 2 (so wild markets get a smaller stake)
 Pairs for carry: USO/WTI BNO/BRENT UNG/NATGAS UGA/GASOLINE GLD/GOLD SLV/SILVER PPLT/PLATINUM PALL/PALLADIUM CPER/COPPER CORN/CORN WEAT/WHEAT SOYB/SOYBEANS CANE/SUGAR.
 COST: 0.10% each time the position changes side or opens/closes, and 3% a year on the stake while in the market, long or short (IG's charge on undated commodity bets).
 Halves: start-2016 and 2017-2026. Each market equal weight; the PORTFOLIO is the average of the markets' monthly returns.
 PASS (candidate for a demo book): portfolio net return positive in both halves with t of at least 2.0 over the whole period.
PART B - NON-US INDICES (CAC, STOXX50, AEX, IBEX, SMI, DAX, FTSE, N225, HSI, KOSPI, TSX; ASX left out, its prices are not real): IBS with what improved it on the US markets:
  I0 base (bottom 20% of range); I1 bottom 10%; I7 only below the 200-day; HV only in high volatility (doc 478); I1+HV both.
 Cost 0.04% + 0.025% a night. PASS: pooled net a trade positive in 2010-18 and 2019-26, t at least 2.0, and positive on at least two-thirds of the markets.
Seven rules tried in A and four in B."""
import numpy as np, pandas as pd
out = []
def P(*a):
    s = " ".join(str(x) for x in a); print(s); out.append(s)
def etf(n):
    d = pd.read_csv(f"data_commod/ETF_{n}.csv", index_col=0, parse_dates=True); return d["Adj Close"].dropna()
def fut(n):
    d = pd.read_csv(f"data_commod/{n}.csv", index_col=0); d.index = pd.to_datetime(d.index, utc=True).tz_convert(None).normalize(); d.columns = [c.lower() for c in d.columns]; return d.close[~d.index.duplicated()].dropna()
PAIRS = {"USO": "WTI", "BNO": "BRENT", "UNG": "NATGAS", "UGA": "GASOLINE", "GLD": "GOLD", "SLV": "SILVER", "PPLT": "PLATINUM", "PALL": "PALLADIUM", "CPER": "COPPER", "CORN": "CORN", "WEAT": "WHEAT", "SOYB": "SOYBEANS", "CANE": "SUGAR"}
R = {k: {} for k in ("M1", "M2", "M3", "M4", "M5")}; HOLD = {}
for e, f_ in PAIRS.items():
    c = etf(e); m = c.resample("ME").last(); r = m.pct_change(); mom = m / m.shift(12) - 1
    fm = fut(f_).resample("ME").last().reindex(m.index); carry = mom - (fm / fm.shift(12) - 1)
    vol = (c.pct_change().rolling(60).std() * np.sqrt(252)).resample("ME").last().reindex(m.index)
    pos = {"M1": np.sign(mom), "M2": (mom > 0).astype(float).where(mom.notna()), "M3": np.sign(carry), "M4": ((mom > 0) & (carry > 0)).astype(float) - ((mom < 0) & (carry < 0)).astype(float)}
    pos["M4"] = pos["M4"].where(mom.notna() & carry.notna()); pos["M5"] = (np.sign(mom) * (0.15 / vol).clip(upper=2))
    for k, p in pos.items():
        p = p.shift(1); net = p * r - 0.001 * (p - p.shift(1)).abs().fillna(0) - 0.03 / 12 * p.abs(); R[k][e] = net.dropna()
    HOLD[e] = r
NAMES = {"M1": "trend long/short", "M2": "trend long/flat", "M3": "carry long/short", "M4": "trend and carry agree", "M5": "trend long/short, vol-scaled"}
P("===== PART A: commodities (13 ETFs), monthly, net of 0.10% a switch and 3% a year =====")
P("rule                           portfolio % a year   t    | to 2016   2017-26 | worst year | worst fall | markets up | months in market")
H = pd.DataFrame(HOLD).mean(axis=1).dropna(); P(f"{'(buy and hold, no costs)':30s} {100 * 12 * H.mean():+6.1f}                    | {100 * 12 * H[:'2016'].mean():+6.1f}   {100 * 12 * H['2017':].mean():+6.1f}")
passA = []
for k in R:
    X = pd.DataFrame(R[k]); pf = X.mean(axis=1).dropna(); pf = pf[pf.index >= "2008-01-01"]; t = pf.mean() / pf.std() * np.sqrt(len(pf)); a, z = pf[:"2016"], pf["2017":]
    eq = (1 + pf).cumprod(); y = pf.groupby(pf.index.year).sum(); ok = a.mean() > 0 and z.mean() > 0 and t >= 2.0
    P(f"{k} {NAMES[k]:27s} {100 * 12 * pf.mean():+6.1f}          {t:+5.1f}  | {100 * 12 * a.mean():+6.1f}   {100 * 12 * z.mean():+6.1f} | {100 * y.min():+6.1f} ({int(y.idxmin())}) | {100 * (eq / eq.cummax() - 1).min():+6.1f}% | {int((X.sum() > 0).sum())} of {X.shape[1]} | {100 * (X != 0).sum().sum() / X.notna().sum().sum():.0f}% | {'PASS' if ok else '-'}")
    if ok: passA.append(k)
    if k in ("M1", "M3", "M4"): P("      by market, % a year: " + ", ".join(f"{e} {100 * 12 * X[e].dropna().mean():+.0f}" for e in X.columns))
P("PART A passed: " + (", ".join(f"{k} {NAMES[k]}" for k in passA) or "none"))
# ---------------- PART B
src = open("src/research/russell_improve.py").read(); exec(src[src.index("import glob"):src.index("D = {m: prep")])
P("\n===== PART B: IBS on eleven non-US indices, net % a trade =====")
MK = ["CAC", "STOXX50", "AEX", "IBEX", "SMI", "DAX", "FTSE", "N225", "HSI", "KOSPI", "TSX"]; passB = []
def tagged(m):
    d = prep(raw(m)[lambda x: x.index >= "2008-06-01"]); st = d.atr / d.close; hi = st > st.rolling(252).median().shift(1); res = {}
    for v in ("I0", "I1", "I7"):
        T = run(d, "IBS", v); T = T[(T.leg == 0) & (T.t >= "2010-01-01")].copy(); T["hi"] = hi.reindex(pd.DatetimeIndex(T.t)).values; T["m"] = m; res[v] = T
    res["HV"] = res["I0"][res["I0"].hi == True]; res["I1+HV"] = res["I1"][res["I1"].hi == True]; return res
ALLB = [tagged(m) for m in MK]; NB = {"I0": "base, bottom 20%", "I1": "bottom 10%", "I7": "below the 200-day", "HV": "high volatility only", "I1+HV": "bottom 10% in high volatility"}
P("rule                              n    net    t   | 2010-18 n net | 2019-26 n net | a year (sum %, all markets) | markets positive | verdict")
for v in ("I0", "I1", "I7", "HV", "I1+HV"):
    X = pd.concat([r[v] for r in ALLB]); a = X[X.t < "2019-01-01"]; z = X[X.t >= "2019-01-01"]; t = X.net.mean() / X.net.std() * np.sqrt(len(X)); up = int((X.groupby("m").net.sum() > 0).sum())
    ok = v != "I0" and a.net.mean() > 0 and z.net.mean() > 0 and t >= 2.0 and up >= 8
    P(f"{v:6s}{NB[v]:28s} {len(X):5d} {X.net.mean():+.3f} {t:+5.1f} | {len(a):5d} {a.net.mean():+.3f} | {len(z):5d} {z.net.mean():+.3f} | {X.net.sum() / 17:+7.1f} | {up} of 11 | {'PASS' if ok else '-'}")
    if v in ("I7", "I1+HV", "HV"): P("        by market: " + ", ".join(f"{m} {g.net.mean():+.2f} ({len(g)})" for m, g in X.groupby("m")))
    if ok: passB.append(v)
P("PART B passed: " + (", ".join(passB) or "none"))
open("runs/research/commod_trend_carry.txt", "w").write("\n".join(out) + "\n")
