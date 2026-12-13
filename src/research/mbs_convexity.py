"""Doc 373A — MORTGAGE-CONVEXITY HEDGING FLOWS IN TREASURIES (new idea, 13 Dec 2026). RULES AND PASS MARKS FIXED BEFORE THE RUN.
WHERE IT CAME FROM: nobody chooses to trade this; it is a hedge that the holders of US mortgage bonds (about $9tn: Fannie/Freddie portfolios, banks, servicers, mortgage REITs) are forced to re-do whenever
rates move. A mortgage bond is short an option (homeowners can refinance): when rates FALL, refinancing speeds up, the bond's life shortens and its duration drops, so holders who want to stay hedged must BUY
Treasuries (or receive in swaps) to replace the lost duration; when rates RISE, prepayments slow, duration extends and holders must SELL Treasuries. The hedge is dated (rebalanced every few days to weeks after the move),
price-insensitive and sized by public prices. Perli & Sack (2003) and Hanson (2014) show it amplifies rate moves and volatility. PREDICTION (new here, a direction test): after a large 5-day move in the 10-year yield,
the next 5 days continue in the same direction (yield falls -> keep buying bonds; yield rises -> keep selling), more than a normal 5-day window drifts.
FALSIFICATION BUILT IN: the mortgage market was small before the mid-1980s. If the effect is the same in 1962-89 as after, it is generic momentum, not this mechanism (reported, not part of the marks).
ACCOUNT: IG spread bet on the US 10-year T-note future (or T-bond), daily book, a handful of trades a year. Not in earlier docs (364B is a month-end index extension; 'time-series momentum' of docs 293/295 is 12-month and a daily
trend book on 20 markets, not a 5-day continuation after a large move in rates).
DEFINITIONS (nothing tuned):
 y_t = FRED DGS10 (10-year constant-maturity yield, % a year, data_macro/DGS10.csv, 1962-2026-12-10). d5_t = y_t - y_{t-5} (5 observed days). sd_t = std of d5 over the 250 days ending t-1 (past only; needs 250 days).
 z_t = d5_t / sd_t. SIGNAL at close t when |z_t| >= 1.5. Side: z <= -1.5 (yields fell) -> LONG the bond; z >= +1.5 -> SHORT the bond (the flow direction).
 ENTRY at close t+1 (one day after the signal day, so no use of the signal day's own close; also covers the DGS10 close being a few hours before the futures settlement), EXIT at close t+1+H, H = 5 trading days.
 One position at a time: signals while a trade is open are ignored.
 BOND RETURN PROXY (primary, from yields): daily r_t = -D(y_{t-1}) * (y_t - y_{t-1})/100 + 0.5 * C * ((y_t - y_{t-1})/100)^2 where D = modified duration of a 10-year par bond with semi-annual coupon at yield y_{t-1}
 and C = its convexity (both computed exactly, N = 10 years). A trade return = the sum of the daily proxy returns over its 5 days. Carry/roll are ignored (a futures spread bet earns the carry only through the price).
 Spread-bet COST (assumed, not IG-checked): 1.5bp of price round trip, same as doc 364B. Shorts and longs the same.
 BASELINE TILT: unconditional H-day mean = the mean of the 5-day proxy return over ALL days in the same period. EXCESS = side * (R_trade - baseline mean for that period).
SPLITS: PRE-MBS 1962-1989 (reported only); TRAIN 1990-01-01..2009-12-31 (shown); TEST 2010-01-01..2026-12-10 (verdict); TEST halves 2010-17 / 2018-26.
TRADABLE CONFIRMATION (frozen, never looked at): the same signal days and sides, but traded on actual prices: (a) TNOTE (data_daily/TNOTE.csv, futures continuous, 2000-2026-11-06): close(t+1) -> close(t+1+H); trades whose window touches the
 15th-26th calendar day of Mar/Jun/Sep/Dec are DROPPED (continuous-contract roll gaps; roll dates per doc 364B finding). (b) IEF (data_alpaca/IEF_1day.csv.gz, 2016-2026-11-27, close not dividend-adjusted, so judged on EXCESS over IEF's own
 unconditional 5-day mean, which cancels the dividend drag).
SENSITIVITY (reported, not part of the verdict): H = 1, 3, 10; threshold 1.0 and 2.0; |z| dose bins [1.5,2), [2,2.5), [2.5,inf) on TEST.
PASS MARKS:
 M1 MONEY: combined (long + short legs) net mean per trade (after 1.5bp) > 0 on TEST and in both TEST halves. Each leg is also reported and judged the same way on its own.
 M2 SPECIFIC: TEST excess over the unconditional 5-day mean > 0 in both TEST halves AND on TRAIN.
 M3 CONFIRM: TNOTE (roll-windows dropped) combined net mean > 0 AND IEF excess > 0.
 M4 PROOF (reported only): per-trade t >= 2 on TEST.
 Verdict: M1+M2+M3 -> demo/paper candidate; M1 only or M1+M2 -> IN TESTING; M1 fails -> closed for that leg (a leg that makes money stays in testing even if the other loses).
Also written: trade list runs/research/mbs373/trades_proxy.csv (t0,t1,bp) for the event check (src/research/event_check_trades.py) and for the checker."""
import os, sys, numpy as np, pandas as pd
os.chdir(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
COST = 0.00015
def dur_conv(y):  # y in % ; 10y par bond, semi-annual coupons: exact modified duration and convexity
    c = y / 100.0; n = 20; k = c / 2
    t = np.arange(1, n + 1); cf = np.full(n, k); cf[-1] += 1.0
    pv = cf / (1 + k) ** t; P = pv.sum()
    D = (pv * t / 2).sum() / P / (1 + k)
    C = (pv * t * (t + 1) / 4).sum() / P / (1 + k) ** 2
    return D, C
def load_y():
    x = pd.read_csv("data_macro/DGS10.csv"); x.columns = ["d", "y"]; x["y"] = pd.to_numeric(x.y, errors="coerce"); x = x.dropna()
    x["d"] = pd.to_datetime(x.d); return x.set_index("d").y
def proxy_returns(y):
    dy = y.diff() / 100.0; yp = y.shift(1)
    DC = np.array([dur_conv(v) if np.isfinite(v) else (np.nan, np.nan) for v in yp.values])
    r = -DC[:, 0] * dy.values + 0.5 * DC[:, 1] * dy.values ** 2
    return pd.Series(r, index=y.index).dropna()
def signals(y, thr=1.5):
    d5 = y - y.shift(5); sd = d5.rolling(250).std().shift(1); z = d5 / sd
    return z
def run_trades(y, r, H=5, thr=1.5, lo=None, hi=None):
    z = signals(y, thr); idx = y.index; rows = []; busy_until = -1
    ridx = r.index; rpos = {d: i for i, d in enumerate(ridx)}
    for i in range(len(idx) - H - 2):
        if i <= busy_until: continue
        zi = z.iloc[i]
        if not np.isfinite(zi) or abs(zi) < thr: continue
        d0 = idx[i + 1]; d1 = idx[i + 1 + H]
        if d0 not in rpos or d1 not in rpos: continue
        a, b = rpos[d0], rpos[d1]                       # return days a+1 .. b  (close of d0 -> close of d1)
        R = r.iloc[a + 1: b + 1].sum(); side = 1 if zi <= -thr else -1
        rows.append(dict(sig=idx[i], t0=d0, t1=d1, z=zi, side=side, R=R, net=side * R - COST)); busy_until = i + 1 + H - 1
    T = pd.DataFrame(rows)
    if lo is not None and len(T): T = T[(T.t0 >= lo) & (T.t0 <= hi)]
    return T
def base_mean(r, H, lo, hi):
    s = r.rolling(H).sum().shift(-H) if False else r.rolling(H).sum()
    s = s[(s.index >= lo) & (s.index <= hi)]; return s.mean()
def summ(T, bm, label):
    if len(T) == 0: print(f"{label:30s} n 0"); return
    n = len(T); net = T.net; ex = T.side * (T.R - bm); t = net.mean() / (net.std(ddof=1) / np.sqrt(n)) if n > 1 else np.nan
    L = T[T.side == 1]; S = T[T.side == -1]
    print(f"{label:30s} n {n:4d} (L {len(L)}/S {len(S)}) | net {net.mean()*1e4:+7.1f}bp hit {np.mean(net>0)*100:3.0f}% t {t:+.2f} worst {net.min()*1e4:+7.1f} | excess {ex.mean()*1e4:+7.1f}bp | L net {L.net.mean()*1e4 if len(L) else np.nan:+7.1f} S net {S.net.mean()*1e4 if len(S) else np.nan:+7.1f}")
def main():
    y = load_y(); r = proxy_returns(y); os.makedirs("runs/research/mbs373", exist_ok=True)
    per = {"PRE-MBS 1962-89": ("1962-01-01", "1989-12-31"), "TRAIN 1990-2009": ("1990-01-01", "2009-12-31"), "TEST 2010-26": ("2010-01-01", "2026-12-10"),
           "TEST A 2010-17": ("2010-01-01", "2017-12-31"), "TEST B 2018-26": ("2018-01-01", "2026-12-10")}
    print("=== PRIMARY (proxy from DGS10 yields), H=5, thr=1.5 ==="); T = run_trades(y, r, 5, 1.5)
    for k, (lo, hi) in per.items():
        summ(T[(T.t0 >= lo) & (T.t0 <= hi)], base_mean(r, 5, lo, hi), k)
    te = T[(T.t0 >= "2010-01-01")].copy(); te["bp"] = te.net * 1e4
    out = pd.DataFrame({"t0": te.t0.dt.strftime("%Y-%m-%d 15:00:00+00:00"), "t1": te.t1.dt.strftime("%Y-%m-%d 15:00:00+00:00"), "bp": te.bp}); out.to_csv("runs/research/mbs373/trades_proxy.csv", index=False)
    T.assign(bp=T.net * 1e4).to_csv("runs/research/mbs373/trades_proxy_all.csv", index=False)
    print("\n=== TEST by year (net bp per trade, n) ===")
    g = T[T.t0 >= "2010-01-01"].groupby(T.t0.dt.year).net.agg(["mean", "count"]); print(" ".join(f"{k}:{v['mean']*1e4:+.0f}({int(v['count'])})" for k, v in g.iterrows()))
    print("\n=== DOSE (TEST, |z| bins) ===")
    X = T[T.t0 >= "2010-01-01"]; bm = base_mean(r, 5, "2010-01-01", "2026-12-10")
    for a, b in ((1.5, 2.0), (2.0, 2.5), (2.5, 99)): summ(X[(X.z.abs() >= a) & (X.z.abs() < b)], bm, f"|z| in [{a},{b})")
    print("\n=== SENSITIVITY (TEST) ===")
    for H in (1, 3, 5, 10):
        for thr in (1.0, 1.5, 2.0):
            Ts = run_trades(y, r, H, thr); Ts = Ts[Ts.t0 >= "2010-01-01"]; summ(Ts, base_mean(r, H, "2010-01-01", "2026-12-10"), f"H={H} thr={thr}")
    # --- tradable confirmation ---
    print("\n=== CONFIRMATION: TNOTE actual futures prices (roll windows dropped), same signal days/sides ===")
    x = pd.read_csv("data_daily/TNOTE.csv", index_col=0); x.index = pd.to_datetime(x.index, utc=True).tz_localize(None).normalize(); c = x.close[~x.index.duplicated(keep="last")]; c = c[c.index < "2026-11-07"]
    cr = c.pct_change().dropna()
    def roll_touch(a, b):
        for d in pd.date_range(a, b):
            if d.month in (3, 6, 9, 12) and 15 <= d.day <= 26: return True
        return False
    def conf(series_r, label, drop_roll, lo, hi):
        rows = []
        ridx = series_r.index
        for _, t in T.iterrows():
            if t.t0 < pd.Timestamp(lo) or t.t0 > pd.Timestamp(hi): continue
            if t.t0 not in ridx or t.t1 not in ridx: continue
            if drop_roll and roll_touch(t.t0, t.t1): continue
            a = ridx.get_loc(t.t0); b = ridx.get_loc(t.t1)
            if b - a != 5 and (b - a) not in (4, 5, 6): continue
            R = series_r.iloc[a + 1: b + 1].sum(); rows.append(dict(t0=t.t0, side=t.side, R=R, net=t.side * R - COST))
        D = pd.DataFrame(rows); bmv = series_r.rolling(5).sum()[lambda s: (s.index >= lo) & (s.index <= hi)].mean()
        summ(D, bmv, label); return D
    conf(cr, "TNOTE 2000-2026 all", True, "2000-01-01", "2026-12-10")
    conf(cr, "TNOTE TRAIN 2000-09", True, "2000-01-01", "2009-12-31")
    conf(cr, "TNOTE TEST 2010-26", True, "2010-01-01", "2026-12-10")
    conf(cr, "TNOTE TEST A 2010-17", True, "2010-01-01", "2017-12-31")
    conf(cr, "TNOTE TEST B 2018-26", True, "2018-01-01", "2026-12-10")
    e = pd.read_csv("data_alpaca/IEF_1day.csv.gz", index_col=0); e.index = pd.to_datetime(e.index, utc=True).tz_localize(None).normalize(); ec = e.close[~e.index.duplicated(keep="last")]; er = ec.pct_change().dropna()
    conf(er, "IEF 2016-26 (judge EXCESS)", False, "2016-01-01", "2026-12-10")
    print("\n(proxy trade list for TEST 2010-26 written to runs/research/mbs373/trades_proxy.csv)")
if __name__ == "__main__": main()
