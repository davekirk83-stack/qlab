"""389A LOW-VOLATILITY ANOMALY on S&P 500 shares (Baker-Bradley-Wurgler 2011; Frazzini-Pedersen 2014), share account held in monthly steps.
RULES AND PASS MARKS FIXED BEFORE THE RUN (written 19 Dec 2026).

WHY (before testing): many investors cannot or will not borrow (pension funds, retail cash accounts, mutual funds with no leverage) but want more return,
so they buy the high-volatility, high-beta shares instead of levering the safe ones. That forced overpayment for "lottery-like" shares leaves them
priced too high and the dull shares priced too low. Fund managers measured against an index also gain from holding the volatile names (more upside to
show) and rarely hold the dull ones. The forced party is the leverage-constrained buyer. It is a published method not yet in our docs.
Known risk: it is a bet on dull shares, so it lags in a roaring tech-led bull (2020-26) and holds up in bears; the question is whether it MAKES MONEY
and how bad its worst stretch is, not only whether it beats the index.

RULES
  Universe: S&P 500 members on the formation date (data_stocks_sp500_membership.csv, point-in-time) with a US daily price file in data_stocks/.
  Formation: last trading day of each month, 2006-01 .. 2026-09 (needs 252 days of prices; holding = next 21 trading days to the next month end).
  Score: standard deviation of daily log returns over the 252 trading days to the formation date (min 240 observations). Lowest quintile = Q1.
  Portfolios equal weight: Q1 (lowest vol), Q5 (highest), UNI (all members). Hold to next formation date; names that leave the data (delisted) are
  carried at their last price (return so far kept), no extra penalty. Costs: 0.20% round trip charged on the fraction of Q1 names replaced each month.
  Prices are the file's adjusted Close (dividends included as the file has it).
  TRAIN formation 2006-2015, TEST 2016-2026 (TESTa 2016-2020, TESTb 2021-2026). Bears: 2008, 2022 reported.
PASS MARKS (verdict on TEST, TRAIN shown):
  M1 MONEY: Q1 net annual return > 0 in TRAIN, TEST, TESTa and TESTb.
  M2 SPECIFIC: Q1 minus UNI annual > 0 in TRAIN and TEST and in >= 60% of calendar years.
  M3 (info only): t of monthly Q1-UNI in TEST; worst peak-to-trough of Q1 against UNI in each period.
  Sensitivity (reported, not selected): 126-day vol window; beta-sorted instead of vol-sorted.
"""
import os, sys, numpy as np, pandas as pd
sys.path.insert(0, "src/engine")
mem = pd.read_csv("data_stocks_sp500_membership.csv"); mem["s"] = pd.to_datetime(mem.start_date); mem["e"] = pd.to_datetime(mem.end_date)
cl = {}
for t in sorted(set(mem.ticker)):
    f = f"data_stocks/{t}.csv.gz"
    if os.path.exists(f):
        d = pd.read_csv(f, index_col=0, parse_dates=True); cl[t] = d.Close[~d.index.duplicated()]
C = pd.DataFrame(cl).sort_index(); C = C[C.index >= "2004-06-01"]
print("stocks with prices", C.shape[1], "of", mem.ticker.nunique(), "| last", C.index[-1].date())
lr = np.log(C / C.shift(1)); mk = lr.mean(axis=1)
eom = list(C.groupby([C.index.year, C.index.month]).tail(1).index)
def members(d):
    m = mem[(mem.s <= d) & (mem.e.isna() | (mem.e >= d))].ticker
    return [t for t in m if t in C.columns]
def run(win, mode):
    rows = []; prevq = set()
    for k in range(len(eom) - 1):
        d, d2 = eom[k], eom[k + 1]
        if d < pd.Timestamp("2006-01-01") or d2 > C.index[-1]: continue
        i = C.index.get_loc(d); j = C.index.get_loc(d2)
        ms = members(d); w = lr.iloc[i - win + 1:i + 1][ms]
        ok = w.notna().sum() >= int(win * 0.95); ms = list(w.columns[ok]); w = w[ms]
        if len(ms) < 200: continue
        if mode == "vol": sc = w.std()
        else:
            m = mk.iloc[i - win + 1:i + 1]; sc = w.apply(lambda c: c.cov(m) / m.var())
        sc = sc.sort_values(); q = max(len(sc) // 5, 5); q1 = list(sc.index[:q]); q5 = list(sc.index[-q:])
        fr = (C.iloc[j] / C.iloc[i] - 1)
        # delisted before d2: price NaN at j -> use last valid price
        miss = fr[ms].isna()
        if miss.any():
            for t in fr[ms][miss].index:
                s = C[t].iloc[i:j + 1].dropna(); fr[t] = s.iloc[-1] / C[t].iloc[i] - 1 if len(s) else 0.0
        turn = len(set(q1) - prevq) / len(q1) if prevq else 1.0; prevq = set(q1)
        rows.append({"d": d, "n": len(ms), "q1": fr[q1].mean() - 0.002 * turn, "q5": fr[q5].mean(), "uni": fr[ms].mean(), "q1gross": fr[q1].mean()})
    return pd.DataFrame(rows).set_index("d")
def stats(x, col):
    r = x[col]; yrs = len(r) / 12
    ann = (1 + r).prod() ** (1 / yrs) - 1 if yrs > 0 else np.nan
    eq = (1 + r).cumprod(); dd = (eq / eq.cummax() - 1).min()
    return ann * 100, dd * 100
P = {"TRAIN": ("2006-01-01", "2016-01-01"), "TEST": ("2016-01-01", "2027-01-01"), "TESTa": ("2016-01-01", "2021-01-01"), "TESTb": ("2021-01-01", "2027-01-01"),
     "2008": ("2008-01-01", "2009-01-01"), "2022": ("2022-01-01", "2023-01-01"), "ALL": ("2006-01-01", "2027-01-01")}
def report(B, tag):
    print(f"\n=== {tag} ===  months {len(B)}")
    res = {}
    for lab, (a, b) in P.items():
        x = B[(B.index >= a) & (B.index < b)]
        if len(x) < 8: continue
        a1, d1 = stats(x, "q1"); a0, d0 = stats(x, "uni"); a5, d5 = stats(x, "q5")
        ex = x.q1 - x.uni; t = ex.mean() / ex.std() * np.sqrt(len(ex))
        res[lab] = (a1, a0, a1 - a0)
        print(f"{lab:6s} n{len(x):3d} | Q1 net {a1:+6.1f}%/yr worst {d1:6.1f}% | UNI {a0:+6.1f}% worst {d0:6.1f}% | Q5 {a5:+6.1f}% worst {d5:6.1f}% | Q1-UNI {a1-a0:+5.1f}/yr  t {t:5.2f}")
    y = (B.q1 - B.uni).groupby(B.index.year).sum() * 100
    print("Q1-UNI by calendar year (sum of monthly, pts):", y.round(1).to_dict()); print("years positive", int((y > 0).sum()), "of", len(y))
    m1 = all(res[k][0] > 0 for k in ("TRAIN", "TEST", "TESTa", "TESTb")); m2 = res["TRAIN"][2] > 0 and res["TEST"][2] > 0 and (y > 0).mean() >= 0.6
    print(f"M1 money {'PASS' if m1 else 'FAIL'} | M2 specific {'PASS' if m2 else 'FAIL'}")
    return m1, m2
if __name__ == "__main__":
    B = run(252, "vol"); B.to_csv("runs/research/lowvol389_periods.csv"); r1 = report(B, "PRIMARY: 252d volatility, Q1 low-vol")
    B2 = run(126, "vol"); report(B2, "SENS: 126d volatility")
    B3 = run(252, "beta"); report(B3, "SENS: 252d beta sort")
