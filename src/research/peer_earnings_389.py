"""389B INTRA-INDUSTRY EARNINGS INFORMATION TRANSFER (original; share account held 5 and 20 trading days). RULES AND PASS MARKS FIXED BEFORE THE RUN (19 Dec 2026).

WHERE IT CAME FROM / WHY (before testing): firms in one business face the same demand, costs and rules, so when one reports a big surprise the
others' coming numbers are partly told. Public sources of those links (supplier, customer, rival) get little attention and few people trade peers
the day after a leader reports. The forced party is the slow one: holders and analysts of the peer who only update the peer's price when the peer
itself reports. If so, peers that have NOT yet reported should keep drifting in the leader's direction after the leader's first day. Not a copy-the-disclosures
test and not in the docs (docs 365 is the leader's own earnings-announcement premium; this is the neighbours).
Honest prior: for S&P 500 names the same-day reaction may already be complete; the drift after day 1 is the whole test.

RULES
  Universe: S&P 500 members (point-in-time) with a US daily file (Open/Close/Volume) in data_stocks/.
  Earnings day (proxy, no calendar needed): volume >= 3x the median of the previous 60 days AND market-adjusted close-to-close move |R| >= 4%
  (R = stock return minus the equal-weight universe return that day); first such day only, none in the previous 40 trading days. The signal is R's sign.
  Peers: for each leader, the 5 stocks with the highest correlation of daily market-adjusted returns in the 252 days BEFORE 1 January of the event year (fixed for the year).
  Peer filter: peer is a member on the day; peer had no earnings-day detection in the previous 40 trading days (it has not just reported); peer volume ratio on the leader's day < 2.
  Trade: signal known at close of leader day d; entry at close d+1, exit at close d+1+H (H=5 primary, H=20 secondary). Direction = sign(R_leader): long peers after a
  good leader day, short after bad. Return = signed (peer return - equal-weight universe return over the same window) - 0.20% round trip.
  Control ("far"): 5 stocks ranked 100-104 by correlation, same filters, same signal.
  TRAIN events 2006-2015, TEST 2016-2026 (exits before data end; TESTa 2016-2020, TESTb 2021-2026). Event clustering: t-stats on date-level means (all events on one date averaged).
PASS MARKS (H=5 primary, verdict on TEST):
  M1 MONEY: mean signed net peer return > 0 in TRAIN, TEST, TESTa, TESTb.
  M2 SPECIFIC: peers minus far-control > 0 in TRAIN and TEST, and peers positive in >= 60% of calendar years.
  M3 (info only): date-clustered t in TEST; split by leader up / down; threshold 8% sensitivity.
"""
import os, sys, numpy as np, pandas as pd
mem = pd.read_csv("data_stocks_sp500_membership.csv"); mem["s"] = pd.to_datetime(mem.start_date); mem["e"] = pd.to_datetime(mem.end_date)
cc, oo, vv = {}, {}, {}
for t in sorted(set(mem.ticker)):
    f = f"data_stocks/{t}.csv.gz"
    if os.path.exists(f):
        d = pd.read_csv(f, index_col=0, parse_dates=True); d = d[~d.index.duplicated()]; cc[t] = d.Close; oo[t] = d.Open; vv[t] = d.Volume
C = pd.DataFrame(cc).sort_index(); C = C[C.index >= "2004-06-01"]; V = pd.DataFrame(vv).reindex(C.index); O = pd.DataFrame(oo).reindex(C.index)
print("stocks", C.shape[1], "last", C.index[-1].date())
r = C.pct_change(); mkt = r.mean(axis=1); R = r.sub(mkt, axis=0)
vr = V / V.rolling(60, min_periods=40).median().shift(1)
THR = float(sys.argv[1]) if len(sys.argv) > 1 else 0.04
ev = (vr >= 3) & (R.abs() >= THR)
# first-only: none in previous 40 days
prev = ev.shift(1).rolling(40, min_periods=1).max().fillna(0).astype(bool)
ev = ev & ~prev
anyrecent = ev.rolling(40, min_periods=1).max().astype(bool)  # event in [d-39, d]
dates = C.index
def ismem_fn():
    cache = {}
    def f(d):
        y = (d.year, d.month)
        if y not in cache:
            m = mem[(mem.s <= d) & (mem.e.isna() | (mem.e >= d))].ticker; cache[y] = set(m)
        return cache[y]
    return f
members = ismem_fn()
# annual peer lists
peers = {}
for Y in range(2006, 2027):
    end = pd.Timestamp(f"{Y}-01-01"); w = R[(R.index < end)].iloc[-252:]
    ok = w.columns[w.notna().sum() >= 240]; w = w[ok].fillna(0.0)
    cm = np.corrcoef(w.values.T); np.fill_diagonal(cm, -9)
    names = list(w.columns)
    for a, t in enumerate(names):
        o = np.argsort(-cm[a]); peers[(Y, t)] = ([names[b] for b in o[:5]], [names[b] for b in o[100:105]])
rows = []; Hs = (5, 20)
for t in ev.columns:
    for d in ev.index[ev[t]]:
        i = dates.get_loc(d)
        if d < pd.Timestamp("2006-01-01") or i + 1 + max(Hs) >= len(dates): continue
        if (d.year, t) not in peers or t not in members(d): continue
        s = np.sign(R.at[d, t]); mset = members(d)
        for grp, lst in zip(("peer", "far"), peers[(d.year, t)]):
            for p in lst:
                if p not in mset or anyrecent.at[d, p] or not (vr.at[d, p] < 2): continue
                for H in Hs:
                    a, b = C.at[dates[i + 1], p], C.at[dates[i + 1 + H], p]
                    if np.isnan(a) or np.isnan(b): continue
                    mr = (1 + mkt.iloc[i + 2:i + 2 + H]).prod() - 1
                    rows.append((d, t, p, grp, H, s, R.at[d, t], s * ((b / a - 1) - mr) - 0.002))
D = pd.DataFrame(rows, columns=["d", "leader", "peer", "grp", "H", "sign", "R", "net"]); D.to_csv(f"runs/research/peer389_events_{int(THR*100)}.csv", index=False)
print("events rows", len(D), "leaders", D.leader.nunique())
P = {"TRAIN": ("2006-01-01", "2016-01-01"), "TEST": ("2016-01-01", "2027-01-01"), "TESTa": ("2016-01-01", "2021-01-01"), "TESTb": ("2021-01-01", "2027-01-01")}
def tst(x):
    g = x.groupby("d").net.mean()
    return g.mean() * 100, (g.mean() / g.std() * np.sqrt(len(g))) if len(g) > 2 else np.nan, len(g)
res = {}
for H in Hs:
    for grp in ("peer", "far"):
        for lab, (a, b) in P.items():
            x = D[(D.H == H) & (D.grp == grp) & (D.d >= a) & (D.d < b)]
            if len(x) == 0: continue
            m, t, n = tst(x); res[(H, grp, lab)] = m
            print(f"H={H:2d} {grp:4s} {lab:6s} rows {len(x):6d} dates {n:4d} | signed net {m:+6.2f}% | date-clustered t {t:5.2f}")
x = D[(D.H == 5) & (D.grp == "peer")]; x = x.assign(y=x.d.dt.year)
yy = x.groupby("y").net.mean() * 100; print("peer H=5 by year:", yy.round(2).to_dict(), "| years positive", int((yy > 0).sum()), "of", len(yy))
for sg, nm in ((1, "leader UP"), (-1, "leader DOWN")):
    for lab in ("TRAIN", "TEST"):
        a, b = P[lab]; z = D[(D.H == 5) & (D.grp == "peer") & (D.sign == sg) & (D.d >= a) & (D.d < b)]
        if len(z): m, t, n = tst(z); print(f"{nm:12s} {lab} H=5 signed net {m:+.2f}% t {t:.2f} dates {n}")
m1 = all(res.get((5, "peer", k), -1) > 0 for k in P)
m2 = res.get((5, "peer", "TRAIN"), -1) - res.get((5, "far", "TRAIN"), 0) > 0 and res.get((5, "peer", "TEST"), -1) - res.get((5, "far", "TEST"), 0) > 0 and (yy > 0).mean() >= 0.6
print(f"THRESHOLD {THR}: M1 money {'PASS' if m1 else 'FAIL'} | M2 specific {'PASS' if m2 else 'FAIL'}")
