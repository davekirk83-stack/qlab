"""Doc 489 - OPEN-INTEREST BUILD-UP = LOADED LEVERAGE (margin-call fuel). RULES AND PASS MARKS FIXED BEFORE THE RUN (28 Dec 2026).

WHERE IT CAME FROM / WHO IS FORCED: perpetual-swap traders post margin and are liquidated by the exchange when price moves against them. A one-day jump in
open interest (in COINS, so price cannot cause it) means many new leveraged positions were opened at about today's price; their liquidation prices sit a few
percent away, so a modest move the other way forces market orders that push price further (a cascade). CryptoQuant (Nov 2026) reports a median -1.6% 30-day
return after a large one-day OI rise. Not in any earlier doc (doc 199 tested an OI FLUSH buy, n 12, and OI-confirmed breakouts; not OI build-up as such).
For IG BTC spread bet (long or short), held days; also a possible gate for the crypto paper books.

DATA: Binance USDT-M 'metrics' archive (data.binance.vision), sum_open_interest in coins, last 5-minute row of each UTC day (23:55), from 2020-09 (files
fetched by src/research/fetch_oi_metrics.py into data_long/metrics/). Prices: data_binance/daily/<SYM>_1d.csv.gz (t = UTC day, open = 00:00 UTC).
SIGNAL (day t, known at 23:55 UTC): dOI_t = OI_last(t)/OI_last(t-1) - 1; z_t = (dOI_t - mean) / sd of dOI over the previous 90 days (t-90..t-1).
BUILD = z_t >= 2.0. Day return r_t = close_t/open_t - 1.
TRADES (entry at the 00:00 UTC open of day t+1, exit at the close of day t+H; H primary = 7; H = 1 and 30 reported as sensitivity):
  R1 SHORT after BUILD with r_t > 0 (new longs piled in at higher prices -> long-crowded).
  R2 LONG after BUILD with r_t < 0 (new shorts piled in at lower prices -> short-crowded, squeeze fuel).
  R3 SHORT after any BUILD (the CryptoQuant claim as stated; diagnostic).
One position at a time: a signal inside an open trade's holding period is ignored. Cost: 20bp round trip + 3.5bp per night held (IG BTC-like, assumed,
NOT checked against live quotes). Bid-only daily candles; one trade per episode.
SPLIT: TRAIN = entries 2020-10-01..2023-06-30 (shown only; nothing is tuned); TEST = 2023-07-01..2026-12 is the verdict; TEST halves: 2023-07..2024-12 and 2025-01..2026-12.
Variants tried: 3 rules x 3 horizons = 9 (primary R1 and R2 at H=7: 2).

PASS MARKS (question 1 = did it make money; question 2 = proven; kept apart):
 M1 MONEY: on TEST, primary H=7: mean net per trade > 0, AND > 0 in both TEST halves, AND n >= 12.
 M2 SPECIFIC: TEST mean gross (sign-applied) above the mean gross of random entry days with the same direction (1,000 draws of n days; observed must be above the
    90th percentile), AND gross excess over all-days mean > 0 in TRAIN as well.
 M3 CONFIRM on unseen coins (ETH, SOL, BNB, XRP, DOGE, LINK, ADA, LTC, AVAX; same rule, no tuning): pooled TEST net > 0, and > 0 on ETH and on at least 5 of the 9.
 M4 PROOF (reported only; never a reason to close): per-trade t >= 2.0 on TEST.
 Verdict: M1+M2 (+M3) -> PAPER TRACKING/DEMO candidate; M1 without M2 -> in testing as drift; M1 fails (loses money on TEST) -> closed. Then the independent
 checker rebuilds it, and the event/calendar check is run on the trade list."""
import os, sys, glob, gzip, math
import numpy as np, pandas as pd
os.chdir(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
COST_RT, COST_NIGHT = 20.0, 3.5
T0, T1 = pd.Timestamp("2020-10-01"), pd.Timestamp("2023-06-30")
H1 = (pd.Timestamp("2023-07-01"), pd.Timestamp("2024-12-31")); H2 = (pd.Timestamp("2025-01-01"), pd.Timestamp("2026-12-31"))

def load(sym):
    p = pd.read_csv(f"data_binance/daily/{sym}_1d.csv.gz"); p["t"] = pd.to_datetime(p.t); p = p.set_index("t")
    m = pd.read_csv(f"data_long/metrics/{sym}_daily_oi.csv"); m["date"] = pd.to_datetime(m.date); m = m.set_index("date")
    d = p.join(m[["last_sum_open_interest", "n"]], how="inner")
    d = d[d.n >= 250]                       # day must have (nearly) a full set of 5-minute rows
    d = d.reindex(p.index.intersection(pd.date_range(d.index.min(), d.index.max())))
    return p, d

def signals(sym):
    p, d = load(sym)
    oi = d.last_sum_open_interest
    prev = oi.shift(1)
    ok = oi.notna() & prev.notna() & ((d.index - pd.Series(d.index, index=d.index).shift(1)).dt.days == 1)
    dOI = (oi / prev - 1).where(ok)
    mu = dOI.shift(1).rolling(90, min_periods=70).mean(); sd = dOI.shift(1).rolling(90, min_periods=70).std()
    z = (dOI - mu) / sd
    r = (p.close / p.open - 1).reindex(d.index)
    return p, pd.DataFrame({"dOI": dOI, "z": z, "r": r})

def trades(sym, rule, H):
    p, s = signals(sym); out = []; busy_until = None
    days = list(s.index)
    for t in days:
        row = s.loc[t]
        if not (row.z >= 2.0): continue
        if rule == "R1" and not (row.r > 0): continue
        if rule == "R2" and not (row.r < 0): continue
        e = t + pd.Timedelta(days=1); x = t + pd.Timedelta(days=H)
        if busy_until is not None and e <= busy_until: continue
        if e not in p.index or x not in p.index: continue
        # data-gap rule: every day between entry and exit must exist
        if len(p.loc[e:x]) != H: continue
        sign = -1 if rule in ("R1", "R3") else +1
        gross = sign * (p.close[x] / p.open[e] - 1) * 1e4
        net = gross - COST_RT - COST_NIGHT * H
        out.append((e, sign, gross, net)); busy_until = x
    return pd.DataFrame(out, columns=["entry", "sign", "gross", "net"])

def allday_mean(sym, sign, H, lo, hi):
    p, s = signals(sym); v = []
    for e in p.index:
        if e < lo or e > hi: continue
        x = e + pd.Timedelta(days=H - 1)   # hold covers H days: entry-day open to close of day e+H-1 (same as trades())
        if x in p.index and len(p.loc[e:x]) == H: v.append(sign * (p.close[x] / p.open[e] - 1) * 1e4)
    return np.array(v)

def stats(df, lo, hi):
    d = df[(df.entry >= lo) & (df.entry <= hi)]
    if len(d) == 0: return dict(n=0, net=np.nan, gross=np.nan, hit=np.nan, t=np.nan)
    t = d.net.mean() / (d.net.std(ddof=1) / math.sqrt(len(d))) if len(d) > 2 and d.net.std(ddof=1) > 0 else np.nan
    return dict(n=len(d), net=d.net.mean(), gross=d.gross.mean(), hit=(d.net > 0).mean(), t=t)

def pct_random(sym, sign, H, n, obs, lo, hi, rng):
    a = allday_mean(sym, sign, H, lo, hi)
    if len(a) < n or n == 0: return np.nan
    draws = [rng.choice(a, n, replace=False).mean() for _ in range(1000)]
    return (np.array(draws) < obs).mean() * 100

def main():
    rng = np.random.default_rng(489); P = lambda *a: print(*a, flush=True)
    END = pd.Timestamp("2026-12-31")
    P("=== BTC, all rules and horizons (net bp per trade) ===")
    res = {}
    for rule in ("R1", "R2", "R3"):
        for H in (1, 7, 30):
            df = trades("BTCUSDT", rule, H); res[(rule, H)] = df
            tr = stats(df, T0, T1); te = stats(df, *(H1[0], END)); a = stats(df, *H1); b = stats(df, *H2)
            sign = -1 if rule in ("R1", "R3") else 1
            allm_tr = allday_mean("BTCUSDT", sign, H, T0, T1).mean(); allm_te = allday_mean("BTCUSDT", sign, H, H1[0], END).mean()
            pr = pct_random("BTCUSDT", sign, H, te["n"], te["gross"], H1[0], END, rng)
            P(f"{rule} H={H:2d} TRAIN n={tr['n']:3d} net={tr['net']:8.1f} gross={tr['gross']:8.1f} (all-days gross {allm_tr:7.1f}) | TEST n={te['n']:3d} net={te['net']:8.1f} gross={te['gross']:8.1f} hit={te['hit']:.2f} t={te['t']:.2f} (all-days {allm_te:7.1f}; random pct {pr:.0f}) | halves {a['n']}:{a['net']:.1f} / {b['n']}:{b['net']:.1f}")
    P("\n=== PRIMARY (H=7) verdict inputs ===")
    for rule in ("R1", "R2"):
        df = res[(rule, 7)]; te = stats(df, H1[0], END); a = stats(df, *H1); b = stats(df, *H2); tr = stats(df, T0, T1)
        sign = -1 if rule == "R1" else 1
        m1 = te["n"] >= 12 and te["net"] > 0 and a["net"] > 0 and b["net"] > 0
        pr = pct_random("BTCUSDT", sign, 7, te["n"], te["gross"], H1[0], END, rng)
        ex_tr = tr["gross"] - allday_mean("BTCUSDT", sign, 7, T0, T1).mean()
        m2 = (pr > 90) and (ex_tr > 0)
        P(f"{rule}: M1 money={m1}  (TEST n={te['n']} net={te['net']:.1f}bp, halves {a['net']:.1f}/{b['net']:.1f})  M2 specific={m2} (random pct {pr:.0f}, TRAIN excess {ex_tr:.1f}bp)  M4 t={te['t']:.2f}")
        df.to_csv(f"runs/research/oi489/trades_BTC_{rule}_H7.csv", index=False)
    P("\n=== M3: unseen coins, same rules, H=7, TEST net bp per trade ===")
    for rule in ("R1", "R2"):
        got = []; allnets = []
        for sym in ("ETHUSDT", "SOLUSDT", "BNBUSDT", "XRPUSDT", "DOGEUSDT", "LINKUSDT", "ADAUSDT", "LTCUSDT", "AVAXUSDT"):
            try: df = trades(sym, rule, 7)
            except Exception as e: P(rule, sym, "n/a", e); continue
            te = stats(df, H1[0], END); got.append((sym, te["n"], te["net"]))
            allnets += list(df[df.entry >= H1[0]].net)
        P(rule, " ".join(f"{s}:{n}/{v:.0f}" for s, n, v in got), "| pooled n=%d mean=%.1f" % (len(allnets), np.mean(allnets) if allnets else float('nan')))
if __name__ == "__main__":
    os.makedirs("runs/research/oi489", exist_ok=True); main()
