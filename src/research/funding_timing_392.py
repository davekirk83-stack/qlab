"""Doc 392 - perpetual-swap FUNDING SETTLEMENT TIMING (original, 20 Dec 2026). RULES AND PASS MARKS FIXED BEFORE THE RUN.
WHERE IT CAME FROM: perps pay funding at 00:00/08:00/16:00 UTC to whoever holds at the stamp. When funding is high positive, longs pay: a holder who flattens
just before the stamp and rebuys after saves the payment (a forced, cost-driven flow on a known clock); basis traders do the opposite. Prediction: when funding
has been unusually HIGH the price sags into the stamp and recovers after; when unusually LOW (shorts paying) the mirror. Nothing in our docs uses the clock.
DATA: Binance USDT-M 5m klines + funding history (data.binance.vision, data_binance/, src/research/fetch_binance_pub.py). Settlements at 00/08/16 UTC only.
SIGNAL (known before entry): f_prev = last settled funding (at T-8h); pct = rank of f_prev among the previous 270 settlements (~90 days, needs >=90). HIGH pct>=0.9, LOW pct<=0.1.
TRADES (price = bar close; P(T) = close of the bar opening T-5m):
 PRE : HIGH -> short P(T-30m) -> P(T);  LOW -> long.   (flat at the stamp: no funding paid or received)
 POST: HIGH -> long  P(T) -> P(T+30m);  LOW -> short.
 DAY : at 00:00 UTC only, HIGH3 (mean of last 3 settled f, pct vs previous 365 days of such means >=0.9) -> short 24h; LOW3 (<=0.1) -> long 24h, with the funding cashflows
       of the 3 stamps in the hold (short receives f, long pays f) included.
 PLACEBO: PRE and POST windows shifted +3h (not a stamp), same labels.
COST: 10bp round trip (taker 5bp a side) = base; also shown at 4bp (maker/VIP best case). Returns in bp of notional.
SPLIT: TRAIN = BTC+ETH 2020-2023 (shape only); TEST-A = BTC+ETH 2024-Nov 2026; TEST-B = SOL BNB XRP DOGE ADA LTC LINK AVAX, all years (markets never used to choose anything).
MARKS: M1 MONEY: pooled net bp/trade after 10bp > 0 on TEST-A and on TEST-B. M2 EFFECT (timing tilt, Q1-style): gross > 0 with date-clustered t >= 2 on TEST-A and gross > 0 on TEST-B.
 Sub-cost but real = IN TESTING as an exit/entry timing tilt, not a book. Money first; M2 never closes an idea that answers M1 yes. Direction is fixed above and not flipped after the run.
"""
import numpy as np, pandas as pd, sys
C = "data_binance/"
def load(s):
    k = pd.read_csv(f"{C}{s}_5m.csv.gz"); k["t"] = pd.to_datetime(k.t.astype("int64"), unit="ms"); c = k.set_index("t").c.sort_index()
    f = pd.read_csv(f"{C}{s}_fund.csv.gz"); f["t"] = pd.to_datetime(f.t.astype("int64") // 1000 * 1000, unit="ms").dt.round("1min"); f = f.set_index("t").f.sort_index()
    f = f[(f.index.hour % 8 == 0) & (f.index.minute == 0)]; f = f[~f.index.duplicated()]
    return c, f
def run(s):
    c, f = load(s); f = f.asfreq("8h"); pct = f.rolling(270, min_periods=90).apply(lambda w: (w[:-1] < w[-1]).mean(), raw=True)
    prev = pct.shift(1)  # rank of the last settled funding at the time of the NEXT stamp (T-8h value), known at T-30m
    # prev[T] = pct of f at T-8h
    rows = []
    P = lambda t: c.get(t - pd.Timedelta(minutes=5), np.nan)   # price at t = close of bar opening t-5m
    m3 = f.rolling(3).mean(); p3 = m3.rolling(1095, min_periods=360).apply(lambda w: (w[:-1] < w[-1]).mean(), raw=True)
    for T in f.index:
        pv = prev.get(T, np.nan)
        if np.isfinite(pv) and (pv >= .9 or pv <= .1):
            d = -1 if pv >= .9 else 1   # HIGH -> short pre / LOW -> long pre
            for lab, a, b, sgn in (("PRE", -30, 0, d), ("POST", 0, 30, -d), ("PLAC_PRE", 180 - 30, 180, d), ("PLAC_POST", 180, 210, -d)):
                t0, t1 = T + pd.Timedelta(minutes=a), T + pd.Timedelta(minutes=b); p0, p1 = P(t0), P(t1)
                if np.isfinite(p0) and np.isfinite(p1): rows.append((s, lab, T, sgn * (p1 / p0 - 1) * 1e4, "H" if pv >= .9 else "L"))
        if T.hour == 0 and (T - pd.Timedelta(hours=8)) in p3.index:
            q = p3.get(T - pd.Timedelta(hours=8), np.nan)   # mean of last 3 settled (ending T-8h), known at T
            if np.isfinite(q) and (q >= .9 or q <= .1):
                d = -1 if q >= .9 else 1; t1 = T + pd.Timedelta(hours=24); p0, p1 = P(T), P(t1)
                fl = f.loc[T:T + pd.Timedelta(hours=16)]   # stamps at T, T+8, T+16 are held through; exit at T+24 before that stamp pays
                if np.isfinite(p0) and np.isfinite(p1) and len(fl) == 3: rows.append((s, "DAY", T, d * (p1 / p0 - 1) * 1e4 - d * fl.sum() * 1e4, "H" if q >= .9 else "L"))
    return pd.DataFrame(rows, columns=["sym", "kind", "T", "bp", "lvl"])
def summ(x, rt):
    if len(x) == 0: return "n 0"
    days = x.groupby(x["T"].dt.date).bp.mean(); t = days.mean() / (days.std() / np.sqrt(len(days))) if len(days) > 2 and days.std() > 0 else np.nan
    return f"n {len(x):5d} gross {x.bp.mean():+6.2f}bp t {t:+5.2f} net@{rt}bp {x.bp.mean()-rt:+7.2f} hit {(x.bp>0).mean():.0%}"
if __name__ == "__main__":
    S = ["BTCUSDT", "ETHUSDT", "SOLUSDT", "BNBUSDT", "XRPUSDT", "DOGEUSDT", "ADAUSDT", "LTCUSDT", "LINKUSDT", "AVAXUSDT"]
    R = pd.concat([run(s) for s in S]); R.to_csv("runs/research/funding_timing_392.csv", index=False)
    AB = ["BTCUSDT", "ETHUSDT"]; seg = {"TRAIN BTC+ETH 2020-23": R[R.sym.isin(AB) & (R["T"] < "2024-01-01")], "TEST-A BTC+ETH 2024-26": R[R.sym.isin(AB) & (R["T"] >= "2024-01-01")], "TEST-B 8 other coins": R[~R.sym.isin(AB)]}
    for k in ["PRE", "POST", "PLAC_PRE", "PLAC_POST", "DAY"]:
        for nm, x in seg.items():
            x = x[x.kind == k]; rt = 10 if k != "DAY" else 10
            print(f"{k:9s} {nm:24s} ALL: {summ(x, rt)} | HIGH: {summ(x[x.lvl=='H'], rt)} | LOW: {summ(x[x.lvl=='L'], rt)}")
        print()
    for k in ["PRE", "POST", "DAY"]:
        for nm in ["TEST-A BTC+ETH 2024-26", "TEST-B 8 other coins"]:
            x = seg[nm]; x = x[x.kind == k]; print(k, nm, "by year gross bp:", x.groupby(x["T"].dt.year).bp.mean().round(2).to_dict(), "| net@4bp pooled", round(x.bp.mean() - 4, 2))
    for k in ["PRE", "POST"]:
        a = seg["TEST-A BTC+ETH 2024-26"]; a = a[a.kind == k]; b = seg["TEST-B 8 other coins"]; b = b[b.kind == k]
        da = a.groupby(a["T"].dt.date).bp.mean(); ta = da.mean() / (da.std() / np.sqrt(len(da)))
        print(f"{k}: M1 {a.bp.mean()-10>0 and b.bp.mean()-10>0} | M2 {a.bp.mean()>0 and ta>=2 and b.bp.mean()>0}")
    for k in ["DAY"]:
        a = seg["TEST-A BTC+ETH 2024-26"]; a = a[a.kind == k]; b = seg["TEST-B 8 other coins"]; b = b[b.kind == k]
        print(f"{k}: M1 {a.bp.mean()-10>0 and b.bp.mean()-10>0}")
