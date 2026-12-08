"""Doc 365 — TWO NEW CALENDAR-FORCED / ATTENTION IDEAS ON S&P 500 SHARES (8 Dec 2026). RULES AND PASS MARKS FIXED BEFORE THE RUN.
ACCOUNT: a share account holding each position about a week (no funding), or IG share spread bets (funding 6.5%/yr per calendar night would add ~0.1% a week; reported).
Universe on each date: S&P 500 members then (point-in-time, data_stocks_sp500_membership.csv) with a price file in data_stocks/ and Close >= $5.
Cost: 40bp round trip per position (stated assumption, same as doc 364; not IG-checked). Price/volume columns as stored (assumed split-adjusted).
SURVIVORSHIP: price files exist for only part of past members (56% train / 80% test per doc 364). Delisted names are missing. Both ideas are judged on ABNORMAL
 return (stock window return minus the equal-weight universe return over the same days) and against placebo windows, which cancels most of the drift bias on a one-week hold.

IDEA A — EARNINGS-ANNOUNCEMENT PREMIUM, ex-ante dates.  (published: Frazzini & Lamont 2007 'The earnings announcement premium and trading volume'; never run here)
 WHERE IT CAME FROM / WHY: stocks earn more in the weeks they report because reporting draws retail and institutional ATTENTION and buying (demand for attention-grabbing
 shares), before the result is known. Nobody is forced; the calendar tells you when the attention arrives. Companies report in the same week each year, so last year's date
 predicts this year's, with no earnings data needed.
 DATES: an announcement day is inferred from volume (the data hold no earnings dates). rv = (volume / median volume of the 60 prior days) divided by the cross-section median
 of that ratio that day (cancels quad-witching/index days). Event day = rv >= 2.5 and the highest rv within +-10 trading days of itself. (Inferred ex post, but the actual date
 was scheduled and public beforehand; only LAST year's inferred dates are used to predict this year's, so no look-ahead into the window being traded.)
 PREDICTED DATE for year Y = each event date in Y-1 plus 364 days (same weekday). If a stock has several events in Y-1, each predicts one window; windows of one stock closer
 than 20 trading days are merged by keeping the first.
 TRADE: buy at the close 5 trading days before the predicted date, sell at the close 1 trading day after it (7 closes, 6 daily returns), equal weight, one trade per
 stock-window. Window must lie wholly inside data (end 9 Nov 2026).
 Years: windows from 2007 on (v2: 2008). TRAIN 2007-2015 (v2: 2008-2015) (shown), TEST 2016-2026 (verdict), TEST halves 2016-20 / 2021-26.
 V2 AMENDMENT (8 Dec, after run 1 showed only 22% of predicted windows contained an inferred event: volume spikes also catch product launches, index days, news):
 an event of last year counts as a prediction only if the year before had an event within +-7 calendar days of (that date - 364), i.e. the date repeats on the calendar like a
 real reporting schedule (set CONFIRM=1; windows then start 2008). Nothing else changes: same window, cost, placebo, split and pass marks. Run 1 (v1) numbers stay in doc 365 and the register.
 SANITY (printed, not a pass mark): events per stock-year (expect ~4), share of predicted windows that contain an actual inferred event within it (hit rate).
 PLACEBO: identical windows shifted by k trading days, k in {-35,-30,-25,-20,-15,15,20,25,30,35} (63 avoided so no other quarter's report is hit). Real abnormal must beat >= 90%
 of the shifted-window abnormals on TEST (each shift scored the same way).

IDEA B — QUARTER-END WINDOW DRESSING.  (published: Lakonishok, Shleifer, Thaler, Vishny 1991; Ng & Wang 2004; never run here)
 WHERE IT CAME FROM / WHY: fund managers are judged on the holdings list published after quarter end (13F, factsheets). They have a reason to own the quarter's winners and not
 the losers on the last day, so buying of winners and selling of losers clusters in the last days of the quarter and reverses after. A reporting incentive, not information.
 RULE: quarter-ends Mar/Jun/Sep/Dec. T = last trading day of the quarter. F = 5 trading days before T. QTD = close(F) / close(previous quarter-end) - 1.
 WINNERS = top 10% by QTD (min 10 names), LOSERS = bottom 10%, equal weight. LEG 1: buy at close F, sell close T (5 returns). LEG 2 (reversal): buy LOSERS at close T, sell close T+5.
 Quarters: TRAIN 2005Q2-2015Q4, TEST 2016Q1-2026Q3 (Dec 2026 not yet happened).
 PLACEBO: same 5-day windows starting at F + k, k in {-30,-25,-20,-15,-10,+10,+15,+20,+25,+30} trading days (formation still QTD at F, no look-ahead).
PASS MARKS (both ideas, on TEST; 'trade' = stock-window for A, 'quarter' = the decile basket for B):
 M1 MONEY: the long leg (A: all windows; B: WINNERS leg 1, and separately LOSERS leg 2) net of 40bp raw return per trade > 0 on TEST AND in both TEST halves, AND abnormal net of 40bp > 0 on TEST.
 M2 SPECIFIC: TEST abnormal beats >= 90% of placebo windows AND TRAIN abnormal > 0.
 M3 PROOF (reported only, never a reason to drop): t of the monthly (A) / quarterly (B) mean abnormal on TEST >= 2.
 VERDICT: M1+M2 -> paper ledger / demo candidate; M1 only -> IN TESTING; M1 fails (lost money or error) -> closed.
 Also reported: worst year, worst quarter, per-year table, and the standing event/month check (src/research/event_check_trades.py) on each trade list written to runs/research/.
"""
import os, glob, sys, numpy as np, pandas as pd
os.chdir(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
COST = 0.0040
CONFIRM = os.environ.get('CONFIRM', '0') == '1'   # v2 rule for IDEA A, see docstring
def load():
    mem = pd.read_csv("data_stocks_sp500_membership.csv"); mem["s"] = pd.to_datetime(mem.start_date); mem["e"] = pd.to_datetime(mem.end_date)
    C, V = {}, {}
    for f in glob.glob("data_stocks/*.csv.gz"):
        t = os.path.basename(f).split(".csv")[0]
        try:
            x = pd.read_csv(f, index_col=0); x.index = pd.to_datetime(x.index).tz_localize(None).normalize(); x = x[~x.index.duplicated(keep="last")]
            C[t] = x["Close"]; V[t] = x["Volume"]
        except Exception: pass
    C = pd.DataFrame(C).sort_index(); V = pd.DataFrame(V).sort_index().reindex(C.index)
    us = C.notna().sum(axis=1) > 0.5 * C.notna().sum(axis=1).max()
    return mem, C[us], V[us]
def member_mask(mem, C):
    """boolean frame date x ticker: point-in-time member, has a price, close >= 5"""
    M = pd.DataFrame(False, index=C.index, columns=C.columns)
    for t, g in mem.groupby("ticker"):
        if t not in C.columns: continue
        for _, r in g.iterrows():
            m = (C.index >= r.s) & (True if pd.isna(r.e) else (C.index < r.e)); M.loc[m, t] = True
    return M & C.notna() & (C >= 5)
def stats(abn, raw, label, tcol=None):
    """abn, raw: arrays of per-trade returns (decimal)."""
    abn = np.asarray(abn); raw = np.asarray(raw)
    return f"{label:22s} n {len(abn):6d} | raw net {np.mean(raw-COST)*1e4:+7.1f}bp | abn gross {np.mean(abn)*1e4:+7.1f}bp net {np.mean(abn-COST)*1e4:+7.1f}bp | hit(raw net>0) {np.mean(raw-COST>0)*100:3.0f}%"
def monthly_t(dates, abn):
    dd = pd.DatetimeIndex(dates); s = pd.Series(np.asarray(abn), index=dd); s = s.groupby(dd.to_period("M")).mean()
    return s.mean() / (s.std(ddof=1) / np.sqrt(len(s))) if len(s) > 2 else float("nan"), len(s)
# ----------------------------------------------------------------------------------------------------------- IDEA A
def find_events(C, V, M):
    med = V.shift(1).rolling(60, min_periods=40).median()
    rv = V / med; rv = rv.where(M)  # only members, valid price
    xs = rv.median(axis=1); rvn = rv.div(xs, axis=0)
    cand = rvn >= 2.5
    loc = rvn.rolling(21, center=True, min_periods=1).max()  # +-10 trading days
    ev = cand & (rvn >= loc - 1e-12)
    out = {}
    for t in ev.columns:
        d = ev.index[ev[t].values]; out[t] = list(d)
    return out, rvn
def run_A(C, V, M):
    events, rvn = find_events(C, V, M)
    idx = C.index; lr = np.log(C).diff(); mkt = (C.pct_change()).where(M.shift(1, fill_value=False)).mean(axis=1)  # EW universe log return, membership known the day before
    n_ev_years = []
    rows = []
    last = idx[-1]
    for t, evs in events.items():
        if not evs: continue
        evs = pd.DatetimeIndex(evs)
        for y in range(2008 if CONFIRM else 2007, 2027):
            prev = evs[(evs >= pd.Timestamp(y - 1, 1, 1)) & (evs <= pd.Timestamp(y - 1, 12, 31))]
            if CONFIRM:  # v2: keep a last-year event only if an event of the year before sits within +-7 calendar days of (last year's date - 364)
                prev2 = evs[(evs >= pd.Timestamp(y - 2, 1, 1)) & (evs <= pd.Timestamp(y - 2, 12, 31))]
                prev = pd.DatetimeIndex([d for d in prev if (abs((prev2 - (d - pd.Timedelta(days=364))).days) <= 7).any()]) if len(prev2) else pd.DatetimeIndex([])
            pdates = [d + pd.Timedelta(days=364) for d in prev]
            kept = [];
            for p in sorted(pdates):
                pi = idx.searchsorted(p)  # first trading day on/after predicted date
                if pi >= len(idx): continue
                if kept and pi - kept[-1] < 20: continue
                kept.append(pi)
            for pi in kept:
                rows.append((t, y, pi))
    R = pd.DataFrame(rows, columns=["t", "y", "pi"])
    return R, events, lr, mkt, idx, rvn
def score_windows(R, C, M, lr, mkt, idx, shift=0, pre=5, post=1):
    out = []
    ci = {t: i for i, t in enumerate(C.columns)}
    L = lr.values; Mk = mkt.values; Mm = M.values
    for t, pi in zip(R.t.values, R.pi.values):
        a = pi - pre + shift; b = pi + post + shift  # buy close a, sell close b ; returns on days a+1..b
        if a < 1 or b >= len(idx): continue
        j = ci[t]
        if not Mm[a, j]: continue  # must be a tradable member with price >=5 on entry day
        seg = L[a + 1:b + 1, j]
        if np.isnan(seg).any(): continue
        raw = np.exp(seg.sum()) - 1; abn = raw - (np.prod(1 + np.nan_to_num(Mk[a + 1:b + 1])) - 1)
        out.append((idx[a], idx[b], t, raw, abn))
    return pd.DataFrame(out, columns=["t0", "t1", "tk", "raw", "abn"])
def idea_A(C, V, M):
    R, events, lr, mkt, idx, rvn = run_A(C, V, M)
    # sanity: events per stock-year, hit rate
    ev_all = [(t, d) for t, ds in events.items() for d in ds]; E = pd.DataFrame(ev_all, columns=["t", "d"]); E["y"] = E.d.dt.year
    cnt = E.groupby(["t", "y"]).size(); print(f"SANITY: inferred events per stock-year: mean {cnt.mean():.2f} (expect ~4), stocks with events {E.t.nunique()}")
    for t in ["JPM", "AAPL", "WMT"]:
        if t in events: print("   ", t, [str(d.date()) for d in events[t] if d.year == 2024])
    base = score_windows(R, C, M, lr, mkt, idx)
    # hit rate: actual inferred event inside the traded window
    ev_by = {t: pd.DatetimeIndex(ds) for t, ds in events.items()}
    hit = np.mean([((ev_by[r.tk] > r.t0) & (ev_by[r.tk] <= r.t1)).any() for r in base.itertuples()]); print(f"SANITY: share of predicted windows that contain an actual inferred event: {hit*100:.0f}%  (windows {len(base)})")
    tr = base[base.t0.dt.year <= 2015]; te = base[base.t0.dt.year >= 2016]; teA = te[te.t0.dt.year <= 2020]; teB = te[te.t0.dt.year >= 2021]
    for lab, d in [("TRAIN 2007-15", tr), ("TEST 2016-26", te), ("TEST A 2016-20", teA), ("TEST B 2021-26", teB)]:
        t_, nm = monthly_t(d.t0, d.abn); print(stats(d.abn, d.raw, lab), f"| monthly t(abn) {t_:+.2f} ({nm} months)")
    print("per year (TEST):", {int(y): (round(g.abn.mean() * 1e4, 1), round((g.raw.mean() - COST) * 1e4, 1)) for y, g in te.groupby(te.t0.dt.year)})
    # placebo
    ks = [-35, -30, -25, -20, -15, 15, 20, 25, 30, 35]; pa = {}
    for k in ks:
        d = score_windows(R, C, M, lr, mkt, idx, shift=k); d = d[d.t0.dt.year >= 2016]; pa[k] = d.abn.mean()
    real = te.abn.mean(); pv = np.array(list(pa.values()))
    print("PLACEBO shifts (TEST abn bp):", {k: round(v * 1e4, 1) for k, v in pa.items()}); print(f"real {real*1e4:+.1f}bp beats {np.mean(real > pv)*100:.0f}% of placebos")
    base[["t0", "t1", "tk", "raw", "abn"]].assign(bp=(base.raw - COST) * 1e4, t0=base.t0 + pd.Timedelta(hours=16), t1=base.t1 + pd.Timedelta(hours=16)).to_csv("runs/research/attention_A_trades.csv", index=False)
    return base
# ----------------------------------------------------------------------------------------------------------- IDEA B
def qends(idx):
    s = pd.Series(idx, index=idx); g = s.groupby([idx.year, idx.quarter]).max()
    return [pd.Timestamp(d) for d in g.values if pd.Timestamp(d).month in (3, 6, 9, 12)]
def run_B(C, M, shift=0):
    idx = C.index; qe = qends(idx); out = []
    ci = {t: i for i, t in enumerate(C.columns)}; Cv = C.values; Mm = M.values
    for q in range(1, len(qe)):
        T = idx.get_loc(qe[q]); P = idx.get_loc(qe[q - 1]); F = T - 5 + shift
        if qe[q] < pd.Timestamp(2005, 4, 1) or qe[q] > pd.Timestamp("2026-09-30"): continue
        a = F; b = F + 5
        if F <= P or b + 5 >= len(idx): continue
        ok = Mm[F] & ~np.isnan(Cv[P]) & ~np.isnan(Cv[b]) & (Cv[P] > 0)
        cols = np.where(ok)[0]
        if len(cols) < 100: continue
        qtd = Cv[F, cols] / Cv[P, cols] - 1; n = max(10, int(round(0.10 * len(cols)))); order = np.argsort(qtd); Lc = cols[order[:n]]; Wc = cols[order[-n:]]
        rr = Cv[b, cols] / Cv[a, cols] - 1; U = np.nanmean(rr); rW = np.nanmean(Cv[b, Wc] / Cv[a, Wc] - 1); rL = np.nanmean(Cv[b, Lc] / Cv[a, Lc] - 1)
        rec = dict(q=qe[q], F=idx[F], T=idx[b], n=n, U=U, W=rW, L=rL)
        if shift == 0:  # reversal leg: buy LOSERS at T, sell T+5
            T0 = T; T5 = T0 + 5; ok2 = ~np.isnan(Cv[T0, Lc]) & ~np.isnan(Cv[T5, Lc]); u2 = np.nanmean(Cv[T5, cols] / Cv[T0, cols] - 1)
            rec.update(L2=np.nanmean(Cv[T5, Lc] / Cv[T0, Lc] - 1), U2=u2, W2=np.nanmean(Cv[T5, Wc] / Cv[T0, Wc] - 1), T0=idx[T0], T5=idx[T5])
        out.append(rec)
    return pd.DataFrame(out)
def idea_B(C, M):
    r = run_B(C, M)
    r["Wabn"] = r.W - r.U; r["Labn"] = r.L - r.U; r["spread"] = r.W - r.L
    r["L2abn"] = r.L2 - r.U2; r["W2abn"] = r.W2 - r.U2
    tr = r[r.q <= "2015-12-31"]; te = r[r.q >= "2016-01-01"]; teA = te[te.q <= "2020-12-31"]; teB = te[te.q >= "2021-01-01"]
    def line(lab, d, leg, rawc, abnc):
        t = d[abnc].mean() / (d[abnc].std(ddof=1) / np.sqrt(len(d))) if len(d) > 2 else float("nan")
        return f"{lab:16s} {leg:22s} q {len(d):3d} | raw net {np.mean(d[rawc]-COST)*1e4:+7.1f}bp | abn gross {d[abnc].mean()*1e4:+7.1f}bp net {np.mean(d[abnc]-COST)*1e4:+7.1f}bp | hit {np.mean(d[rawc]-COST>0)*100:3.0f}% | worst {np.min(d[rawc]-COST)*1e2:+.1f}% | t {t:+.2f}"
    for leg, rc, ac in [("LEG1 long WINNERS", "W", "Wabn"), ("   (LOSERS, info)", "L", "Labn"), ("   W minus L spread", "spread", "spread"), ("LEG2 long LOSERS +5d", "L2", "L2abn")]:
        for lab, d in [("TRAIN 05-15", tr), ("TEST 16-26", te), ("TEST A 16-20", teA), ("TEST B 21-26", teB)]:
            print(line(lab, d, leg, rc, ac))
    # placebo for leg1 and leg2
    ks = [-30, -25, -20, -15, -10, 10, 15, 20, 25, 30]; pl = {}
    for k in ks:
        p = run_B(C, M, shift=k); p["Wabn"] = p.W - p.U; p["spread"] = p.W - p.L; p = p[p.q >= "2016-01-01"]; pl[k] = (p.Wabn.mean(), p.spread.mean())
    rw = te.Wabn.mean(); rs = te.spread.mean(); print("PLACEBO leg1 WINNERS abn (bp):", {k: round(v[0] * 1e4, 1) for k, v in pl.items()})
    print(f"real WINNERS abn {rw*1e4:+.1f}bp beats {np.mean(rw > np.array([v[0] for v in pl.values()]))*100:.0f}% ; real spread {rs*1e4:+.1f}bp beats {np.mean(rs > np.array([v[1] for v in pl.values()]))*100:.0f}%")
    # leg2 placebo: shift the reversal window start by k after T (T+k .. T+k+5)
    idx = C.index; Cv = C.values; Mm = M.values; qe = qends(idx); pl2 = []
    for k in [10, 15, 20, 25, 30, -10, -15, -20]:
        vals = []
        for q in range(1, len(qe)):
            if qe[q] < pd.Timestamp(2016, 1, 1) or qe[q] > pd.Timestamp("2026-09-30"): continue
            T = idx.get_loc(qe[q]); P = idx.get_loc(qe[q - 1]); F = T - 5
            if F <= P or T + k + 5 >= len(idx): continue
            ok = Mm[F] & ~np.isnan(Cv[P]) & (Cv[P] > 0); cols = np.where(ok)[0]; qtd = Cv[F, cols] / Cv[P, cols] - 1; n = max(10, int(round(0.10 * len(cols)))); Lc = cols[np.argsort(qtd)[:n]]
            a, b = T + k, T + k + 5; vals.append(np.nanmean(Cv[b, Lc] / Cv[a, Lc] - 1) - np.nanmean(Cv[b, cols] / Cv[a, cols] - 1))
        pl2.append(np.mean(vals))
    r2 = te.L2abn.mean(); print(f"LEG2 real LOSERS +5d abn {r2*1e4:+.1f}bp beats {np.mean(r2 > np.array(pl2))*100:.0f}% of placebo shifts ({[round(v*1e4,1) for v in pl2]})")
    # trade lists for the event check (per quarter basket, bp raw net)
    r[["F", "T", "W"]].assign(bp=(r.W - COST) * 1e4).rename(columns={"F": "t0", "T": "t1"})[["t0", "t1", "bp"]].assign(t0=lambda d: d.t0 + pd.Timedelta(hours=16), t1=lambda d: d.t1 + pd.Timedelta(hours=16)).to_csv("runs/research/attention_B_leg1_trades.csv", index=False)
    r[["T0", "T5", "L2"]].assign(bp=(r.L2 - COST) * 1e4).rename(columns={"T0": "t0", "T5": "t1"})[["t0", "t1", "bp"]].assign(t0=lambda d: d.t0 + pd.Timedelta(hours=16), t1=lambda d: d.t1 + pd.Timedelta(hours=16)).to_csv("runs/research/attention_B_leg2_trades.csv", index=False)
    return r
if __name__ == "__main__":
    which = sys.argv[1] if len(sys.argv) > 1 else "AB"
    mem, C, V = load(); M = member_mask(mem, C); print("price files", C.shape[1], "dates", C.index[0].date(), C.index[-1].date(), "members/day mean", int(M.sum(axis=1).mean()))
    if "A" in which: print("\n=== IDEA A: earnings-announcement premium ==="); idea_A(C, V, M)
    if "B" in which: print("\n=== IDEA B: quarter-end window dressing ==="); idea_B(C, M)
