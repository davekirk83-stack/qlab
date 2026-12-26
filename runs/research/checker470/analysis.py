"""Checker 470: analysis of the pot-sharing replays (A = today's config, B = index_risk_cap 0.10, c08, c12, and real-pot variants).
usage: python analysis.py <dir with out_X.json/log_X.txt> <base key> <key> [<key> ...]
Reads only; prints to stdout. Daily mark-to-market uses the runner's own daily data (m.local) exactly as replay_pot.py loads it."""
import sys, os, json, io, re, importlib.util, collections
sys.dont_write_bytecode = True
import numpy as np, pandas as pd
ROOT = "/home/claude/qlab"; D = sys.argv[1]; BASE = sys.argv[2]; KEYS = [BASE] + sys.argv[3:]
POT = float(os.environ.get("CHK_POT", "500"))
os.chdir(ROOT); sys.path.insert(0, ROOT + "/src")
import tempfile, shutil
tmp = tempfile.mkdtemp(prefix="chk470_"); os.environ["IG_OUT"] = tmp; os.environ["QLAB_ROOT"] = ROOT
spec = importlib.util.spec_from_file_location("m", ROOT + "/src/ig_daily_books.py"); m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)   # demo mode import: data loader only
H = {n: m.local(n) for n in m.MKT}; shutil.rmtree(tmp)
IDX = set(m.IDX)
cal = sorted(set().union(*[set(h.index) for h in H.values()]))
CL = pd.DataFrame({n: h.close for n, h in H.items()}).reindex(cal).ffill()

def load(k):
    o = json.load(open(f"{D}/out_{k}.json"))
    T = pd.read_csv(io.StringIO(o["ledger"]), parse_dates=["closed", "entered"])
    T["open_end"] = False
    rows = []
    for p in o["open_at_end"]:
        last = CL.index[CL.index <= pd.Timestamp("2026-12-24")][-1]
        rows.append(dict(closed=pd.NaT, book=p["book"], market=p["market"], entered=pd.Timestamp(p["entered"]), entry=p["entry_ig"], exit=CL[p["market"]].loc[last],
                         size=p.get("want", p["size"]), pnl_gbp=(CL[p["market"]].loc[last] - p["entry_ig"]) * p.get("want", p["size"]), days=p.get("days", 0), why="OPEN AT END", open_end=True))
    O = pd.DataFrame(rows)
    return T, O, o

def mtm(T, O, lo="2019-01-02", hi="2026-12-24"):
    """daily equity (closed + open marked at each day's close), end-of-day exposure, intraday-union exposure, index position count"""
    days = CL.index[(CL.index >= lo) & (CL.index <= hi)]
    eq = pd.Series(0.0, index=days); expo = pd.Series(0.0, index=days); expo_u = pd.Series(0.0, index=days); nidx = pd.Series(0, index=days); nidx_u = pd.Series(0, index=days); npos = pd.Series(0, index=days)
    A = pd.concat([T, O], ignore_index=True) if len(O) else T
    for r in A.itertuples():
        c = CL[r.market]; e = r.entered; x = r.closed if not r.open_end else pd.Timestamp("2100-01-01")
        held = (days >= e) & (days < x)            # open at that day's close
        eq[held] += (c.reindex(days)[held] - r.entry) * r.size
        if not r.open_end: eq[days >= x] += r.pnl_gbp
        expo[held] += c.reindex(days)[held] * r.size
        touch = (days >= e) & (days <= x)          # open at any time that day (upper bound: counts a position closed in the morning with one opened in the evening)
        expo_u[touch] += r.entry * r.size
        if r.market in IDX: nidx[held] += 1; nidx_u[touch] += 1
        npos[held] += 1
    return eq, expo, expo_u, nidx, nidx_u, npos

def dd(eq):
    e = pd.concat([pd.Series([0.0], index=[eq.index[0] - pd.Timedelta(days=1)]), eq]); d = e - e.cummax(); t = d.idxmin(); pk = e[:t].idxmax()
    return d.min(), pk, t, e[pk]

R = {}
for k in KEYS:
    T, O, o = load(k); R[k] = (T, O, o)
    chk = ((T.exit - T.entry) * T["size"] - T.pnl_gbp).abs().max()
    eqc = T.sort_values("closed").pnl_gbp.cumsum(); ddc = (eqc - eqc.cummax()).min(); y = T.groupby(T.closed.dt.year).pnl_gbp.sum()
    print(f"\n===== {k}: closed total {T.pnl_gbp.sum():.1f} | 2019-22 {T[T.closed < '2023'].pnl_gbp.sum():.1f} 2023-26 {T[T.closed >= '2023'].pnl_gbp.sum():.1f} | worst year {y.min():.1f} | closed-trade worst fall {ddc:.1f} | trades {len(T)} | open at end {len(O)} ({O.pnl_gbp.sum() if len(O) else 0:.1f}) | orders {len(o['orders'])} stops hit {o['stops_hit']} | max |pnl-(exit-entry)*size| {chk:.3f}")
    print("  by book:", T.groupby("book").pnl_gbp.agg(["sum", "count"]).round(1).T.to_dict())
    print("  by year:", y.round(1).to_dict())
    eq, expo, expo_u, nidx, nidx_u, npos = mtm(T, O)
    R[k] += (eq,)
    d, pk, t, pkv = dd(eq); chg = eq.diff().fillna(eq.iloc[0]); mon = chg.groupby(chg.index.to_period("M")).sum(); yr = chg.groupby(chg.index.year).sum()
    print(f"  MARK-TO-MARKET: final {eq.iloc[-1]:.1f} | worst fall {d:.1f} from {pk.date()} to {t.date()} = {d / POT:.1%} of the fixed {POT:.0f} pot, {d / (POT + pkv):.1%} of pot-plus-profit at the peak ({POT + pkv:.0f})")
    print(f"  worst day {chg.min():.1f} on {chg.idxmin().date()} ({chg.min() / POT:.1%} of {POT:.0f}) | worst month {mon.min():.1f} in {mon.idxmin()} | worst year (mtm) {yr.min():.1f} in {yr.idxmin()} | days down 4% of {POT:.0f} or more: {(chg <= -0.04 * POT).sum()} ; days down 4% of pot-plus-profit: {(chg <= -0.04 * (POT + eq.shift().fillna(0))).sum()}")
    print(f"  lowest equity v start {eq.min():.1f} on {eq.idxmin().date()} | exposure at the close: max {expo.max():.0f} = {expo.max() / POT:.2f}x of {POT:.0f} on {expo.idxmax().date()}; v pot-plus-profit max {(expo / (POT + eq)).max():.2f}x | days over 5x of {POT:.0f}: {(expo > 5 * POT).sum()} | upper bound incl. same-day turnover {expo_u.max() / POT:.2f}x")
    print(f"  index positions open at a close: max {nidx.max()} on {nidx.idxmax().date()} (upper bound within a day {nidx_u.max()}); all positions max {npos.max()}; mean exposure {expo.mean() / POT:.2f}x; share of days with any position {(npos > 0).mean():.0%}")
    # worst fall from any month start (Q7)
    ms = eq.groupby(eq.index.to_period("M")).head(1); prev = eq.shift().fillna(0.0)
    worst = min(((eq[eq.index >= d0] - prev[d0]).min(), d0) for d0 in ms.index)
    print(f"  worst fall from any month-start: {worst[0]:.1f} (start {worst[1].date()})")
    # financing + spread not in the replay
    fin = (expo * 0.065 / 365 * np.r_[np.diff(expo.index.values).astype('timedelta64[D]').astype(int), 1]).sum()
    print(f"  rough costs not in the replay: overnight financing at 6.5% a year on exposure {fin:.0f} | spread at 0.03% of notional a round trip {(T.entry * T['size']).sum() * 0.0003:.0f}")
    if "daylog" in o:   # corrected replay (replay_fix.py): the runner's own account figures, compounding pot
        L_ = pd.DataFrame(o["daylog"], columns=["d", "pot", "notional", "npos", "nidx"]); L_["d"] = pd.to_datetime(L_.d); L_ = L_.set_index("d"); p = L_.pot; st = o["start"]
        pk = pd.concat([pd.Series([st]), p]).cummax().iloc[1:].values; ddp = p - pk; ddf = p / pk - 1; dch = p.diff().fillna(p.iloc[0] - st); dpc = dch / p.shift().fillna(st)
        mon = p.groupby(p.index.to_period("M")).last(); monr = mon.diff().fillna(mon.iloc[0] - st); yr = p.groupby(p.index.year).last(); yrr = yr.diff().fillna(yr.iloc[0] - st)
        print(f"  CORRECTED REPLAY (compounding from {st:.2f}): final pot {p.iloc[-1]:.0f} | lowest pot {p.min():.1f} on {p.idxmin().date()} (floor stops the books at 300) | worst fall {ddp.min():.1f} pounds (to {ddp.idxmin().date()}), worst in % {ddf.min():.1%} (to {ddf.idxmin().date()})")
        print(f"  worst day {dch.min():.1f} ({dpc.min():.1%} of the pot, {dpc.idxmin().date()}) | days worse than -4% {(dpc <= -0.04).sum()} | worst month {monr.min():.1f} ({monr.idxmin()}) | worst year {yrr.min():.1f} ({yrr.idxmin()}) | by year {yrr.round(0).to_dict()}")
        x = L_.notional / p; print(f"  exposure at the close (stake x entry price, the runner's measure) max {x.max():.2f}x the pot on {x.idxmax().date()}; days over 5x {(x > 5).sum()}; over 4x {(x > 4).sum()}; mean {x.mean():.2f}x | index positions max {L_.nidx.max()} | all positions max {L_.npos.max()} | jobs run with entries off {o['noff']}")
        e1 = p[:"2019-12-31"]; print(f"  first 12 months: lowest pot {e1.min():.1f}, end {e1.iloc[-1]:.1f}")
    # runner messages in the log
    import gzip
    lf = f"{D}/log_{k}.txt"; lf = lf if os.path.exists(lf) else lf + ".gz"
    if os.path.exists(lf):
        cnt = collections.Counter()
        for line in (gzip.open(lf, "rt", errors="replace") if lf.endswith(".gz") else open(lf, errors="replace")):
            if "ACCOUNT" in line or line[9:].startswith("TPS book"): continue
            if "SKIP" in line or "skip" in line or "LOSS LIMIT" in line or "STOP" in line or "back to paper" in line or "no new entries" in line or "REJECTED" in line:
                s = line[9:]
                key = ("exposure cap" if "exposure cap" in s else "index risk cap" if "equity-index risk would be" in s else "one US index" if "one US index" in s else "min stake > risk (SKIP)" if "is more than" in s else
                       "fit: min stake over limit - skip" if s.startswith("fit:") else "book markets" if "trades only" in s else "LOSS LIMIT " + s.split()[0] if "LOSS LIMIT" in s else "TPS stop" if "TPS STOP" in s or "TPS stopped" in s else
                       "day stop/floor" if ("today" in s or "back to paper" in s) else "IBS skip" if s.startswith("SKIP IBS") else "pause" if "pause" in s else "other: " + s[:40])
                cnt[key] += 1
        print("  runner messages:", dict(cnt))

def key(T): return T.book + "|" + T.market + "|" + T.entered.dt.strftime("%Y-%m-%d")
a, ao, _, aeq = R[BASE]
for k in KEYS[1:]:
    b, bo, _, beq = R[k]
    print(f"\n===== {k} minus {BASE}")
    print("  by book:", (b.groupby("book").pnl_gbp.sum() - a.groupby("book").pnl_gbp.sum()).round(1).to_dict())
    print("  by year:", (b.groupby(b.closed.dt.year).pnl_gbp.sum() - a.groupby(a.closed.dt.year).pnl_gbp.sum()).round(1).to_dict())
    ka, kb = key(a), key(b); ca, cb = collections.Counter(ka), collections.Counter(kb)
    # trades by key with multiplicity (IBS half-outs share a key): compare per-key pnl
    pa, pb = a.groupby(ka).pnl_gbp.sum(), b.groupby(kb).pnl_gbp.sum()
    only_b = pb[~pb.index.isin(pa.index)]; only_a = pa[~pa.index.isin(pb.index)]; both = pb.index.intersection(pa.index); chg = (pb[both] - pa[both]); chg = chg[chg.abs() > 0.005]
    print(f"  entries only in {k}: {len(only_b)} total {only_b.sum():.1f} avg {only_b.mean():.2f} win rate {(only_b > 0).mean():.0%} t {only_b.mean() / (only_b.std() / np.sqrt(len(only_b))):.2f} | only in {BASE} (displaced): {len(only_a)} total {only_a.sum():.1f} | same entry, different result: {len(chg)} total {chg.sum():.1f}")
    print(f"  average result of all {BASE} entries for comparison: {pa.mean():.2f} a trade ({len(pa)} entries)")
    X = pd.DataFrame({"pnl": only_b}); X["book"] = [i.split("|")[0] for i in X.index]; X["market"] = [i.split("|")[1] for i in X.index]; X["entered"] = pd.to_datetime([i.split("|")[2] for i in X.index])
    print("  extra entries by book:\n", X.groupby("book").pnl.agg(["count", "sum", "mean"]).round(2).to_string())
    print("  extra entries by market:\n", X.groupby("market").pnl.agg(["count", "sum", "mean"]).round(2).to_string())
    print("  extra entries by book x market (sum):\n", X.pivot_table(index="book", columns="market", values="pnl", aggfunc="sum").round(1).to_string())
    print("  extra entries by entry year:\n", X.groupby(X.entered.dt.year).pnl.agg(["count", "sum", "mean"]).round(2).to_string())
    xm = X.groupby(X.entered.dt.to_period("M")).pnl.agg(["count", "sum"]).sort_values("sum", ascending=False)
    print(f"  extra entries fall in {len(xm)} of 96 months; top 5 months give {xm['sum'].head(5).sum():.1f} of {only_b.sum():.1f} ({xm['sum'].head(5).sum() / only_b.sum():.0%}), top 10 {xm['sum'].head(10).sum():.1f}; worst 5 months {xm['sum'].tail(5).sum():.1f}")
    print("  top 5 / bottom 5 months of extra entries:\n", pd.concat([xm.head(5), xm.tail(5)]).round(1).to_string())
    # is the extra entry a second position in a market already held (same market, another book, overlapping)?
    dup = 0; dup_pnl = 0.0; A2 = pd.concat([b, bo], ignore_index=True) if len(bo) else b
    for r in X.itertuples():
        o2 = A2[(A2.market == r.market) & (A2.book != r.book) & (A2.entered <= r.entered) & ((A2.closed > r.entered) | A2.closed.isna())]
        if len(o2): dup += 1; dup_pnl += r.pnl
    print(f"  extra entries that add to a market another book already holds (or enters the same day): {dup} of {len(X)}, total {dup_pnl:.1f}")
    # paired by calendar month, closed-trade and mark-to-market
    ma = a.groupby(a.closed.dt.to_period("M")).pnl_gbp.sum(); mb = b.groupby(b.closed.dt.to_period("M")).pnl_gbp.sum(); idx = pd.period_range("2019-01", "2026-12", freq="M"); dm = (mb.reindex(idx).fillna(0) - ma.reindex(idx).fillna(0))
    print(f"  paired months (closed trades) {k}-{BASE}: n {len(dm)} mean {dm.mean():.2f} sd {dm.std():.2f} t {dm.mean() / (dm.std() / np.sqrt(len(dm))):.2f} | better {(dm > 0.005).mean():.0%} worse {(dm < -0.005).mean():.0%} same {(dm.abs() <= 0.005).mean():.0%} | best {dm.max():.1f} ({dm.idxmax()}) worst {dm.min():.1f} ({dm.idxmin()}) | top 5 months {dm.sort_values().tail(5).sum():.1f} of {dm.sum():.1f} | median {dm.median():.2f}")
    de = (beq - aeq).diff().fillna((beq - aeq).iloc[0]); dmm = de.groupby(de.index.to_period("M")).sum()
    print(f"  paired months (mark-to-market): mean {dmm.mean():.2f} t {dmm.mean() / (dmm.std() / np.sqrt(len(dmm))):.2f} better {(dmm > 0.005).mean():.0%} worse {(dmm < -0.005).mean():.0%}")
    for h, (lo, hi) in {"2019-22": ("2019-01", "2022-12"), "2023-26": ("2023-01", "2026-12")}.items():
        x = dm[lo:hi]; print(f"    {h}: mean {x.mean():.2f} t {x.mean() / (x.std() / np.sqrt(len(x))):.2f} better {(x > 0.005).mean():.0%} worse {(x < -0.005).mean():.0%} sum {x.sum():.1f}")
    # the months when A fell most: what did the variant do?
    am = aeq.diff().fillna(aeq.iloc[0]); amm = am.groupby(am.index.to_period("M")).sum(); w = amm.sort_values().head(10).index
    print(f"  in {BASE}'s 10 worst months (mtm) {BASE} made {amm[w].sum():.1f}, {k} made {(amm + dmm)[w].sum():.1f}")
