"""Doc 443 part B. IPO LOCK-UP EXPIRY AND NEW-LISTING FADE (short side; IG share spread bet).  Rules and pass marks fixed BEFORE the run.

WHERE IT CAME FROM / WHY: insiders and pre-IPO investors are barred from selling for about 180 days; when the bar lifts, a large
block of stock that nobody could sell becomes sellable at once (forced-supply date known in advance). Published effect is small
(Field-Hanka 2001, about -1.5% over the expiry window) but it sits on top of the long-run weakness of new listings (Ritter). The
open item in docs 380, 388, 389. The short side is DK's stated weak suit (10 Nov). Survivorship in this data works AGAINST a short
(delisted failures are missing), so a positive short result here is conservative.

EVENTS (fixed): every company first priced in data_fund/wide_px/monthly_adj.csv.gz at or after 2009-03 that is NOT in the Form 10
(spin-off) list, i.e. IPO / direct listing / de-SPAC type new listings (noise included). First priced month = L.
FLOORS at entry month: price >= $2, monthly dollar volume >= $2m.
BENCHMARK: equal-weight mean over same window of seasoned (>24 months) stocks meeting the same floors.
COST: short side 1.5% round trip (spread on thin new names) plus borrow/financing 4% a year on the days held.
A. LOCK-UP WINDOW: short at end of month L+5, cover end of month L+7 (brackets day 180). Placebo windows of equal length: L+2..L+4,
   L+8..L+10, L+10..L+12. TRAIN = entries 2009-2016 (L), TEST = 2017-2024.
B. NEW-LISTING FADE: short at end of L+1, cover end of L+13 (12 months).
PASS MARKS: M1 MONEY (short, net of cost): mean net abnormal profit > 0 in BOTH TRAIN and TEST. M2 PROOF: month-cluster t >= 2 and >= 100 events,
A must also beat all three placebo windows in TEST. Failing M2 only -> paper tracking, not closed. Lost money (M1) -> closed.
Also report the worst single-event loss on the short (squeeze risk) and the 5% worst.
"""
import os, numpy as np, pandas as pd
OUT = "runs/research/spinoff_443"; os.makedirs(OUT, exist_ok=True)
adj = pd.read_csv("data_fund/wide_px/monthly_adj.csv.gz", index_col=0, parse_dates=True)
raw = pd.read_csv("data_fund/wide_px/monthly_raw.csv.gz", index_col=0, parse_dates=True)
dv = pd.read_csv("data_fund/wide_px/monthly_dollar_volume.csv.gz", index_col=0, parse_dates=True)
f = pd.read_csv("data_fund/spinoffs/form10_filings.csv", dtype={"cik": str}); u = pd.read_csv("data_fund/universe/sec_listed_2026-12-22.csv", dtype={"cik": str})
f10 = set(f.merge(u, on="cik").ticker)
first = adj.apply(lambda s: s.first_valid_index()); idx = adj.index; hist = adj.notna().cumsum()
ctrl = [c for c in adj.columns if c not in f10 and first[c] >= pd.Timestamp("2009-03-01")]
_bc = {}
def bench(t, h):
    if (t, h) in _bc: return _bc[(t, h)]
    r = adj.iloc[t + h] / adj.iloc[t] - 1
    ok = (raw.iloc[t] >= 2) & (dv.iloc[t] >= 2e6) & (hist.iloc[t] > 24) & r.notna() & ~adj.columns.isin(f10 | set(ctrl))
    _bc[(t, h)] = r[ok].mean(); return _bc[(t, h)]
def window(a, b, label):
    rows = []; h = b - a
    for tk in ctrl:
        L = idx.get_loc(first[tk]); t = L + a
        if t + h >= len(idx): continue
        if not (raw[tk].iloc[t] >= 2 and dv[tk].iloc[t] >= 2e6): continue
        r = adj[tk].iloc[t + h] / adj[tk].iloc[t] - 1
        if pd.isna(r): continue
        bm = bench(t, h); cost = 0.015 + 0.04 * h / 12
        rows.append(dict(tk=tk, entry=idx[t], year=idx[t].year, ym=idx[t].strftime("%Y-%m"), stock=r, bm=bm, short_ab=-(r - bm) - cost))
    d = pd.DataFrame(rows); d.to_csv(f"{OUT}/lockup_{label}.csv", index=False); return d
def S(d, name):
    if len(d) == 0: print(name, "none"); return
    ym = d.groupby("ym").short_ab.mean(); t = ym.mean() / (ym.std(ddof=1) / np.sqrt(len(ym)))
    print(f"{name:26s} n={len(d):4d} short net abn {d.short_ab.mean()*100:+6.2f}% med {d.short_ab.median()*100:+6.2f}% hit {(d.short_ab>0).mean()*100:3.0f}% t_month {t:+.2f} worst {d.short_ab.min()*100:+.0f}% p5 {d.short_ab.quantile(.05)*100:+.0f}%")
if __name__ == "__main__":
    print("new-listing events:", len(ctrl))
    for lab, a, b in [("A_lockup_L5_L7", 5, 7), ("P1_L2_L4", 2, 4), ("P2_L8_L10", 8, 10), ("P3_L10_L12", 10, 12), ("B_fade_L1_L13", 1, 13)]:
        d = window(a, b, lab); print("---", lab)
        S(d, "ALL"); S(d[d.year <= 2016], "TRAIN 2009-16"); S(d[(d.year >= 2017) & (d.year <= 2024)], "TEST 2017-24")
