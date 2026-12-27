"""Checker 484 - independent rebuild of the IBS volatility-state split (daily files). Own code, nothing imported from src/."""
import numpy as np, pandas as pd, sys
R = "/home/claude/qlab/"
OUT = []
def P(*a):
    s = " ".join(str(x) for x in a); print(s); OUT.append(s)

def load(m):
    d = pd.read_csv(R + f"data_daily/{m}.csv", index_col=0)
    d.index = pd.to_datetime(d.index, utc=True).tz_convert(None).normalize()
    d = d[~d.index.duplicated()].sort_index().dropna()
    return d

def prep(d, wilder=False):
    d = d.copy()
    pc = d.close.shift(1)
    tr = pd.concat([d.high - d.low, (d.high - pc).abs(), (d.low - pc).abs()], axis=1).max(axis=1)
    d["atr"] = tr.ewm(alpha=1 / 20, adjust=False, min_periods=20).mean() if wilder else tr.rolling(20).mean()
    d["atrp"] = d.atr / d.close * 100
    med = d.atrp.rolling(252).median().shift(1)
    d["hi"] = np.where(med.notna() & d.atrp.notna(), d.atrp > med, np.nan)
    d["med"] = med
    rng = d.high - d.low
    d["ibs"] = np.where(rng > 0, (d.close - d.low) / rng, 0.5)
    return d

def ibs_trades(d, m, cost=0.04, night=0.025, thr=0.2, hold=5, k=5.0):
    o, h, l, c, a, ibs = (d[x].values for x in ("open", "high", "low", "close", "atr", "ibs"))
    idx = d.index; n = len(d); rows = []; i = 21
    while i < n - 1:
        if ibs[i] < thr and not np.isnan(a[i]):
            e = c[i]; stop = e - k * a[i]; x = None; why = ""
            for j in range(i + 1, min(i + hold, n - 1) + 1):
                if o[j] <= stop: x, why = o[j], "gap"; break
                if l[j] <= stop: x, why = stop, "stop"; break
                if c[j] > h[j - 1]: x, why = c[j], "exit"; break
                if j == i + hold: x, why = c[j], "time"; break
            if x is None:
                break
            nights = (idx[j] - idx[i]).days
            rows.append(dict(m=m, t=idx[i], tx=idx[j], gross=(x / e - 1) * 100, net=(x / e - 1) * 100 - cost - night * nights,
                             nights=nights, why=why, atrp=d.atrp.values[i], hi=d.hi.values[i], hi_prev=d.hi.values[i - 1],
                             atrp_prev=d.atrp.values[i - 1], med=d.med.values[i]))
            i = j  # one position at a time; may re-enter on the exit close
            # do not allow entering on the same bar as exit? exit close > prior high cannot be bottom-20%, but stop/time exits could be
            if why in ("gap", "stop", "time") and ibs[j] < thr:
                continue
            i = j
        else:
            i += 1
    return pd.DataFrame(rows)

def tstat(x):
    x = np.asarray(x, float); return x.mean() / x.std(ddof=1) * np.sqrt(len(x)) if len(x) > 5 else np.nan
def f(g, col="net"):
    return f"n {len(g):4d} {g[col].mean():+.3f} (t {tstat(g[col]):+.1f})" if len(g) > 5 else f"n {len(g):4d}"

def cluster_diff(X, col="net", by="month", hicol="hi"):
    """OLS of col on hi dummy, cluster-robust SE (clusters = entry month or entry date)."""
    X = X.dropna(subset=[hicol]); y = X[col].values.astype(float); h = X[hicol].values.astype(float)
    g = (X.t.dt.to_period("M").astype(str) if by == "month" else X.t.astype(str)).values
    A = np.column_stack([np.ones(len(y)), h]); b = np.linalg.lstsq(A, y, rcond=None)[0]; u = y - A @ b
    bread = np.linalg.inv(A.T @ A); meat = np.zeros((2, 2))
    for _, ix in pd.Series(np.arange(len(y))).groupby(g):
        s = A[ix.values].T @ u[ix.values]; meat += np.outer(s, s)
    G = len(set(g)); adj = G / (G - 1) * (len(y) - 1) / (len(y) - 2)
    V = bread @ meat @ bread * adj
    return b[1], b[1] / np.sqrt(V[1, 1]), G

def boot_diff(X, col="net", B=5000, seed=1):
    """cluster bootstrap by entry month: CI of high-minus-low and share of draws <= 0."""
    X = X.dropna(subset=["hi"]); rng = np.random.default_rng(seed)
    g = X.t.dt.to_period("M").astype(str); grp = X.groupby(g.values)
    sh = grp.apply(lambda q: q.loc[q.hi == 1, col].sum()).values; nh = grp.apply(lambda q: (q.hi == 1).sum()).values
    sl = grp.apply(lambda q: q.loc[q.hi == 0, col].sum()).values; nl = grp.apply(lambda q: (q.hi == 0).sum()).values
    G = len(sh); ix = rng.integers(0, G, (B, G))
    dd = sh[ix].sum(1) / np.maximum(nh[ix].sum(1), 1) - sl[ix].sum(1) / np.maximum(nl[ix].sum(1), 1)
    return np.percentile(dd, [2.5, 50, 97.5]), (dd <= 0).mean()

def shift_perm(X, D, col="net", B=4000, seed=2, lo="2010-01-01", hi_end="2027-01-01"):
    """Permutation that keeps the clustering: slide the whole high/low state calendar by a random number of days (same shift for all markets)
    and re-tag the unchanged trades. p = share of shifts with a difference at least as large as the real one."""
    rng = np.random.default_rng(seed); X = X.dropna(subset=["hi"])
    real = X.loc[X.hi == 1, col].mean() - X.loc[X.hi == 0, col].mean()
    pos = {}; st = {}
    for m, d in D.items():
        s = d.hi[(d.index >= lo) & (d.index < hi_end)].dropna(); st[m] = s.values
        pos[m] = s.index.get_indexer(X.t[X.m == m])
    n = min(len(v) for v in st.values()); cnt = 0; dd = []
    v = {m: X.loc[X.m == m, col].values for m in D}
    for _ in range(B):
        k = rng.integers(40, n - 40); hs = []; vs = []
        for m in D:
            p = pos[m]; ok = p >= 0
            hs.append(st[m][(p[ok] + k) % len(st[m])]); vs.append(v[m][ok])
        hs = np.concatenate(hs); vs = np.concatenate(vs)
        dd.append(vs[hs == 1].mean() - vs[hs == 0].mean())
    dd = np.array(dd)
    return real, (dd >= real).mean(), (np.abs(dd - dd.mean()) >= abs(real - dd.mean())).mean(), dd.std()

def simple_perm(X, col="net", B=10000, seed=3):
    X = X.dropna(subset=["hi"]); rng = np.random.default_rng(seed); y = X[col].values; h = X.hi.values.astype(bool)
    real = y[h].mean() - y[~h].mean(); c = 0
    for _ in range(B):
        hp = rng.permutation(h); c += (y[hp].mean() - y[~hp].mean()) >= real
    return c / B

def maxdd(s):
    c = np.cumsum(s); return float((c - np.maximum.accumulate(np.concatenate([[0], c]))[1:]).min()) if len(c) else 0.0

if __name__ == "__main__":
    MK = ["SPX", "NDX", "RUT"]
    for wil in (False, True):
        D = {m: prep(load(m), wil) for m in MK}
        T = pd.concat([ibs_trades(D[m], m) for m in MK]).reset_index(drop=True)
        T = T.dropna(subset=["hi"])
        P(f"\n################ ATR(20) = {'Wilder smoothing' if wil else 'simple 20-day mean of true range'} ################")
        for lab, lo, hi_ in (("2010-2026 (the claim)", "2010-01-01", "2027-01-01"), ("2001-2009 (UNSEEN decade; 2000 is warm-up)", "2000-01-01", "2010-01-01")):
            X = T[(T.t >= lo) & (T.t < hi_)].copy()
            P(f"\n== 1. TABLE  {lab}: net % a trade, state at the signal close ==")
            for m in MK + ["POOLED"]:
                G = X if m == "POOLED" else X[X.m == m]; H, L = G[G.hi == 1], G[G.hi == 0]
                extra = ""
                if lo == "2010-01-01":
                    a = G.t < "2019-01-01"
                    extra = f" | 2010-18 {G[a & (G.hi == 1)].net.mean():+.3f} / {G[a & (G.hi == 0)].net.mean():+.3f} | 2019-26 {G[~a & (G.hi == 1)].net.mean():+.3f} / {G[~a & (G.hi == 0)].net.mean():+.3f}"
                else:
                    a = G.t < "2005-07-01"
                    extra = f" | 2001-mid05 {G[a & (G.hi == 1)].net.mean():+.3f} / {G[a & (G.hi == 0)].net.mean():+.3f} | mid05-09 {G[~a & (G.hi == 1)].net.mean():+.3f} / {G[~a & (G.hi == 0)].net.mean():+.3f}"
                P(f"{m:7s} HIGH {f(H)}   LOW {f(L)}   diff {H.net.mean() - L.net.mean():+.3f}{extra}")
            # 2. look-ahead
            P(f"-- 2. state as of the PREVIOUS close ({lab}) --")
            flips = (X.hi != X.hi_prev) & X.hi_prev.notna()
            for m in MK + ["POOLED"]:
                G = X if m == "POOLED" else X[X.m == m]; G = G.dropna(subset=["hi_prev"]); H, L = G[G.hi_prev == 1], G[G.hi_prev == 0]
                P(f"{m:7s} HIGH {f(H)}   LOW {f(L)}   diff {H.net.mean() - L.net.mean():+.3f}")
            P(f"   trades whose state changes when the previous close is used: {int(flips.sum())} of {len(X)} ({flips.mean() * 100:.1f}%)")
            # 3. significance
            P(f"-- 3. is the difference real? ({lab}) --")
            for m in MK + ["POOLED", "ex-RUT", "ex-NDX", "ex-SPX"]:
                G = X if m == "POOLED" else (X[X.m != m[3:]] if m.startswith("ex-") else X[X.m == m])
                H, L = G[G.hi == 1], G[G.hi == 0]; d0 = H.net.mean() - L.net.mean()
                se = np.sqrt(H.net.var(ddof=1) / len(H) + L.net.var(ddof=1) / len(L))
                bm, tm, Gm = cluster_diff(G, by="month"); bd, td, Gd = cluster_diff(G, by="date")
                ci, pb = boot_diff(G)
                P(f"{m:7s} diff {d0:+.3f}  plain Welch t {d0 / se:+.2f} | clustered by month t {tm:+.2f} ({Gm} months) | by entry date t {td:+.2f} ({Gd} dates) | month-bootstrap 95% CI [{ci[0]:+.2f}, {ci[2]:+.2f}], share of draws <= 0: {pb:.3f}")
            pp = simple_perm(X)
            real, p1, p2, sd = shift_perm(X, D, lo=lo, hi_end=hi_)
            P(f"   POOLED permutation: shuffle labels trade by trade p(one-sided) {pp:.3f}; slide the state calendar (keeps bunching) p one-sided {p1:.3f}, two-sided {p2:.3f} (null sd of diff {sd:.3f})")
            Dx = {m: D[m] for m in ("SPX", "NDX")}; real, p1, p2, sd = shift_perm(X[X.m != "RUT"], Dx, lo=lo, hi_end=hi_)
            P(f"   ex-Russell slide-calendar permutation: diff {real:+.3f}, p one-sided {p1:.3f}")
            # medians / win rate
            H, L = X[X.hi == 1], X[X.hi == 0]
            P(f"   POOLED median net: HIGH {H.net.median():+.3f} LOW {L.net.median():+.3f}; win rate HIGH {(H.net > 0).mean() * 100:.1f}% LOW {(L.net > 0).mean() * 100:.1f}%; std HIGH {H.net.std():.2f} LOW {L.net.std():.2f}; mean ATR% HIGH {H.atrp.mean():.2f} LOW {L.atrp.mean():.2f}")
            P(f"   exits: stop/gap HIGH {(H.why.isin(['stop', 'gap'])).sum()} LOW {(L.why.isin(['stop', 'gap'])).sum()}; worst trade HIGH {H.net.min():+.1f} LOW {L.net.min():+.1f}; avg nights HIGH {H.nights.mean():.2f} LOW {L.nights.mean():.2f}")
            # 4. risk units
            P(f"-- 4. per unit of risk ({lab}) --   R = net / ATR% at entry")
            X["R"] = X.net / X.atrp
            for m in MK + ["POOLED"]:
                G = X if m == "POOLED" else X[X.m == m]; H, L = G[G.hi == 1], G[G.hi == 0]
                bm, tm, _ = cluster_diff(G, col="R")
                P(f"{m:7s} R a trade HIGH {H.R.mean():+.3f} (t {tstat(H.R):+.1f}) LOW {L.R.mean():+.3f} (t {tstat(L.R):+.1f}) diff {bm:+.3f} month-clustered t {tm:+.2f} | mean/std of net: HIGH {H.net.mean() / H.net.std():+.3f} LOW {L.net.mean() / L.net.std():+.3f}")
            ci, pb = boot_diff(X, col="R"); P(f"   POOLED R diff month-bootstrap 95% CI [{ci[0]:+.3f}, {ci[2]:+.3f}], share <= 0: {pb:.3f}")
            # ATR% quintiles (is it a smooth 'more vol more pay'?)
            q = pd.qcut(X.atrp, 5, labels=False)
            P("   by quintile of ATR% at entry (pooled): " + "; ".join(f"Q{k + 1} atr {X.atrp[q == k].mean():.2f} net {X.net[q == k].mean():+.3f} R {X.R[q == k].mean():+.3f}" for k in range(5)))
            # sizing
            P(f"-- 4b. sizing rules ({lab}); trades ordered by exit date; all in 'sum of net %' of one unit --")
            X = X.sort_values(["tx", "m"]).reset_index(drop=True); X["y"] = X.t.dt.year
            rp_c = (X.med / X.atrp)                       # causal risk parity: own 252-day median ATR% / today's ATR%
            rp_i = (1 / X.atrp) / (1 / X.atrp).mean()    # in-sample normalised 1/ATR%
            target = X.atrp.median()
            W = {"flat 1": np.ones(len(X)), "1.5 HIGH / 0.5 LOW": np.where(X.hi == 1, 1.5, 0.5), "OPPOSITE 0.5 HIGH / 1.5 LOW": np.where(X.hi == 1, 0.5, 1.5),
                 "risk parity (median ATR% / ATR%, causal)": rp_c.values, "risk parity (1/ATR%, mean stake 1)": rp_i.values}
            ny = X.y.nunique()
            for k, w in W.items():
                s = X.net.values * w; y = pd.Series(s).groupby(X.y.values).sum()
                halves = ""
                if lo == "2010-01-01":
                    a = (X.t < "2019-01-01").values; halves = f"a year 2010-18 {s[a].sum() / 9:+5.1f}, 2019-26 {s[~a].sum() / 8:+5.1f}; "
                risk = (np.abs(w) * X.atrp.values)
                P(f"   {k:42s}: {halves}total {s.sum():+6.1f}; avg stake {w.mean():.2f}; yearly mean {y.mean():+5.1f} sd {y.std():5.1f} ratio {y.mean() / y.std():.2f}; worst year {y.min():+6.1f} ({int(y.idxmin())}); losing years {(y < 0).sum()}/{len(y)}; max drawdown {maxdd(s):+6.1f}; total/maxDD {s.sum() / -maxdd(s):.1f}; worst trade {s.min():+5.1f}; per-trade mean/std {s.mean() / s.std():.3f}")
        if wil:
            T.to_csv(R + "runs/research/checker484/trades_daily.csv", index=False)
    open(R + "runs/research/checker484/out_daily.txt", "w").write("\n".join(OUT) + "\n")
