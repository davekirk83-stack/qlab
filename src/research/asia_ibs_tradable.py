"""Doc 483 (27 Dec 2026) - the Asian dip rule as it would really be dealt, on years it has not seen.  FIXED BEFORE THE RUN.
Docs 479 and checker 479: IBS in high volatility on Japan and Hong Kong was positive on daily cash-index bars in every period, but unproven; rebuilt on minute data
for 2020-26 it made +0.15% a trade (t 0.75). Minute data for 2013-2019 has now been pulled (Dukascopy 1-minute CFD, free) and has never been looked at.
RULE, each market on its own CFD minute series (data_dukas/JPNIDXJPY_*, HKGIDXHKD_*):
 - cash session in UTC: Tokyo 00:00-06:00 (06:30 from 5 Nov 2024), Hong Kong 01:30-08:00. DECISION 15 minutes before the cash close, at the last price then.
 - IBS = (price - session low so far) / (session high so far - session low so far). Signal if below 0.20.
 - only in HIGH volatility: on the Yahoo daily file, ATR(20)/close at the PREVIOUS day's close above its median of the 252 days before that (known the day before).
 - buy at the decision price. Each later day at the decision minute: sell if the price is above the previous day's full-session high, or on the 5th day.
 - stop 5 x ATR(20) below entry, ATR from the CFD's own full-session bars up to the day before entry; checked on every minute low; gap through -> that minute's open.
 - one position at a time per market. Cost 0.04% a round trip + 0.025% a calendar night.
 - a day counts only if the session has at least 120 one-minute bars before the decision and a print within 3 minutes of it.
PERIODS: 2013-2019 (unseen), 2020-Nov 2026 (seen by checker 479: +0.15% a trade).
PASS: Japan + Hong Kong pooled, net a trade positive on 2013-19 with t of at least 2.0, and positive on 2020-26. Then it is a demo candidate needing a job at the Asian closes.
Shown beside, not judged: low-volatility trades, the bottom-10% version, each market alone, by year."""
import glob, numpy as np, pandas as pd
out = []
def P(*a):
    s = " ".join(str(x) for x in a); print(s); out.append(s)
CFG = {"Japan 225": ("data_dukas/JPNIDXJPY_*1m.csv.gz", "N225", lambda d: (0, 0), lambda d: (6, 30) if d >= pd.Timestamp("2024-11-05") else (6, 0)),
       "Hong Kong": ("data_dukas/HKGIDXHKD_*1m.csv.gz", "HSI", lambda d: (1, 30), lambda d: (8, 0))}
def daily_state(name):
    d = pd.read_csv(f"data_daily/{name}.csv", index_col=0); d.index = pd.to_datetime(d.index, utc=True).tz_convert(None).normalize(); d = d[~d.index.duplicated()].dropna(); d = d[d.close > 0]
    tr = np.maximum(d.high - d.low, np.maximum((d.high - d.close.shift()).abs(), (d.low - d.close.shift()).abs())); st = tr.rolling(20).mean() / d.close; hi = (st > st.rolling(252).median().shift(1)); return hi.shift(1)   # as known the day before
def build(pat, ses, clo):
    fs = [f for f in sorted(glob.glob(pat)) if "fill" not in f] + [f for f in sorted(glob.glob(pat)) if "fill" in f]
    M = pd.concat([pd.read_csv(f, usecols=["ts", "open", "high", "low", "close"]) for f in fs]); M["ts"] = pd.to_datetime(M.ts, utc=True).dt.tz_localize(None); M = M.drop_duplicates("ts").sort_values("ts").reset_index(drop=True)
    ts = M.ts.values.astype("datetime64[m]").astype("int64"); O, H, L, C = (M[k].values.astype(float) for k in ("open", "high", "low", "close")); rows = []
    for day in pd.bdate_range(M.ts.iloc[0].normalize(), M.ts.iloc[-1].normalize()):
        base = int(day.value // 60_000_000_000); s = base + ses(day)[0] * 60 + ses(day)[1]; c = base + clo(day)[0] * 60 + clo(day)[1]; dec = c - 15
        a, b, z = np.searchsorted(ts, s), np.searchsorted(ts, dec), np.searchsorted(ts, c)
        if b - a < 120 or ts[b - 1] < dec - 3: continue
        p = C[b - 1]; z = max(z, b); rows.append((day, b - 1, p, max(H[a:b].max(), p), min(L[a:b].min(), p), H[a:z].max(), L[a:z].min(), C[z - 1]))
    D = pd.DataFrame(rows, columns=["day", "k", "p", "hi_d", "lo_d", "hi_s", "lo_s", "cl_s"]).set_index("day")
    D["ibs"] = np.where(D.hi_d > D.lo_d, (D.p - D.lo_d) / (D.hi_d - D.lo_d), 0.5); pc = D.cl_s.shift(1)
    tr = pd.concat([D.hi_s - D.lo_s, (D.hi_s - pc).abs(), (D.lo_s - pc).abs()], axis=1).max(axis=1); D["atr_prev"] = tr.rolling(20).mean().shift(1); return D, (O, L)
def trades(D, OL, thr):
    O, L = OL; idx = D.index; p, k, his, s, atr, hv = D.p.values, D.k.values, D.hi_s.values, D.ibs.values, D.atr_prev.values, D.hv.values; T = []; i = 21; n = len(D)
    while i < n - 1:
        if not s[i] < thr or np.isnan(atr[i]) or hv[i] != hv[i]: i += 1; continue
        e = p[i]; st = e - 5 * atr[i]; j = i + 1; held = 0; x = None
        while j < n:
            a, b = k[j - 1] + 1, k[j] + 1; lo = L[a:b]
            if lo.min() <= st: q = a + int(np.argmax(lo <= st)); x = O[q] if O[q] <= st else st; break
            held += 1
            if p[j] > his[j - 1] or held >= 5: x = p[j]; break
            j += 1
        if x is None: break
        ng = (idx[j] - idx[i]).days; T.append((idx[i], 100 * (x / e - 1) - 0.04 - 0.025 * ng, bool(hv[i]))); i = j + 1
    return pd.DataFrame(T, columns=["t", "net", "hi"])
tt = lambda g: g.net.mean() / g.net.std() * np.sqrt(len(g)) if len(g) > 5 else np.nan; f = lambda g: f"n {len(g):3d} {g.net.mean():+.3f}% (t {tt(g):+.1f})" if len(g) > 5 else f"n {len(g)}"
PER = (("2013-19 (unseen)", "2013-03-01", "2020-01-01"), ("2020-26", "2020-01-01", "2027-01-01")); R = {}
for m, (pat, yn, ses, clo) in CFG.items():
    D, OL = build(pat, ses, clo); D["hv"] = daily_state(yn).reindex(D.index).astype(float); P(f"{m}: {len(D)} usable days {D.index[0].date()} to {D.index[-1].date()}; by year {D.groupby(D.index.year).size().to_dict()}")
    for thr in (0.20, 0.10): R[(m, thr)] = trades(D, OL, thr).assign(m=m)
for thr, lab in ((0.20, "IBS below 0.20 (the registered rule)"), (0.10, "IBS below 0.10 (shown only)")):
    P(f"\n{lab}: net a trade")
    for m in list(CFG) + ["POOLED"]:
        X = pd.concat([R[(k, thr)] for k in CFG]) if m == "POOLED" else R[(m, thr)]
        P(f"  {m:10s} " + " | ".join(f"{nm}: HIGH vol {f(X[(X.t >= a) & (X.t < z) & X.hi])}; low vol {f(X[(X.t >= a) & (X.t < z) & ~X.hi])}" for nm, a, z in PER))
X = pd.concat([R[(k, 0.20)] for k in CFG]); X = X[X.hi]; u = X[(X.t >= "2013-03-01") & (X.t < "2020-01-01")]; s2 = X[X.t >= "2020-01-01"]
P(f"\nby year, registered rule, high volatility, pooled (sum of net %, trades): " + ", ".join(f"{y} {g.net.sum():+.1f} ({len(g)})" for y, g in X.groupby(X.t.dt.year)))
ok = u.net.mean() > 0 and tt(u) >= 2.0 and s2.net.mean() > 0
P(f"PASS: {ok}  (2013-19 pooled {f(u)}; 2020-26 pooled {f(s2)})"); X.to_csv("runs/research/asia_ibs_tradable_trades.csv", index=False)
open("runs/research/asia_ibs_tradable.txt", "w").write("\n".join(out) + "\n")
