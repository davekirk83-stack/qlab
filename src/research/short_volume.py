"""375 SHORT-SALE VOLUME (FINRA Reg SHO daily files, free, 2018-08..2026-12).  RULES AND PASS MARKS FIXED BEFORE THE RUN.

WHY (written before testing): most short-sale volume is not bearish bets. It is market makers and high-frequency firms selling
to meet customers' buy orders and shorting to hedge, plus genuine informed shorts. Both readings say the same thing about the
NEXT days: a day with an unusually HIGH short share of volume = unusually heavy customer/informed selling-short pressure that
has already moved price -> weaker following days (reversal of liquidity demand, or informed shorts being right);
an unusually LOW short share = shorts absent / liquidity supply abundant -> firmer following days. Direction fixed: CONTRARIAN to z.
(Boehmer-Jones-Zhang 2008; Diether-Lee-Werner 2009 for stocks. The daily aggregate as an index timing gauge is not in our docs.)

PART A  index timing (IG US 500 / US Tech 100 spread bets, daily book)
  ratio_t = short volume / total volume. Series: ALL (every symbol in the file), SPY, QQQ.
  z_t = (ratio_t - mean(ratio_{t-60..t-1})) / sd(same 60 days). Known after the close of day t (FINRA posts that evening).
  Entry at CLOSE of t+1 (conservative: one full day of delay), exit at close of t+1+H, H=5 trading days. One position at a time
  (signals during an open trade are skipped). SHORT when z >= +1.5, LONG when z <= -1.5. Instruments: ALL->SPX primary; SPY->SPX and QQQ->NDX confirm; ALL->NDX confirm.
  Costs (assumed IG): 0.9bp spread + 1.9bp per calendar night held, both directions.
  TRAIN 2018-08..2021-12, TEST 2022-01..2026-12 (halves 2022-01..2024-06 / 2024-07..). Price data ends 3 Dec 2026 (data_daily).
  Excess = leg gross minus signed mean of ALL H-day windows in the same period. Placebo: signal shifted +10 trading days.
  PASS MARKS: M1 (money) a leg's net mean > 0 in TRAIN, TEST and both TEST halves.  M2 (specific) excess > 0 in TRAIN, TEST, both halves, and above its placebo.
  M3 (confirm) SPY->SPX and QQQ->NDX excess > 0 in TEST for the same leg.  M4 (info only) TEST t >= 2.
PART B  cross-section of US shares (share account or IG share CFDs), stocks from data_stocks (US names), point-in-time S&P 500 membership.
  Per stock z_i,t as above (stock needs mean total volume >= 500k shares in its 60 days). Every 5th trading day (no overlap): rank by z;
  LOW decile (shorts absent) and HIGH decile; forward return close t+1 -> close t+6. Contrarian spread = LOW minus HIGH.
  Cost 10bp per leg round trip. PASS MARKS: M1 spread gross > 0 and net of 20bp > 0 in TRAIN and TEST; M2 LOW decile beats the all-stock mean in TRAIN and TEST and in >= 65% of calendar years.
Verdicts judged on TEST only. Everything is logged; nothing is tuned after seeing results (no variants beyond those written here).
"""
import os, gzip, numpy as np, pandas as pd
H = 5; W = 60; K = 1.5
tot = pd.read_csv("data_finra/shortvol_all_totals.csv", dtype={"date": str}); tot["date"] = pd.to_datetime(tot.date); tot = tot.set_index("date")
sel = pd.read_csv("data_finra/shortvol_sel.csv.gz", dtype={"date": str}); sel["date"] = pd.to_datetime(sel.date)
def zs(r):
    m = r.rolling(W).mean().shift(1); s = r.rolling(W).std().shift(1); return (r - m) / s
ratio = {"ALL": tot.short / tot.total}
for e in ("SPY", "QQQ"):
    g = sel[sel.symbol == e].set_index("date"); ratio[e] = g.short / g.total
def px(n):
    d = pd.read_csv(f"data_daily/{n}.csv", index_col=0); d.index = pd.to_datetime(d.index, utc=True).tz_localize(None).normalize(); return d.close[~d.index.duplicated()]
IDX = {"SPX": px("SPX"), "NDX": px("NDX")}
T0, T1, T2 = pd.Timestamp("2022-01-01"), pd.Timestamp("2024-07-01"), pd.Timestamp("2027-01-01")
def trades(sig, close, shift=0):
    z = zs(sig).dropna(); dates = close.index; out = []; busy = -1
    for d, v in z.items():
        if abs(v) < K: continue
        i = dates.searchsorted(d)
        if i >= len(dates) or dates[i] != d: continue
        i += shift
        e, x = i + 1, i + 1 + H
        if x >= len(dates) or e <= busy: continue
        busy = x
        side = -1 if v > 0 else 1
        g = (close.iloc[x] / close.iloc[e] - 1) * 1e4
        nights = (dates[x] - dates[e]).days
        out.append((dates[e], side, side * g, side * g - 0.9 - 1.9 * nights, v))
    return pd.DataFrame(out, columns=["d", "side", "gross", "net", "z"])
def uncond(close, lo, hi):
    r = (close.shift(-H) / close - 1) * 1e4; r = r[(r.index >= lo) & (r.index < hi)].dropna(); return r.mean()
def stat(x):
    return f"n {len(x):3d} net {x.net.mean():+7.1f} hit {100*(x.net>0).mean():3.0f}% t {x.net.mean()/x.net.std()*np.sqrt(len(x)) if len(x)>2 and x.net.std()>0 else 0:5.2f} worst {x.net.min():+7.0f}" if len(x) else "n 0"
periods = {"TRAIN": (pd.Timestamp("2018-01-01"), T0), "TEST": (T0, T2), "TESTa": (T0, T1), "TESTb": (T1, T2)}
print("=== PART A ===")
res = {}
for name, (sg, ix) in {"ALL->SPX": ("ALL", "SPX"), "SPY->SPX": ("SPY", "SPX"), "QQQ->NDX": ("QQQ", "NDX"), "ALL->NDX": ("ALL", "NDX")}.items():
    for lab, sh in (("real", 0), ("placebo+10", 10)):
        tr = trades(ratio[sg], IDX[ix], sh); res[(name, lab)] = tr
        for leg, sd in (("SHORT(high z)", -1), ("LONG(low z)", 1)):
            for p, (lo, hi) in periods.items():
                x = tr[(tr.side == sd) & (tr.d >= lo) & (tr.d < hi)]
                if len(x) == 0: print(f"{name:9s} {lab:10s} {leg:14s} {p:6s} n 0"); continue
                ex = x.gross.mean() - sd * uncond(IDX[ix], lo, hi)
                print(f"{name:9s} {lab:10s} {leg:14s} {p:6s} {stat(x)} | gross {x.gross.mean():+7.1f} excess over drift {ex:+7.1f}")
# descriptive: rank correlation of z with next-5d return (entry t+1 close)
for name, (sg, ix) in {"ALL->SPX": ("ALL", "SPX")}.items():
    z = zs(ratio[sg]); c = IDX[ix]; fr = (c.shift(-H - 1) / c.shift(-1) - 1)
    d = pd.concat([z, fr], axis=1, keys=["z", "fr"]).dropna()
    for p, (lo, hi) in periods.items():
        q = d[(d.index >= lo) & (d.index < hi)]; print(f"corr(z, next 5d from t+1) {name} {p}: spearman {q.z.corr(q.fr, method='spearman'):+.3f} n {len(q)}")
print("\n=== PART B ===")
mem = pd.read_csv("data_stocks_sp500_membership.csv"); mem["s"] = pd.to_datetime(mem.start_date); mem["e"] = pd.to_datetime(mem.end_date)
sel2 = sel[sel.symbol.isin(set(mem.ticker))].copy(); sel2["r"] = sel2.short / sel2.total
R = sel2.pivot(index="date", columns="symbol", values="r"); V = sel2.pivot(index="date", columns="symbol", values="total")
Z = (R - R.rolling(W).mean().shift(1)) / R.rolling(W).std().shift(1); okv = V.rolling(W).mean().shift(1) >= 5e5
Z = Z.where(okv)
dates = Z.index; rows = []
cl = {}
for t in Z.columns:
    f = f"data_stocks/{t}.csv.gz"
    if os.path.exists(f):
        d = pd.read_csv(f, index_col=0, parse_dates=True); cl[t] = d.Close[~d.index.duplicated()]
C = pd.DataFrame(cl)
for k in range(W + 1, len(dates) - H - 2, H):
    d = dates[k]
    if d not in C.index: continue
    i = C.index.get_loc(d)
    if i + 1 + H >= len(C): continue
    zz = Z.loc[d].dropna()
    # point-in-time membership
    ok = [t for t in zz.index if ((mem.ticker == t) & (mem.s <= d) & (mem.e.isna() | (mem.e >= d))).any() and t in C.columns]
    zz = zz[ok]
    fr = (C.iloc[i + 1 + H][zz.index] / C.iloc[i + 1][zz.index] - 1) * 1e4; fr = fr.dropna(); zz = zz[fr.index]
    if len(zz) < 100: continue
    n = max(len(zz) // 10, 5); o = zz.sort_values()
    rows.append((d, fr[o.index[:n]].mean(), fr[o.index[-n:]].mean(), fr.mean(), len(zz)))
B = pd.DataFrame(rows, columns=["d", "low", "high", "mkt", "n"]).set_index("d")
B["spread"] = B.low - B.high
for p, (lo, hi) in periods.items():
    x = B[(B.index >= lo) & (B.index < hi)]
    if len(x) < 3: continue
    s = x.spread; print(f"{p:6s} periods {len(x):3d} LOW {x.low.mean():+6.1f} HIGH {x.high.mean():+6.1f} ALL {x.mkt.mean():+6.1f} | spread gross {s.mean():+6.1f} (t {s.mean()/s.std()*np.sqrt(len(s)):.2f}) net20 {s.mean()-20:+6.1f} | LOW-ALL {(x.low-x.mkt).mean():+6.1f}")
yy = B.assign(y=B.index.year).groupby("y").apply(lambda g: pd.Series({"n": len(g), "spread": g.spread.mean(), "low_minus_all": (g.low - g.mkt).mean()}))
print(yy.round(1)); print("years LOW beats ALL:", int((yy.low_minus_all > 0).sum()), "of", len(yy))
B.to_csv("runs/research/shortvol375_partB_periods.csv")
for k, v in res.items():
    if k[1] == "real": v.to_csv(f"runs/research/shortvol375_trades_{k[0].replace('->','_')}.csv", index=False)
