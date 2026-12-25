"""Checker 454: independent re-build of the stock-screen add-on claims. Own code; nothing imported from src/research.
Run from repo root: python3 runs/research/checker454/check.py"""
import numpy as np, pandas as pd
pd.set_option("display.width", 250)
P = pd.read_csv("runs/research/value_wide_panel.csv.gz", parse_dates=["date", "avail", "fy_end"])
PX = pd.read_csv("data_fund/wide_px/monthly_adj.csv.gz", index_col=0, parse_dates=True)
PX = PX.where(PX > 0)
P["b"] = P.band.str.split().str[0]
months = sorted(P.date.unique())

# ---------- momentum built by explicit date lookup (no shift on a frame) ----------
idx = list(PX.index); pos = {d: i for i, d in enumerate(idx)}
long = PX.stack().rename("p").reset_index(); long.columns = ["pdate", "ticker", "p"]
def px_at(lag):
    m = P[["date", "ticker"]].copy()
    m["pdate"] = m.date.map(lambda d: idx[pos[d] - lag] if pos[d] - lag >= 0 and pos[d] - lag < len(idx) else pd.NaT)
    return m.merge(long, on=["pdate", "ticker"], how="left").p.values
p0, p1, p12, pn = px_at(0), px_at(1), px_at(12), px_at(-1)
P["mom"] = p1 / p12 - 1
P["ret_chk"] = pn / p0 - 1

def out(*a):
    s = " ".join(str(x) for x in a); print(s); LOG.append(s)
LOG = []

# ---------- (a) look-ahead ----------
out("== (a) LOOK-AHEAD ==")
d = (P.ret1 - P.ret_chk).abs()
out(f"ret1 vs price[t+1]/price[t]-1: rows compared {d.notna().sum()}, |diff|>0.002 in {(d > 0.002).sum()} rows; of those ret1==2.0 (capped) {((d > 0.002) & (P.ret1 >= 1.999)).sum()}")
out(f"ret1 max in panel = {P.ret1.max()} (looks capped at +200%); rows where raw next-month return > 2: {(P.ret_chk > 2).sum()}")
out(f"avail > date rows: {(P.avail > P.date).sum()} of {len(P)};  avail lag behind fy_end, median days {(P.avail - P.fy_end).dt.days.median():.0f}, rows with avail<=fy_end {(P.avail <= P.fy_end).sum()}")
out(f"days from avail to row date: min {(P.date - P.avail).dt.days.min()}, rows with stale accounts (>500 days old) {((P.date - P.avail).dt.days > 500).sum()}")
out("momentum uses price at t-1 and t-12 by construction (both <= row date).")

# ---------- band benchmarks ----------
g = P.groupby(["date", "b"])
P["bm"] = g.ret1.transform("mean"); P["bmed"] = g.ret1.transform("median")
P["ex"] = P.ret1 - P.bm
P["mom_r"] = g.mom.rank(pct=True); P["gp_ta"] = P.gp / P.ta.where(P.ta > 0); P["gp_r"] = P.groupby(["date", "b"]).gp_ta.rank(pct=True)
P["w"] = P.mcap; P["bvw"] = (P.ret1 * P.w).groupby([P.date, P.b]).transform("sum") / g.w.transform("sum")

# share-count change over last financial year
fy = P.drop_duplicates(["ticker", "fy_end"])[["ticker", "fy_end", "shs"]].sort_values(["ticker", "fy_end"])
fy["pshs"] = fy.groupby("ticker").shs.shift(1); fy["gap"] = (fy.fy_end - fy.groupby("ticker").fy_end.shift(1)).dt.days
fy["iss_raw"] = np.where(fy.gap.between(300, 430), fy.shs / fy.pshs - 1, np.nan)
P = P.merge(fy[["ticker", "fy_end", "iss_raw", "gap"]], on=["ticker", "fy_end"], how="left")
P["iss"] = P.iss_raw.where(P.iss_raw.between(-0.5, 1.0))

def ann(x): x = np.asarray(x); return (np.prod(1 + x) ** (12 / len(x)) - 1) * 100
def tstat(x): x = np.asarray(x); return x.mean() / x.std(ddof=1) * np.sqrt(len(x))
def series(sel, col="ex"):
    return sel.groupby("date")[col].mean().reindex(months).dropna()
def stats(ex, label):
    h1, h2 = ex[ex.index.year <= 2018], ex[ex.index.year >= 2019]
    return f"{label}: {ann(ex):+.1f}%/yr t {tstat(ex):.2f} | 2012-18 {ann(h1):+.1f} | 2019-26 {ann(h2):+.1f} | months {len(ex)}"
def turnover(sel):
    s = sel.groupby("date").ticker.apply(set); t = [len(s.iloc[i] - s.iloc[i - 1]) / max(len(s.iloc[i]), 1) for i in range(1, len(s))]
    return np.mean(t) * 100

S = P[P.b == "SMALL"]
C = {1: S[(S.f >= 7) & (S.mom_r > 0.5)], 2: S[(S.gp_r > 2 / 3) & (S.f >= 7)], 3: S[(S.mf_pct <= 0.3) & (S.f >= 6) & (S.mom_r > 0.5)],
     4: P[P.iss > 0.05], 5: P[P.f >= 7]}
NAME = {1: "C1 SMALL F>=7 & mom top half", 2: "C2 SMALL GP/TA top third & F>=7", 3: "C3 SMALL Magic30 & F>=6 & mom", 4: "C4 ALL issuers >5%", 5: "C5 ALL F>=7"}
out("\n== REPRODUCTION (equal weight, excess vs band mean) ==")
for k, sel in C.items():
    ex = series(sel); out(stats(ex, NAME[k]), f"| avg names {sel.groupby('date').size().mean():.0f} | turnover {turnover(sel):.0f}%/mo")
out("C4 companion: non-issuers (iss<=5%, valid) ", stats(series(P[P.iss <= 0.05]), ""))
out("C5 per band: " + " ; ".join(f"{b} {ann(series(P[(P.f >= 7) & (P.b == b)])):+.1f} (t {tstat(series(P[(P.f >= 7) & (P.b == b)])):.1f})" for b in ["LARGE", "MID", "SMALL", "MICRO"]))

# ---------- (b) outliers ----------
out("\n== (b) OUTLIERS ==")
P2 = P.copy(); P2["ret1"] = P2.ret1.clip(upper=1.0); P2["ex"] = P2.ret1 - P2.groupby(["date", "b"]).ret1.transform("mean")
for k, sel in C.items():
    s2 = P2.loc[sel.index]
    exw = series(s2)
    # drop each month's single best stock from the portfolio only (benchmark untouched)
    s3 = sel.drop(sel.groupby("date").ret1.idxmax())
    exd = series(s3); ex = series(sel)
    out(f"{NAME[k]}: winsor+100% {ann(exw):+.1f} (t {tstat(exw):.2f}) | drop best stock each month {ann(exd):+.1f} (t {tstat(exd):.2f}) | median monthly excess {ex.median() * 100:+.2f}% | months ahead {(ex > 0).mean() * 100:.0f}%")

# ---------- (c) value weight / rank ----------
out("\n== (c) VALUE-WEIGHT AND RANK-BASED ==")
for k, sel in C.items():
    vw = sel.groupby("date").apply(lambda d: np.average(d.ret1 - d.bvw, weights=d.w)).reindex(months).dropna()
    med = (sel.ret1 - sel.bmed).groupby(sel.date).mean()          # mean stock vs band median stock
    mm = (sel.ret1 - sel.bmed).groupby(sel.date).median()         # median stock vs band median stock
    beat = (sel.ret1 > sel.bmed).mean() * 100
    capw = sel.groupby("date").apply(lambda d: np.average(d.ex, weights=np.minimum(d.w / d.w.sum(), 0.05)))
    out(f"{NAME[k]}: value-weight vs value-weight band {ann(vw):+.1f} (t {tstat(vw):.2f}) | mcap-weight capped 5% vs EW band {ann(capw):+.1f} (t {tstat(capw):.2f}) | portfolio MEDIAN stock vs band median {ann(mm):+.1f} (t {tstat(mm):.2f}) | % of picks beating band median {beat:.1f}%")

# ---------- (d) year by year ----------
out("\n== (d) YEAR BY YEAR (claims 1, 2) ==")
for k in (1, 2):
    ex = series(C[k]); y = ex.groupby(ex.index.year).apply(lambda x: (np.prod(1 + x) - 1) * 100)
    out(NAME[k], "| years ahead", int((y > 0).sum()), "of", len(y)); out("   " + "  ".join(f"{a}:{b:+.1f}" for a, b in y.items()))

# ---------- (e) quarterly rebalance ----------
out("\n== (e) QUARTERLY REBALANCE (claims 1, 2) ==")
key = P.set_index(["date", "ticker"])[["ret1", "bm", "b"]]
for k in (1, 2):
    sel = C[k]; picks = {d: set(t) for d, t in sel.groupby("date").ticker}
    qd = [d for d in months if d.month in (3, 6, 9, 12) and d in picks]; rows = []; held = None; tv = []; prev = None
    for d in months:
        if d in qd:
            if prev is not None: tv.append(len(picks[d] - prev) / len(picks[d]))
            held = picks[d]; prev = held
        if held is None: continue
        x = P[(P.date == d) & P.ticker.isin(held)]
        rows.append((d, (x.ret1 - x.bm).mean(), len(x), (x.b != "SMALL").mean()))
    q = pd.DataFrame(rows, columns=["date", "ex", "n", "drift"]).set_index("date")
    out(stats(q.ex, NAME[k] + " quarterly"), f"| names {q.n.mean():.0f} | turnover {np.mean(tv) * 100:.0f}%/quarter = {np.mean(tv) * 100 / 3:.0f}%/mo equiv | held names that left SMALL band {q.drift.mean() * 100:.0f}% (benchmarked to own band)")
    ex = series(sel); tm = turnover(sel) / 100
    out(f"   after 0.4% round-trip cost on turnover: monthly {ann(ex) - tm * 0.4 * 12:+.1f}%/yr ; quarterly {ann(q.ex) - np.mean(tv) * 0.4 * 4:+.1f}%/yr")

# ---------- (g) data sanity ----------
out("\n== (g) DATA SANITY ==")
out("duplicate (date,ticker) rows:", int(P.duplicated(["date", "ticker"]).sum()))
for k, sel in C.items():
    out(f"{NAME[k]}: ret1>3 rows {(sel.ret1 > 3).sum()}, ret1>=2 (cap) {(sel.ret1 >= 1.999).sum()}, ret1>1 {(sel.ret1 > 1).sum()}, ret1<-0.95 {(sel.ret1 < -0.95).sum()}, of {len(sel)}")
out("whole panel: ret1>=2 rows", int((P.ret1 >= 1.999).sum()), "| ret1<-0.95 rows", int((P.ret1 < -0.95).sum()), "| ret1<-0.8", int((P.ret1 < -0.8).sum()))
f2 = fy[fy.gap.between(300, 430)].copy(); f2["chg"] = f2.shs / f2.pshs - 1
out(f"share-count year pairs {len(f2)}: outside -50%..+100% (ignored) {(~f2.chg.between(-0.5, 1.0)).sum()} ({(~f2.chg.between(-0.5, 1.0)).mean() * 100:.1f}%); of which ratio >=100x or <=1/100 (unit errors) {((f2.shs / f2.pshs >= 100) | (f2.shs / f2.pshs <= 0.01)).sum()}")
out(f"   kept issuers (>5%..100%): {(f2.chg.between(0.05, 1.0, inclusive='right')).sum()} pairs; share of them >+25%: {((f2.chg > 0.25) & (f2.chg <= 1)).sum() / (f2.chg.between(0.05, 1.0, inclusive='right')).sum() * 100:.0f}%")
SP = pd.read_csv("data_fund/wide_px/splits.csv", parse_dates=["date"])
f2["prev_fy"] = f2.fy_end - pd.to_timedelta(f2.gap, unit="D")
m = f2.merge(SP, on="ticker", how="left"); m["hit"] = (m.date > m.prev_fy) & (m.date <= m.fy_end)
hit = m.groupby(["ticker", "fy_end"]).hit.any().rename("split").reset_index(); f2 = f2.merge(hit, on=["ticker", "fy_end"])
isx = f2[f2.chg.between(0.05, 1.0, inclusive="right")]
out(f"   issuer pairs with a stock split inside that financial year: {isx.split.sum()} of {len(isx)} ({isx.split.mean() * 100:.1f}%) -> splits mis-read as issuance")
P = P.merge(f2[["ticker", "fy_end", "split"]], on=["ticker", "fy_end"], how="left")
clean = P[(P.iss > 0.05) & (P.split != True)]
out("   " + stats(series(clean), "C4 issuers EXCLUDING split years"))
out("   " + stats(series(P[(P.iss > 0.05) & (P.iss <= 0.25)]), "C4 issuers 5-25% only"), "|", stats(series(P[(P.iss > 0.25)]), "25-100%"))
out("   C4 per band: " + " ; ".join(f"{b} {ann(series(P[(P.iss > 0.05) & (P.b == b)])):+.1f} (t {tstat(series(P[(P.iss > 0.05) & (P.b == b)])):.1f})" for b in ["LARGE", "MID", "SMALL", "MICRO"]))
out(f"   rows with no usable share change (first year / gap / out of range): {P.iss.isna().mean() * 100:.0f}% ; issuers are {(P.iss > 0.05).sum() / P.iss.notna().sum() * 100:.0f}% of usable rows")

# ---------- (h) survivorship ----------
out("\n== (h) SURVIVORSHIP ==")
last = PX.apply(lambda s: s.last_valid_index()); first = PX.apply(lambda s: s.first_valid_index())
out(f"price file: {PX.shape[1]} tickers; price history ending before Nov 2026: {(last < pd.Timestamp('2026-11-30')).sum()}")
lastrow = P.groupby("ticker").date.max()
out(f"panel: {P.ticker.nunique()} tickers; last panel row before Sep 2026: {(lastrow < pd.Timestamp('2026-09-30')).sum()} (these fell out of the size bands or lost data, they did not delist)")
n = P.groupby("date").ticker.nunique(); ns = S.groupby("date").ticker.nunique()
out(f"tickers in panel: Jun 2012 {n.iloc[0]}, Dec 2018 {n[pd.Timestamp('2018-12-31')]}, Nov 2026 {n.iloc[-1]} | SMALL band: {ns.iloc[0]} -> {ns.iloc[-1]}")
out(f"band EW mean return %/yr over whole period: " + " ; ".join(f"{b} {ann(P[P.b == b].groupby('date').ret1.mean()):.1f}" for b in ["LARGE", "MID", "SMALL", "MICRO"]))
out(f"monthly loss rate in panel: rows with ret1<-0.5: {(P.ret1 < -0.5).mean() * 1e4:.1f} per 10,000 ; SMALL low-F (F<=3) EW excess {ann(series(S[S.f <= 3])):+.1f}%/yr, SMALL bottom-half momentum {ann(series(S[S.mom_r <= 0.5])):+.1f}%/yr")
for nm, sel in (("SMALL F<=3 & mom bottom half (the 'junk' corner)", S[(S.f <= 3) & (S.mom_r <= 0.5)]), ("MICRO F<=3", P[(P.b == "MICRO") & (P.f <= 3)])):
    out("   " + stats(series(sel), nm), f"| names {sel.groupby('date').size().mean():.0f}")
# early vs late spread: if survivor bias dominates, the junk corner looks too good early (only its survivors are in the file)

# ---------- extra: fair trim, best-year dependence, reversal of share jumps ----------
out("\n== EXTRA ==")
def trim(d, col, q):  # drop the top q fraction by ret1 within each date group
    r = d.groupby("date").ret1.rank(pct=True, ascending=False); return d[r > q]
for k in (1, 2, 3, 5):
    sel = C[k]; bands = sel.b.unique(); n = sel.groupby("date").size().mean(); q = 1 / n if k != 5 else 0.01
    U = P[P.b.isin(bands)]; rU = U.groupby(["date", "b"]).ret1.rank(pct=True, ascending=False); Ut = U[rU > q]
    bmt = Ut.groupby(["date", "b"]).ret1.mean().rename("bmt").reset_index()
    st = trim(sel, "ret1", q).merge(bmt, on=["date", "b"]); e = (st.ret1 - st.bmt).groupby(st.date).mean()
    sb = sel.drop(sel.groupby("date").ret1.idxmax()).drop(sel.groupby("date").ret1.idxmin(), errors="ignore"); e2 = series(sb)
    out(f"{NAME[k]}: top {q * 100:.1f}% of returns cut from BOTH portfolio and band (NOT an edge estimate: only shows the band has the fatter right tail) {ann(e):+.1f} (t {tstat(e):.2f}) | drop best AND worst stock each month {ann(e2):+.1f} (t {tstat(e2):.2f})")
for k in (1, 2, 3):
    ex = series(C[k]); y = ex.groupby(ex.index.year).apply(lambda x: np.prod(1 + x) - 1); by = y.idxmax(); e = ex[ex.index.year != by]
    top3 = y.sort_values().index[-3:]; e3 = ex[~ex.index.year.isin(top3)]
    out(f"{NAME[k]}: without best year ({by}) {ann(e):+.1f} (t {tstat(e):.2f}) | without best 3 years {ann(e3):+.1f} (t {tstat(e3):.2f})")
f2 = f2.sort_values(["ticker", "fy_end"]); f2["nchg"] = f2.groupby("ticker").chg.shift(-1)
out(f"share jumps +30..100% that reverse by -20% or more the next year (unit/split artefacts kept as 'issuers'): {((f2.chg > 0.3) & (f2.chg <= 1) & (f2.nchg < -0.2)).sum()} of {((f2.chg > 0.3) & (f2.chg <= 1)).sum()}")
open("runs/research/checker454/run_log.txt", "w").write("\n".join(LOG) + "\n")
