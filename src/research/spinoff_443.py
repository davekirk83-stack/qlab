"""Doc 443. SPIN-OFF FORCED-SELLING DRIFT (share account held 3-12 months).  Rules and pass marks fixed BEFORE the run.

WHERE IT CAME FROM / WHY: when a parent spins a subsidiary off, every holder of the parent (index funds, mandate-bound
institutions) receives shares of a company that is usually much smaller and often not in their index or mandate. They sell
because they must, not because of value, so the new shares are pushed down in the first weeks and then drift back as
the sellers finish. Few people trade it (no analyst coverage at first). Published: Cusatis-Miles-Woolridge 1993, McConnell-
Ovtchinnikov 2004. NOT tested in any earlier doc. Not a copy-the-disclosures test.

EVENT LIST (fixed): companies that filed SEC Form 10-12B (the spin-off registration) from the quarterly EDGAR index (data_fund/spinoffs/
form10_filings.csv, filed 2008-2026), CIK matched to the SEC list of current NYSE/Nasdaq companies, whose price history in
data_fund/wide_px/monthly_adj.csv.gz STARTS (first month with a price) 20-540 days after the first Form 10 filing and at or after
2009-03 (so it is a new listing, not an old company). Form 10 is also filed by non-spin-off registrants (shells, REIT carve-outs,
biotech mergers); no manual cleaning is done: noise is part of the test.
FLOORS at entry: price >= $2 (monthly_raw) and monthly dollar volume >= $2m (about $100k a day).
ENTRY (primary, E1): close of the first month-end with a price (listing month). Variant E2: close of the next month-end.
HOLD: 12 months primary; 3 and 6 months secondary. Cost 1.0% round trip (assumed: thin new share, quoted spread + dealing).
BENCHMARK: equal-weight mean return over the same window of every stock in the panel meeting the same floors at the entry month
and with price history of >= 24 months (seasoned). CONTROL: non-Form-10 new listings (IPO-type) by the same rules.
SPLIT: TRAIN entries 2009-2016, TEST entries 2017-2025 (12-month exit by Dec 2026). No parameter is fitted; variants are
E1/E2 x 3/6/12 months = 6, all logged in the register.

PASS MARKS (answer 1 = made money, answer 2 = proven; kept separate):
 M1 MONEY: mean net return after cost > 0 AND mean net abnormal vs benchmark > 0 in BOTH TRAIN and TEST (12m, E1).
 M2 PROOF: entry-year-clustered t of the abnormal >= 2.0 on all events AND >= 100 events.  Failing M2 alone does NOT close it: it goes to
 paper tracking.   CLOSE only if M1 fails (lost money) or the result is an error.
Event/month check: single long-hold; reported by listing calendar month only (not a sit-out proposal).
"""
import os, sys, numpy as np, pandas as pd
sys.path.insert(0, "src/engine")
OUT = "runs/research/spinoff_443"; os.makedirs(OUT, exist_ok=True)
adj = pd.read_csv("data_fund/wide_px/monthly_adj.csv.gz", index_col=0, parse_dates=True)
raw = pd.read_csv("data_fund/wide_px/monthly_raw.csv.gz", index_col=0, parse_dates=True)
dv = pd.read_csv("data_fund/wide_px/monthly_dollar_volume.csv.gz", index_col=0, parse_dates=True)
f = pd.read_csv("data_fund/spinoffs/form10_filings.csv", dtype={"cik": str})
u = pd.read_csv("data_fund/universe/sec_listed_2026-12-22.csv", dtype={"cik": str})
COST = 0.01
first = adj.apply(lambda s: s.first_valid_index())
fl = f.groupby("cik").filed.min().reset_index(); fl["filed"] = pd.to_datetime(fl.filed)
ev = fl.merge(u, on="cik"); ev["listed"] = ev.ticker.map(first)
ev = ev[ev.ticker.isin(adj.columns) & ev.listed.notna()].copy()
ev["lag"] = (ev.listed - ev.filed).dt.days
EV = ev[(ev.lag >= 20) & (ev.lag <= 540) & (ev.listed >= "2009-03-01")].drop_duplicates("ticker")
form10_tickers = set(ev.ticker)
# seasoned flag: months of history before t
hist = adj.notna().cumsum()
idx = adj.index
def win_ret(t_i, h):
    if t_i + h >= len(idx): return None
    return adj.iloc[t_i + h] / adj.iloc[t_i] - 1
_bc = {}
def bench(t_i, h, exclude):
    k = (t_i, h)
    if k in _bc: return _bc[k]
    _bc[k] = _bench(t_i, h, form10_tickers); return _bc[k]
def _bench(t_i, h, exclude):
    r = win_ret(t_i, h)
    if r is None: return np.nan, np.nan
    ok = (raw.iloc[t_i] >= 2) & (dv.iloc[t_i] >= 2e6) & (hist.iloc[t_i] > 24) & r.notna()
    ok &= ~adj.columns.isin(exclude)
    return r[ok].mean(), r[ok].median()
def run(tickers, entry_off, h, label):
    rows = []
    for tk in tickers:
        t0 = idx.get_loc(first[tk]) + entry_off
        if t0 >= len(idx) or t0 < 0: continue
        if not (raw[tk].iloc[t0] >= 2 and dv[tk].iloc[t0] >= 2e6): continue
        r = win_ret(t0, h)
        if r is None or pd.isna(r[tk]): continue
        bm, bmed = bench(t0, h, None)
        rows.append(dict(tk=tk, entry=idx[t0], year=idx[t0].year, month=idx[t0].month, ret=r[tk] - COST, bm=bm,
                         ab=(r[tk] - COST) - bm))
    return pd.DataFrame(rows)
def summ(d, name):
    if len(d) == 0: print(name, "no events"); return {}
    yr = d.groupby("year").ab.mean()
    t_yr = yr.mean() / (yr.std(ddof=1) / np.sqrt(len(yr))) if len(yr) > 2 else np.nan
    t_ev = d.ab.mean() / (d.ab.std(ddof=1) / np.sqrt(len(d)))
    s = dict(n=len(d), net=d.ret.mean(), med=d.ret.median(), bm=d.bm.mean(), ab=d.ab.mean(), ab_med=d.ab.median(), hit=(d.ab > 0).mean(),
             t_year=t_yr, t_ev=t_ev, worst_yr=yr.min(), yrs_pos=f"{(yr>0).sum()}/{len(yr)}")
    print(f"{name:34s} n={s['n']:3d} net {s['net']*100:+6.1f}% med {s['med']*100:+6.1f}% bench {s['bm']*100:+5.1f}% abn {s['ab']*100:+6.1f}% (med {s['ab_med']*100:+5.1f}) hit {s['hit']*100:3.0f}% t_year {s['t_year']:+.2f} t_ev {s['t_ev']:+.2f} worst-yr {s['worst_yr']*100:+.1f}% yrs+ {s['yrs_pos']}")
    return s
if __name__ == "__main__":
    print("events:", len(EV), "form10 tickers matched:", len(form10_tickers))
    EV.to_csv(f"{OUT}/events.csv", index=False)
    ctrl = [c for c in adj.columns if c not in form10_tickers and first[c] >= pd.Timestamp("2009-03-01")]
    res = {}
    for off, en in [(0, "E1"), (1, "E2")]:
        for h in (3, 6, 12):
            d = run(EV.ticker, off, h, "spin"); d["grp"] = "spin"
            c = run(ctrl, off, h, "ctrl"); c["grp"] = "ctrl"
            d.to_csv(f"{OUT}/trades_{en}_{h}m.csv", index=False); c.to_csv(f"{OUT}/ctrl_{en}_{h}m.csv", index=False)
            print(f"--- {en} hold {h}m")
            summ(d, "ALL spin"); summ(d[d.year <= 2016], "TRAIN 2009-16"); summ(d[d.year >= 2017], "TEST 2017-25"); summ(c, "CONTROL new non-Form10")
    d = pd.read_csv(f"{OUT}/trades_E1_12m.csv")
    print("--- by listing calendar month (E1 12m, abnormal)"); print((d.groupby("month").ab.agg(["count", "mean"]) * [1, 100]).round(1).T.to_string())
    print("--- by entry year"); print((d.groupby("year").ab.agg(["count", "mean"]) * [1, 100]).round(1).T.to_string())
