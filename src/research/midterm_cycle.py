"""Doc 373B — THE POST-MIDTERM YEAR (US political cycle; share account held for months). RULES AND PASS MARKS FIXED BEFORE THE RUN. 13 Dec 2026.
WHERE IT CAME FROM: the 4-year US political cycle is a published almanac pattern (Stock Trader's Almanac; Allvine & O'Neill 1980; Nordhaus political business cycle 1975): a president spends political capital on unpopular measures in years 1-2, then the White House and
Congress have every reason to put stimulus and good news in front of voters in years 3-4. The midterm election itself removes the largest source of policy uncertainty for two years (the result is known), so the market stops pricing 'what if'.
Nobody is forced to buy: this is a REAL-WORLD EVENT that moves a price in a predictable direction through the incentive structure, which is the reason it is different from the flow ideas. It is a calendar effect at heart, so the marks below demand
that it beats the other three phases of the cycle and the unconditional 12-month return, not just be positive (stocks go up most years).
ACCOUNT: a share account / index ETF held 12 months (or IG share/index spread bet on S&P 500, funding charged). ONE decision every four years: the next midterm after this one is 2030. This is the 2026 window (election day 3 Nov 2026), already open, so the
test is about whether to HOLD equities through Nov 2027 and how much weight to give the cycle. Cannot and does not say anything about size beyond the history.
DEFINITIONS (nothing tuned):
 Election day E(Y) = the Tuesday after the first Monday of November of year Y, for EVERY year 1930..2025 (not only election years). Entry = close on E(Y) (first close on/after E if closed; SPX data data_hist/SPX_yahoo.csv, 1927-12-30..2026-11-09, price index, no dividends).
 Exit = first close on/after E(Y) + 365 calendar days. W12 = exit/entry - 1. W6 = first close on/after E + 182 days. Phase of year Y = Y mod 4: 2 = MIDTERM (1930, 34 ... 2022), 3 = pre-election, 0 = presidential election year, 1 = post-election.
 Costs: share/ETF 10bp round trip, no financing (cash account). For an IG spread bet: 7%/365 funding x 365 nights = 7% of notional is charged ON TOP, shown only as a column 'after 7% funding' (long spread bet is unattractive over 12 months).
 UNCONDITIONAL benchmark: mean W12 over every trading day in 1930..2025 (starts), and over the Nov-election-day-date of all four phases (the phase comparison).
SPLITS: all midterm windows 1930..2022 (24 events) = the history; HALF A 1930..1974 (12 events) / HALF B 1978..2022 (12 events); never tuned. The CONFIRMATION series is DJIA (data_hist/DJI_yahoo.csv) with the same dates.
The 2026 window (3 Nov 2026 to the last data 9 Nov 2026) is NOT in the sample (incomplete) and is only quoted for progress.
PASS MARKS:
 M1 MONEY: mean W12 after the midterm election net of costs > 0, positive in >= 80% of the 24 events AND mean > 0 in both halves.
 M2 SPECIFIC: mean midterm-phase W12 exceeds the mean of the other three phases AND exceeds the unconditional all-days 12-month mean by >= 4 percentage points; and the midterm phase RANKS FIRST of the four phases in BOTH halves.
 M3 CONFIRM: same on DJIA (M1 and M2 mean comparisons).
 M4 PROOF (reported only): t of the 24 midterm W12 minus benchmark >= 2 (each event is one 12-month window; the number of windows is small by construction, so M4 is expected to be close).
 Verdict: M1+M2+M3 -> PAPER/HOLD candidate; M1 only (or M1+M2) -> IN TESTING (it will stay: only one event every four years); M1 fails -> closed.
Event check (CPI/FOMC/payrolls) and calendar months are not meaningful for a single 12-month window and are not run (stated, not skipped silently)."""
import os, numpy as np, pandas as pd
os.chdir(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
COST = 0.0010
def elec(y):
    d = pd.Timestamp(year=y, month=11, day=1)
    while d.dayofweek != 0: d += pd.Timedelta(days=1)
    return d + pd.Timedelta(days=1)
def load(f):
    x = pd.read_csv(f); x["Date"] = pd.to_datetime(x.Date); return x.set_index("Date").Close
def win(c, e, days):
    i0 = c.index.searchsorted(e); i1 = c.index.searchsorted(e + pd.Timedelta(days=days))
    if i1 >= len(c) or i0 >= len(c): return None
    return c.iloc[i1] / c.iloc[i0] - 1
def run(f, label):
    c = load(f); rows = []
    for y in range(1930, 2026):
        e = elec(y)
        if c.index[0] > e: continue
        w12 = win(c, e, 365); w6 = win(c, e, 182)
        if w12 is None: continue
        rows.append(dict(y=y, phase=y % 4, w12=w12, w6=w6))
    D = pd.DataFrame(rows).set_index("y")
    # unconditional 12m forward return, all start days 1930-2025
    s = c[(c.index >= "1930-01-01") & (c.index < "2025-12-31")]; j = c.index.searchsorted(s.index + pd.Timedelta(days=365)); ok = j < len(c)
    unc = (c.iloc[j[ok]].values / s.values[ok] - 1).mean()
    print(f"\n===== {label}: {len(D)} windows; unconditional all-days 12m mean {unc*100:+.1f}% =====")
    names = {2: "MIDTERM (Y mod 4 = 2)", 3: "pre-election (3)", 0: "election year (0)", 1: "post-election (1)"}
    for p in (2, 3, 0, 1):
        g = D[D.phase == p].w12; print(f"  {names[p]:24s} n {len(g):2d} mean {g.mean()*100:+6.1f}% median {g.median()*100:+6.1f}% up {np.mean(g>0)*100:3.0f}% worst {g.min()*100:+6.1f}%  | first half (<=1974) {g[g.index<=1974].mean()*100:+6.1f}% second half (>=1978) {g[g.index>=1978].mean()*100:+6.1f}%")
    m = D[D.phase == 2]; net = m.w12 - COST
    print(f"  MIDTERM net of 10bp: mean {net.mean()*100:+.1f}% up {np.mean(net>0)*100:.0f}% | half A {net[net.index<=1974].mean()*100:+.1f}% (n {int((net.index<=1974).sum())}), half B {net[net.index>=1978].mean()*100:+.1f}% (n {int((net.index>=1978).sum())}) | after 7% funding (spread bet): {(net.mean()-0.07)*100:+.1f}%")
    ex = m.w12 - unc; t = ex.mean() / (ex.std(ddof=1) / np.sqrt(len(ex)))
    print(f"  midterm minus unconditional: {ex.mean()*100:+.1f}pp  t {t:+.2f} | minus other-3-phases mean: {(m.w12.mean()-D[D.phase!=2].w12.mean())*100:+.1f}pp")
    for lo, hi, nm in ((1930, 1974, "A"), (1978, 2022, "B")):
        Dh = D[(D.index >= lo) & (D.index <= hi)]
        if (Dh.phase == 2).sum() == 0: print(f"  half {nm}: no midterm events in this series"); continue
        rk = Dh.groupby("phase").w12.mean().rank(ascending=False)
        print(f"  half {nm}: phase means {dict((names[p][:8], round(v*100,1)) for p, v in Dh.groupby('phase').w12.mean().items())} midterm rank {int(rk[2])}/4")
    print("  MIDTERM events (year: W12 / W6):", "  ".join(f"{y}:{r.w12*100:+.0f}/{r.w6*100:+.0f}" for y, r in m.iterrows()))
    e = elec(2026); i0 = c.index.searchsorted(e); print(f"  2026 window so far: entry {c.index[i0].date()} {c.iloc[i0]:.0f} -> last {c.index[-1].date()} {c.iloc[-1]:.0f} = {(c.iloc[-1]/c.iloc[i0]-1)*100:+.1f}% (incomplete)")
    return D
if __name__ == "__main__":
    run("data_hist/SPX_yahoo.csv", "S&P 500 (primary)"); run("data_hist/DJI_yahoo.csv", "DJIA (confirmation)")
