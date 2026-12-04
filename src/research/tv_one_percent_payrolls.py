"""Doc 330/331 - TASC "One Percent A Week" as a MARGINAL case for DK's event rule (4 Dec 11:36-11:37). On clean QQQ bars it averages +10.9 bp a trade (monthly t 3.1,
9 of 11 years) but FAILS on the worst-year mark (2024 -523 against an average year of +475). The event check shows its positions that are still open into a payrolls
Friday lose heavily, and the payrolls effect has independent support (doc 331: confirmed on two unseen indices for intraday dip buying).
RULE VARIANT (fixed now): the published rule unchanged, but NO TRADE in a week that contains a US payrolls day (first Friday of the month). Known in advance.
VERDICT on markets where this strategy has never been run: S&P 500 and Wall Street (Dukascopy 1-minute, New York cash hours 09:30-16:00, 2020-Nov 2026), thresholds as
for QQQ (the 3x S&P and 3x Dow funds are the same construction: 1% / 0.5% / 1% on the 3x fund = one third of that on the index). Cost 1.5 bp + 1.9 bp per night.
Shown for reference (seen data, not a verdict): clean QQQ 2016-26 and Dukascopy US Tech 100 2020-26.
PASS (fixed now), for EACH unseen market, with the payroll-week sit-out: mean per trade > 0 AND t of monthly sums >= 2.0 AND >= 70% of calendar years positive AND the
worst year no worse than minus one average year. The sit-out counts as CONFIRMED only if payroll-week trades are worse than the others on both unseen markets."""
import glob, numpy as np, pandas as pd
bd = pd.bdate_range("2015-12-01", "2027-01-31"); NFPW = set(x.strftime("%G-%V") for x in bd if x.dayofweek == 4 and x.day <= 7)
def weekly(q):
    T = []
    for wk, g in q.groupby("wk", sort=True):
        O, H, L, C = g.open.values, g.high.values, g.low.values, g.close.values; D = g.day.values; n = len(g)
        if n < 390 * 3: continue
        lim = O[0] * (1 - 0.01 / 3); e = None; be = False; res = None
        for i in range(1, n):
            newday = D[i] != D[i - 1]
            if e is None:
                if L[i] <= lim: e = min(lim, O[i]) if newday else lim; d0 = D[i]; i0 = i; be = L[i] <= e * (1 - 0.005 / 3)
                continue
            tp = e * (1 + 0.01 / 3)
            if D[i] != d0 and newday and O[i] >= tp and not be: res = O[i]; break
            if be and H[i] >= e: res = max(e, O[i]) if newday and O[i] >= e else e; break
            if D[i] != d0 and H[i] >= tp: res = tp; break
            if L[i] <= e * (1 - 0.005 / 3): be = True
        if e is None: continue
        if res is None: res = C[-1]; i = n - 1
        T.append((g.index[i0], (res / e - 1) * 1e4 - 1.5 - 1.9 * (pd.Timestamp(D[i]) - pd.Timestamp(d0)).days, wk in NFPW))
    return pd.DataFrame(T, columns=["t0", "bp", "nfp_week"])
def prep(q):
    q.index = q.index.tz_convert("America/New_York"); mm = q.index.hour * 60 + q.index.minute; q = q[(mm >= 570) & (mm < 960) & (q.index.dayofweek < 5)].copy(); q["day"] = q.index.date
    n_ = q.groupby("day").size(); half = set(n_[n_ < 300].index); mm = q.index.hour * 60 + q.index.minute; q = q[~(q.day.isin(half) & (mm >= 780))].copy(); q["wk"] = q.index.strftime("%G-%V"); return q
def duk(pref):
    d = pd.concat([pd.read_csv(f, usecols=["ts", "open", "high", "low", "close"], parse_dates=["ts"]) for f in sorted(set(glob.glob(f"data_dukas/{pref}_*1m.csv.gz")) | set(glob.glob(f"data_dukas/{pref}_1m.csv.gz")))]).drop_duplicates("ts").set_index("ts").sort_index()
    d.index = pd.to_datetime(d.index, utc=True); return prep(d[d.index >= "2020-01-01"])
def show(T, lab, y0):
    y = T.groupby(T.t0.dt.year).bp.sum(); m = T.groupby(T.t0.dt.strftime("%Y-%m")).bp.sum().reindex(pd.period_range(f"{y0}-01", "2026-11", freq="M").strftime("%Y-%m"), fill_value=0.0); t = m.mean() / m.std() * np.sqrt(len(m))
    ok = (T.bp.mean() > 0) and (t >= 2.0) and ((y > 0).mean() >= 0.70) and (y.min() >= -y.mean())
    print(f"  {lab:24s} n {len(T):4d} win {np.mean(T.bp > 0) * 100:3.0f}% mean {T.bp.mean():+6.2f}bp sum {T.bp.sum():+6.0f} monthly t {t:5.2f} years+ {(y > 0).sum()}/{len(y)} worst {y.min():+.0f} avg {y.mean():+.0f} by year {y.round(0).astype(int).tolist()} -> {'PASS' if ok else 'FAIL'}"); return ok
qq = pd.read_csv("data_alpaca/QQQ_1m.csv.gz", parse_dates=["ts"]).drop_duplicates("ts").set_index("ts").sort_index(); qq.index = pd.to_datetime(qq.index, utc=True); qq = prep(qq[qq.index >= "2016-01-01"])
res = {}
for nm, q, y0 in (("S&P 500 (UNSEEN)", duk("USA500IDXUSD"), 2020), ("Wall Street (UNSEEN)", duk("USA30IDXUSD"), 2020), ("US Tech 100, Dukascopy (reference)", duk("USATECHIDXUSD"), 2020), ("QQQ clean 2016-26 (reference)", qq, 2016)):
    T = weekly(q); print(f"\n== {nm}"); show(T, "as published", y0); ok = show(T[~T.nfp_week], "no payroll weeks", y0); a, b = T[T.nfp_week], T[~T.nfp_week]
    print(f"  payroll-week trades n {len(a)} mean {a.bp.mean():+.1f}bp | other weeks n {len(b)} mean {b.bp.mean():+.1f}bp"); res[nm] = (ok, a.bp.mean() < b.bp.mean())
u = [v for k, v in res.items() if "UNSEEN" in k]
print("\nPRE-REGISTERED VERDICT (both unseen markets pass with the payroll-week sit-out):", "PASS" if all(x[0] for x in u) else "FAIL", "| sit-out confirmed on both unseen markets:", "YES" if all(x[1] for x in u) else "NO")
