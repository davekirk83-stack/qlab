"""Doc 364A — TAX-LOSS SELLING THEN REBOUND (new idea, 7 Dec 2026). RULES AND PASS MARKS FIXED BEFORE THE RUN.
WHO IS FORCED: US taxable holders harvest the year's capital losses before 31 Dec (sell the stocks that fell most that year), and funds drop the year's losers
before year-end reports ('window dressing'). That selling is calendar-driven, not information-driven, so it should push the year's biggest losers below value
into mid-December; when it stops, they should bounce relative to the market in early January (Roll 1983; Reinganum 1983; Grinblatt-Moskowitz 2004).
ACCOUNT: a share account held ~one month (no funding), or IG share spread bets (funding 6.5%/yr charged on the nights held, reported separately).
RULES (nothing tuned; one primary window):
 Universe each year Y: S&P 500 members at the formation date (point-in-time, data_stocks_sp500_membership.csv) that have a price file, with a valid close on base,
 formation, entry and exit dates and a close >= $5 on the formation date.
 Base = last trading day of Y-1. Formation F = last trading day on or before 30 Nov Y. YTD = close(F)/close(base)-1.
 LOSERS = lowest 10% of YTD (rounded, min 10 names); WINNERS = highest 10%. Equal weight.
 PRIMARY WINDOW: buy at the close on or before 15 Dec Y, sell at the close on or before 15 Jan Y+1 (about 21 trading days).
 Cost: 40bp round trip per name (stated assumption, not IG-checked). Spread-bet variant adds 6.5%/yr funding x calendar nights.
 Formation years 2006-2025 (exit Jan 2007-Jan 2026). TRAIN Y 2006-2015 (shown), TEST Y 2016-2025 (verdict), TEST halves 2016-20 / 2021-25.
 Price file: column Close of data_stocks/<ticker>.csv.gz (as stored; assumed adjusted for splits/dividends).
SURVIVORSHIP: price files exist for only part of past index members (printed per year). Delisted losers are missing, which flatters the LOSERS leg. So the
 abnormal figure on LOSERS is an upper bound; coverage is reported and the WINNERS leg (less affected) is shown beside it.
PLACEBO / BENCHMARK-TILT CONTROL: same LOSERS decile (formed 30 Nov, so no look-ahead) held for a same-length window starting k calendar days AFTER 15 Dec,
 k = 30,45,...,330. Real window abnormal (LOSERS minus universe) must beat 90% of the placebo-window abnormals on TEST.
PASS MARKS:
 M1 MONEY: LOSERS net of cost (share account) mean per year > 0 on TEST and in both TEST halves; and abnormal (LOSERS minus universe equal weight) > 0 on TEST and in both halves.
 M2 SPECIFIC: TEST real abnormal beats >= 90% of placebo windows, and TRAIN abnormal > 0.
 M3 PROOF (reported only): t of yearly abnormal on TEST >= 2.
 Verdict: M1+M2 -> paper ledger / demo candidate; M1 only -> IN TESTING; M1 fails -> closed (lost money or error)."""
import os, glob, numpy as np, pandas as pd
os.chdir(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
COST = 0.0040; FUND = 0.065
def load_all():
    mem = pd.read_csv("data_stocks_sp500_membership.csv"); mem["s"] = pd.to_datetime(mem.start_date); mem["e"] = pd.to_datetime(mem.end_date)
    have = {os.path.basename(f).split(".csv")[0]: f for f in glob.glob("data_stocks/*.csv.gz")}
    P = {}
    for t, f in have.items():
        try:
            x = pd.read_csv(f, index_col=0); x.index = pd.to_datetime(x.index).tz_localize(None).normalize(); c = x["Close"]; P[t] = c[~c.index.duplicated(keep="last")]
        except Exception: pass
    df = pd.DataFrame(P).sort_index(); us = df.notna().sum(axis=1) > 0.5 * df.notna().sum(axis=1).max()  # US trading days only (FTSE files add UK-only days, e.g. US holidays)
    return mem, df[us]
def last_on_or_before(idx, d):
    j = idx.searchsorted(d, side="right") - 1; return idx[j] if j >= 0 else None
def year_run(px, mem, Y, entry_off=0, k=0):
    idx = px.index; base = last_on_or_before(idx, pd.Timestamp(Y - 1, 12, 31)); F = last_on_or_before(idx, pd.Timestamp(Y, 11, 30))
    en = last_on_or_before(idx, pd.Timestamp(Y, 12, 15) + pd.Timedelta(days=k)); ex = last_on_or_before(idx, pd.Timestamp(Y + 1, 1, 15) + pd.Timedelta(days=k))
    if ex is None or ex > px.index[-1] or en >= ex: return None
    m = mem[(mem.s <= F) & (mem.e.isna() | (mem.e > F))].ticker.tolist(); n_mem = len(m); m = [t for t in m if t in px.columns]
    d = px.loc[[base, F, en, ex], m].dropna(axis=1); d = d.loc[:, d.loc[F] >= 5]
    if d.shape[1] < 60: return None
    ytd = d.loc[F] / d.loc[base] - 1; n = max(10, int(round(0.10 * len(ytd)))); order = ytd.sort_values()
    L = order.index[:n]; W = order.index[-n:]; ret = d.loc[ex] / d.loc[en] - 1
    nights = (ex - en).days
    return dict(Y=Y, n_mem=n_mem, n_have=len(m), n_univ=d.shape[1], n=n, L=ret[L].mean(), W=ret[W].mean(), U=ret.mean(), nights=nights, ytd_L=ytd[L].mean(), en=en, ex=ex)
def summarize(rows, label):
    r = pd.DataFrame(rows); 
    if r.empty: print(label, "no rows"); return r
    r["L_net"] = r.L - COST; r["L_abn"] = r.L - r.U; r["W_abn"] = r.W - r.U; r["L_net_sb"] = r.L - COST - FUND * r.nights / 365
    print(f"{label:24s} yrs {len(r):2d} | LOSERS net {r.L_net.mean()*100:+6.2f}% (spread-bet {r.L_net_sb.mean()*100:+6.2f}%) hit {np.mean(r.L_net>0)*100:3.0f}% | LOSERS abn {r.L_abn.mean()*100:+6.2f}% | WINNERS abn {r.W_abn.mean()*100:+6.2f}% | univ {r.U.mean()*100:+5.2f}% | worst yr net {r.L_net.min()*100:+6.1f}% | t(abn) {r.L_abn.mean()/(r.L_abn.std(ddof=1)/np.sqrt(len(r))) if len(r)>2 else float('nan'):+.2f}")
    return r
if __name__ == "__main__":
    mem, px = load_all(); print("price files", px.shape[1])
    runs = {Y: year_run(px, mem, Y) for Y in range(2006, 2026)}; runs = {Y: v for Y, v in runs.items() if v}
    for Y, v in runs.items(): print(f"  {Y}: members {v['n_mem']} with files {v['n_have']} used {v['n_univ']} decile {v['n']} | losers YTD {v['ytd_L']*100:+6.1f}% -> window {v['L']*100:+6.2f}% univ {v['U']*100:+5.2f}% winners {v['W']*100:+6.2f}%")
    tr = summarize([v for Y, v in runs.items() if Y <= 2015], "TRAIN 2006-15"); te = summarize([v for Y, v in runs.items() if Y >= 2016], "TEST 2016-25")
    summarize([v for Y, v in runs.items() if 2016 <= Y <= 2020], "TEST A 2016-20"); summarize([v for Y, v in runs.items() if Y >= 2021], "TEST B 2021-25")
    cov = np.mean([v["n_have"] / v["n_mem"] for Y, v in runs.items() if Y >= 2016]); print(f"coverage TEST mean {cov*100:.0f}% (train {np.mean([v['n_have']/v['n_mem'] for Y,v in runs.items() if Y<=2015])*100:.0f}%)")
    # placebo windows
    ks = list(range(30, 331, 15)); pa = []
    for k in ks:
        rr = [year_run(px, mem, Y, k=k) for Y in range(2016, 2026)]; rr = [x for x in rr if x]
        if rr: pa.append(np.mean([x["L"] - x["U"] for x in rr]))
    real = (te.L - te.U).mean(); print(f"PLACEBO windows (k=30..330 days later, n={len(pa)}): real LOSERS abnormal {real*100:+.2f}% beats {np.mean(real > np.array(pa))*100:.0f}% ; placebo median {np.median(pa)*100:+.2f}%, range {min(pa)*100:+.2f}..{max(pa)*100:+.2f}")
    # secondary windows (reported only): selling leg 30 Nov->15 Dec and January calendar month
    sec = []
    for Y in range(2016, 2026):
        v = year_run(px, mem, Y);  
    print("done")
