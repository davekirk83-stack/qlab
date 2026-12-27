"""Checker 484 - IBS as dealt at 15:40 New York on Dukascopy minute CFD data 2020-2026. Own code."""
import numpy as np, pandas as pd, glob, sys
sys.path.insert(0, "/home/claude/qlab/runs/research/checker484")
from chk_daily import load, prep, tstat, cluster_diff, boot_diff   # my own checker module, not the code under test
R = "/home/claude/qlab/"
OUT = []
def P(*a):
    s = " ".join(str(x) for x in a); print(s); OUT.append(s)

def minute(sym):
    fs = sorted(glob.glob(R + f"data_dukas/{sym}_*1m.csv.gz"))
    d = pd.concat([pd.read_csv(f, usecols=["ts", "open", "high", "low", "close"], parse_dates=["ts"]) for f in fs])
    d = d.drop_duplicates("ts").sort_values("ts").reset_index(drop=True)
    ny = d.ts.dt.tz_localize("UTC").dt.tz_convert("America/New_York").dt.tz_localize(None)
    d["ny"] = ny.values
    return d, [f.split("/")[-1] for f in fs]

def build(sym, dk, wilder=True):
    D = prep(load(dk), wilder)
    m, files = minute(sym)
    ny = m.ny.values; o, h, l, c = m.open.values, m.high.values, m.low.values, m.close.values
    days = [x for x in D.index if x >= pd.Timestamp("2020-01-02")]
    rec = []
    for day in days:
        a = np.searchsorted(ny, np.datetime64(day + pd.Timedelta("9h30m")))
        b = np.searchsorted(ny, np.datetime64(day + pd.Timedelta("15h40m")))      # first bar at/after 15:40
        e = np.searchsorted(ny, np.datetime64(day + pd.Timedelta("16h00m")))
        if b - a < 300 or b >= len(ny) or ny[b] > np.datetime64(day + pd.Timedelta("15h45m")):
            continue                                                           # no proper session (holiday / half day / data gap)
        rec.append(dict(day=day, ib=b, p=o[b], hi=h[a:b].max(), lo=l[a:b].min(), fullhi=h[a:max(e, b + 1)].max()))
    S = pd.DataFrame(rec).set_index("day")
    S["ibs"] = (S.p - S.lo) / (S.hi - S.lo)
    S["atrp_prev"] = D.atrp.shift(1).reindex(S.index); S["state_prev"] = D.hi.shift(1).reindex(S.index); S["state_same"] = D.hi.reindex(S.index)
    S["dclose"] = D.close.reindex(S.index); S["dhigh"] = D.high.reindex(S.index)
    return S, (o, h, l, c), files, len(days)

def trades(S, bars, m, prevhigh="fullhi", cost=0.04, night=0.025, thr=0.2, hold=5, k=5.0):
    o, h, l, c = bars; idx = S.index; n = len(S); rows = []; i = 1
    p, ib, ibs, ph, ap = S.p.values, S.ib.values, S.ibs.values, S[prevhigh].values, S.atrp_prev.values
    while i < n - 1:
        if ibs[i] < thr and not np.isnan(ap[i]):
            e = p[i]; stop = e * (1 - k * ap[i] / 100); x = None
            for j in range(i + 1, min(i + hold, n - 1) + 1):
                lo_seg = l[ib[j - 1] + 1: ib[j]]
                hit = np.nonzero(lo_seg <= stop)[0]
                if len(hit):
                    q = ib[j - 1] + 1 + hit[0]; x = min(stop, o[q]); why = "stop"; break
                if p[j] > ph[j - 1]: x, why = p[j], "exit"; break
                if j == i + hold: x, why = p[j], "time"; break
            if x is None: break
            nights = (idx[j] - idx[i]).days
            rows.append(dict(m=m, t=idx[i], tx=idx[j], net=(x / e - 1) * 100 - cost - night * nights, why=why, atrp=ap[i],
                             hi=S.state_prev.values[i], hi_same=S.state_same.values[i]))
            i = j
        else:
            i += 1
    return pd.DataFrame(rows)

def f(g, col="net"):
    return f"n {len(g):4d} {g[col].mean():+.3f} (t {tstat(g[col]):+.1f})" if len(g) > 5 else f"n {len(g):4d}"

if __name__ == "__main__":
    SY = {"NDX": "USATECHIDXUSD", "SPX": "USA500IDXUSD", "RUT": "USSC2000IDXUSD"}
    for wil in (True, False):
        P(f"\n######## AS DEALT at 15:40 New York, Dukascopy minute CFD, ATR = {'Wilder' if wil else 'simple mean'}; state and ATR from the daily file as of the PREVIOUS close ########")
        allT = {}
        for ph in ("fullhi", "hi"):
            Ts = []
            for dk, sym in SY.items():
                S, bars, files, nd = build(sym, dk, wil)
                if ph == "fullhi" and wil:
                    P(f"   {dk}: {len(files)} files, sessions usable {len(S)} of {nd} daily-file days, {S.index[0].date()} to {S.index[-1].date()}; 15:40 price v daily close: mean abs gap {((S.p / S.dclose - 1).abs() * 100).mean():.2f}%; signals (IBS<0.2 at 15:40) {int((S.ibs < 0.2).sum())}, of which also bottom-20% on the daily bar: {int(((S.ibs < 0.2) & ((S.dclose - (S.lo)) / (S.dhigh - S.lo).clip(lower=1e-9) < 0.2)).sum())}")
                Ts.append(trades(S, bars, dk, ph))
            X = pd.concat(Ts).dropna(subset=["hi"]).reset_index(drop=True); allT[ph] = X
            P(f"-- exit when the 15:40 price is above the previous day's {'full cash-session high (09:30-16:00)' if ph == 'fullhi' else 'high as measured 09:30-15:40'} --")
            for m in list(SY) + ["POOLED", "ex-RUT"]:
                G = X if m == "POOLED" else (X[X.m != "RUT"] if m == "ex-RUT" else X[X.m == m]); H, L = G[G.hi == 1], G[G.hi == 0]
                b, t, _ = cluster_diff(G); G2 = G.assign(R=G.net / G.atrp); b2, t2, _ = cluster_diff(G2, col="R")
                a = G.t < "2023-07-01"
                P(f"{m:7s} HIGH {f(H)}   LOW {f(L)}   diff {b:+.3f} (month-clustered t {t:+.2f}) | 2020-mid23 {G[a & (G.hi == 1)].net.mean():+.3f} / {G[a & (G.hi == 0)].net.mean():+.3f} | mid23-26 {G[~a & (G.hi == 1)].net.mean():+.3f} / {G[~a & (G.hi == 0)].net.mean():+.3f} | in risk units HIGH {G2[G2.hi == 1].R.mean():+.3f} LOW {G2[G2.hi == 0].R.mean():+.3f} diff t {t2:+.2f} | worst HIGH {H.net.min():+.1f} LOW {L.net.min():+.1f}")
            ci, pb = boot_diff(X); P(f"   POOLED month-bootstrap 95% CI of diff [{ci[0]:+.2f}, {ci[2]:+.2f}], share of draws <= 0: {pb:.3f}; stops HIGH {(X[X.hi == 1].why == 'stop').sum()} LOW {(X[X.hi == 0].why == 'stop').sum()}")
            X = X.sort_values("tx");
            for k, w in (("flat 1", np.ones(len(X))), ("1.5/0.5", np.where(X.hi == 1, 1.5, 0.5)), ("opposite 0.5/1.5", np.where(X.hi == 1, 0.5, 1.5))):
                s = X.net.values * w; cs = np.cumsum(s); dd = (cs - np.maximum.accumulate(np.concatenate([[0], cs]))[1:]).min(); y = pd.Series(s).groupby(X.t.dt.year.values).sum()
                P(f"   sizing {k:17s}: total {s.sum():+6.1f} avg stake {w.mean():.2f}; yearly sd {y.std():.1f}; worst year {y.min():+.1f} ({int(y.idxmin())}); max drawdown {dd:+.1f}; total/maxDD {s.sum() / -dd:.1f}; worst trade {s.min():+.1f}")
        if wil: allT["fullhi"].to_csv(R + "runs/research/checker484/trades_1540.csv", index=False)
    # same years on the daily file for comparison
    T = pd.read_csv(R + "runs/research/checker484/trades_daily.csv", parse_dates=["t", "tx"]); T = T[T.t >= "2020-01-02"]
    P("\n-- for comparison: daily-close rule (Yahoo), same years 2020-2026, Wilder ATR, state at the signal close --")
    for m in ["NDX", "SPX", "RUT", "POOLED"]:
        G = T if m == "POOLED" else T[T.m == m]; H, L = G[G.hi == 1], G[G.hi == 0]
        P(f"{m:7s} HIGH {f(H)}   LOW {f(L)}   diff {H.net.mean() - L.net.mean():+.3f}")
    open(R + "runs/research/checker484/out_minute.txt", "w").write("\n".join(OUT) + "\n")
