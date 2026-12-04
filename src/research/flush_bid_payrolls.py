"""Doc 331 - FLUSH-BID book with a PAYROLLS SIT-OUT, tested on markets where the rule has never been run (DK 4 Dec 11:36-11:37: test whether missing high-volatility
events improves a strategy; "It may be the difference between a pass and a fail for marginal cases").
Found on US Tech 100 (doc 329 trades, by looking): positions opened on a payrolls day or in the two trading days before it averaged -28.8 bp against +13.5 bp for the
rest, worse in both halves of 2020-26. That is a result of looking, so it is NOT a verdict. The verdict is this run on unseen markets.
RULE (fixed now): exactly src/research/flush_bid_nq.py (same code path, including its 600-minute minimum for the 24 h window), with two changes:
  1. SIT-OUT: no new position on a US payrolls day (first Friday of the month) or on the two trading days before it (New York date of the entry).
  2. Funding charged for every calendar night held (the checker's correction in doc 329), 1.9 bp per night on what is held.
MARKETS (Dukascopy 1-minute, 2020-Nov 2026): S&P 500 (USA500IDXUSD) and Wall Street (USA30IDXUSD) = UNSEEN, the verdict; US Tech 100 shown for reference only.
PASS (fixed now), for EACH unseen market with the sit-out: mean per position > 0 AND t of monthly sums >= 2.0 AND >= 5 of 7 calendar years positive AND the worst
year no worse than minus one average year. Also shown, same markets without the sit-out, so the size of the sit-out's effect can be read off.
The sit-out counts as CONFIRMED only if, on both unseen markets, the sat-out trades are worse than the kept ones."""
import glob, sys, numpy as np, pandas as pd
bdays = pd.bdate_range("2019-12-01", "2027-01-31"); pos_ = {x.date(): i for i, x in enumerate(bdays)}; NFP = set(x.date() for x in bdays if x.dayofweek == 4 and x.day <= 7)
near_nfp = lambda dd: (pos_.get(dd) is not None) and any(bdays[j].date() in NFP for j in range(pos_[dd], min(pos_[dd] + 3, len(bdays))))
def run(pref):
    fs = sorted(set(glob.glob(f"data_dukas/{pref}_*1m.csv.gz")) | set(glob.glob(f"data_dukas/{pref}_1m.csv.gz")))
    d = pd.concat([pd.read_csv(f, usecols=["ts", "open", "high", "low", "close"], parse_dates=["ts"]) for f in fs]).drop_duplicates("ts").set_index("ts").sort_index(); d.index = pd.to_datetime(d.index, utc=True)
    d = d[d.index >= "2019-11-15"]; g = d.reindex(pd.date_range(d.index[0], d.index[-1], freq="1min")); real = g.close.notna().values
    ref = g.close.ffill(); hi24 = g.high.rolling(1440, min_periods=600).max().shift(1); lo24 = g.low.rolling(1440, min_periods=600).min().shift(1); rng = (hi24 / lo24 - 1)
    samp = rng[(g.index.hour == 21) & (g.index.minute == 0)].dropna(); R = samp.rolling(20, min_periods=15).median().shift(1).reindex(g.index, method="ffill").values
    ny = g.index.tz_convert("America/New_York"); mm = np.asarray(ny.hour * 60 + ny.minute); days = np.array(ny.date); wk = np.asarray(ny.dayofweek < 5); dnum = np.cumsum(np.r_[0, (days[1:] != days[:-1]) & wk[1:]])
    c = g.close.values; chg24 = c / ref.shift(1440).values - 1
    sig = real & np.isfinite(R) & (chg24 <= -R) & (c <= (lo24 + (hi24 - lo24) / 7).values) & ~np.isin(g.index.hour, (21, 22, 23)) & wk
    O, H, L, C = g.open.values, g.high.values, g.low.values, g.close.values; idx = g.index; N = len(g); out = {}
    for sit in (False, True):
        T = []; busy = -1
        for i in np.where(sig)[0]:
            if i <= busy or i + 1 >= N or not real[i + 1]: continue
            if sit and near_nfp(days[i + 1]): continue
            r = R[i]; e0 = O[i + 1]; q = 0.25; cost = q * e0; bids = [e0 * (1 - k * r) for k in (0.10, 0.20, 0.30)]; sold = 0.0; proceeds = 0.0; exl = [0.25, 0.45, 0.65]; nn = 0.0; res = None; prevday = idx[i + 1].normalize()
            for j in range(i + 1, min(i + 1 + 1440 * 6, N)):
                if not real[j]: continue
                filled = False
                if j - (i + 1) <= 120:
                    for b in list(bids):
                        if L[j] <= b and j > i + 1: f = min(b, O[j]); q += 0.25; cost += 0.25 * f; bids.remove(b); filled = True
                total = q + sold; avg = cost / total
                dn = (idx[j].normalize() - prevday).days
                if dn > 0: nn += q * dn; prevday = idx[j].normalize()                       # every calendar night held (UTC date change), on what is held
                if L[j] <= avg * (1 - 1.5 * r): f = min(avg * (1 - 1.5 * r), O[j]); proceeds += q * f; sold += q; q = 0.0; res = "stop"
                elif not filled:
                    for x in list(exl):
                        lvl = avg * (1 + x * r)
                        if H[j] >= lvl and q > 1e-9 and j > i + 1: s_ = min(total / 3, q); proceeds += s_ * max(lvl, O[j]); sold += s_; q -= s_; exl.remove(x)
                if q <= 1e-9: res = res or "targets"; break
                if dnum[j] - dnum[i + 1] >= 2 and mm[j] >= 955 and wk[j]: proceeds += q * C[j]; sold += q; q = 0.0; res = "time"; break
            if res is None or q > 1e-9: continue
            T.append((idx[i + 1], idx[j], (proceeds - cost) / e0 * 1e4 - 2 * sold - 1.9 * nn, res, near_nfp(days[i + 1]))); busy = j
        out[sit] = pd.DataFrame(T, columns=["t0", "t1", "bp", "how", "near_nfp"])
    return out
def show(T, lab):
    y = T.groupby(T.t0.dt.year).bp.sum().reindex(range(2020, 2027), fill_value=0.0); m = T.groupby(T.t0.dt.strftime("%Y-%m")).bp.sum().reindex(pd.period_range("2020-01", "2026-11", freq="M").strftime("%Y-%m"), fill_value=0.0)
    t = m.mean() / m.std() * np.sqrt(len(m)); ok = (T.bp.mean() > 0) and (t >= 2.0) and ((y > 0).sum() >= 5) and (y.min() >= -y.mean())
    print(f"  {lab:22s} n {len(T):4d} win {np.mean(T.bp > 0) * 100:3.0f}% mean {T.bp.mean():+6.2f}bp sum {T.bp.sum():+6.0f} monthly t {t:5.2f} years+ {(y > 0).sum()}/7 by year {y.round(0).astype(int).tolist()} -> {'PASS' if ok else 'FAIL'}"); return ok
res = {}
for nm, pref in (("S&P 500 (UNSEEN)", "USA500IDXUSD"), ("Wall Street (UNSEEN)", "USA30IDXUSD"), ("US Tech 100 (reference, seen)", "USATECHIDXUSD")):
    o = run(pref); print(f"\n== {nm}"); show(o[False], "no sit-out"); ok = show(o[True], "payrolls sit-out"); b = o[False]; a, r_ = b[b.near_nfp], b[~b.near_nfp]
    print(f"  in the no-sit-out run: trades near payrolls n {len(a)} mean {a.bp.mean():+.1f}bp | others n {len(r_)} mean {r_.bp.mean():+.1f}bp"); res[nm] = (ok, a.bp.mean() < r_.bp.mean()); o[True].to_csv(f"runs/research/flush_bid_payrolls_{pref}.csv", index=False)
u = [v for k, v in res.items() if "UNSEEN" in k]
print("\nPRE-REGISTERED VERDICT (both unseen markets pass with the sit-out):", "PASS" if all(x[0] for x in u) else "FAIL", "| sit-out effect confirmed on both unseen markets:", "YES" if all(x[1] for x in u) else "NO")
