"""Doc 372 — VOLATILITY-TARGETING FUND FLOWS (new idea, 11 Dec 2026). RULES AND PASS MARKS FIXED BEFORE THE RUN.
WHO IS FORCED: volatility-target / risk-parity / vol-control funds hold equity exposure = target vol / trailing realised vol (published: Moreira & Muir 2017; Chen, Kelly et al. 2019;
bank desk estimates of $ hundreds of billions). They must RE-LEVER EVERY TIME TRAILING VOL MOVES: vol up -> sell in proportion, vol down -> buy. The trade is dated (the next session after the vol
reading), mechanical and price-insensitive. So the size of the day's re-leverage is KNOWN in advance from public prices. Prediction: next-session return is above normal after big predicted BUY
flows and below normal after big predicted SELL flows (pressure, may reverse later). Not in any earlier doc (193 dealer gamma/vanna, 366 leveraged-ETF close flows, 342 VIX curve are different).
ACCOUNT: IG spread bets on the cash indices, one night (close -> next close). Daily books.
DEFINITIONS (nothing tuned):
 r_t = log close-to-close return of the cash index (data_daily/<M>.csv). sig_t = sqrt(252) * std(r over the last 21 days incl. t). w_t = min(2.0, 0.10 / sig_t). F_t = w_t - w_{t-1}.
 Quantiles of F: EXPANDING, from days < t only (>= 500 days of history before use). BUY signal: F_t >= 80th percentile. SELL signal: F_t <= 20th percentile.
 Trade: at close t, enter; exit close t+1 (next trading day in the file). BUY leg = long (direction of the flow). SELL leg = short (direction of the flow). Both registered with the flow direction.
 (The FADE of the SELL leg, i.e. long after predicted selling, is reported as a post-hoc hypothesis only: known vol-spike bounces make it a separate question.)
COSTS (assumed, not checked vs IG feed): 1.5bp round trip; longs pay financing 7%/365 per calendar night held (Fri-Mon = 3); shorts pay no financing and receive none (conservative simplification).
SPLITS: TRAIN 2000-01-01..2012-12-31 (shown), TEST 2013-01-01..2026-12-03 (verdict), TEST halves 2013-19 / 2020-26. PRIMARY MARKET: SPX (US 500).
CONFIRMATION (never looked at, parameters frozen): NDX, DJI, RUT, DAX, FTSE, CAC, N225 over the whole period 2000-2026 (each with its own vol).
BENCHMARK TILT CONTROL: unconditional next-night long on the same market/period with the same costs. The BUY leg must beat it, not just be positive.
SENSITIVITY (reported, not part of the verdict): vol window 63 days; hold 3 days.
PASS MARKS:
 M1 MONEY: BUY leg net mean > 0 on TEST and in both TEST halves (SELL leg judged the same way, separately).
 M2 SPECIFIC: BUY leg TEST net mean exceeds the unconditional long net mean by >= 2bp a trade, AND TRAIN BUY leg exceeds TRAIN unconditional.
 M3 CONFIRM: BUY leg beats unconditional (same market, same period) on >= 5 of the 7 confirmation markets.
 M4 PROOF (reported only): per-trade t >= 2 on TEST.
 Verdict: M1+M2+M3 -> demo candidate; M1 only (or M1+M2) -> IN TESTING; M1 fails -> closed for that leg.
Also written: trade lists to runs/research/volcontrol372/ for the event check (src/research/event_check_trades.py) and the checker."""
import os, sys, numpy as np, pandas as pd
os.chdir(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
OUT = "runs/research/volcontrol372"; os.makedirs(OUT, exist_ok=True)
COST = 0.00015; FIN = 0.07 / 365
def load(m):
    x = pd.read_csv(f"data_daily/{m}.csv", index_col=0); x.index = pd.to_datetime(x.index, utc=True).tz_localize(None).normalize()
    c = x["close"]; c = c[~c.index.duplicated(keep="last")].dropna(); return c[c.index <= "2026-12-03"]
def build(c, win=21, hold=1, sigstar=0.10, lmax=2.0):
    r = np.log(c).diff(); sig = r.rolling(win).std() * np.sqrt(252); w = np.minimum(lmax, sigstar / sig); F = w.diff()
    q80 = F.expanding(min_periods=500).quantile(0.8).shift(1); q20 = F.expanding(min_periods=500).quantile(0.2).shift(1)
    d = pd.DataFrame({"c": c, "F": F, "q80": q80, "q20": q20}); d["exit"] = d.c.shift(-hold); d["d1"] = pd.Series(d.index, index=d.index).shift(-hold)
    d["gross"] = np.log(d["exit"] / d.c); d["nights"] = (d.d1 - pd.Series(d.index, index=d.index)).dt.days
    d["buy"] = d.F >= d.q80; d["sell"] = d.F <= d.q20; d = d.dropna(subset=["gross", "q80", "F"]); return d
def net(d, side):
    g = d.gross if side == "long" else -d.gross; fin = FIN * d.nights if side == "long" else 0.0
    return (g - COST - fin) * 1e4
def tstat(x): return x.mean() / (x.std(ddof=1) / np.sqrt(len(x))) if len(x) > 2 else np.nan
def seg(d, lo, hi): return d[(d.index >= lo) & (d.index <= hi)]
def line(label, x, base=None):
    s = f"{label:34s} n {len(x):5d} net {x.mean():+7.2f}bp t {tstat(x):+5.2f} hit {np.mean(x>0)*100:3.0f}% worst {x.min():+8.1f}"
    if base is not None: s += f" | vs unconditional long {base.mean():+6.2f}: {x.mean()-base.mean():+6.2f}"
    print(s)
def study(m, lo, hi, tag):
    c = load(m); d = seg(build(c), lo, hi); allL = net(d, "long"); b = net(d[d.buy], "long"); s = net(d[d.sell], "short"); sf = net(d[d.sell], "long")
    print(f"--- {m} {tag}"); line("unconditional long", allL); line("BUY leg (long)", b, allL); line("SELL leg (short)", s); line("SELL fade (long) [post-hoc]", sf, allL); return d, allL, b, s
if __name__ == "__main__":
    print("== PRIMARY SPX ==");
    for lo, hi, tag in [("2000-01-01", "2012-12-31", "TRAIN 2000-12"), ("2013-01-01", "2026-12-03", "TEST 2013-26"), ("2013-01-01", "2019-12-31", "TEST A 2013-19"), ("2020-01-01", "2026-12-03", "TEST B 2020-26")]:
        study("SPX", lo, hi, tag)
    d = seg(build(load("SPX")), "2013-01-01", "2026-12-03"); d["Fq"] = pd.qcut(d.F, 5, labels=False)
    print("TEST SPX gross next-night mean by F quintile (bp, 0 = biggest sells):", " ".join(f"{k}:{v*1e4:+.1f}" for k, v in d.groupby("Fq").gross.mean().items()))
    print("TEST SPX by year, BUY leg net bp (n):", {y: (round(g.mean(), 1), len(g)) for y, g in net(d[d.buy], "long").groupby(d[d.buy].index.year)})
    print("TEST SPX by year, SELL leg net bp (n):", {y: (round(g.mean(), 1), len(g)) for y, g in net(d[d.sell], "short").groupby(d[d.sell].index.year)})
    print("\n== CONFIRMATION (whole period 2000-2026, frozen parameters) ==")
    wins = 0
    for m in ["NDX", "DJI", "RUT", "DAX", "FTSE", "CAC", "N225"]:
        dd, allL, b, s = study(m, "2000-01-01", "2026-12-03", "whole period"); wins += int(b.mean() > allL.mean())
    print(f"BUY leg beats unconditional on {wins} of 7 confirmation markets")
    print("\n== SENSITIVITY (SPX TEST): vol window 63d, hold 3d ==")
    for kw, tag in [(dict(win=63), "win63"), (dict(hold=3), "hold3")]:
        d2 = seg(build(load("SPX"), **kw), "2013-01-01", "2026-12-03"); allL = net(d2, "long"); line(f"{tag} unconditional", allL); line(f"{tag} BUY", net(d2[d2.buy], "long"), allL); line(f"{tag} SELL short", net(d2[d2.sell], "short"))
    # trade lists for the event check / checker
    d = build(load("SPX")); d = d[d.index >= "2000-01-01"]
    for name, sub, side in [("buy", d[d.buy], "long"), ("sell", d[d.sell], "short")]:
        t = pd.DataFrame({"t0": (sub.index + pd.Timedelta(hours=21)).strftime("%Y-%m-%d %H:%M:%S+00:00"), "t1": (pd.to_datetime(sub.d1) + pd.Timedelta(hours=21)).dt.strftime("%Y-%m-%d %H:%M:%S+00:00"), "bp": net(sub, side).values})
        t.to_csv(f"{OUT}/spx_{name}_trades.csv", index=False)
    print("trade lists written to", OUT)
