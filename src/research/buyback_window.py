"""Doc 355 — CORPORATE BUYBACK WINDOW (new idea, 5 Dec 2026). RULES AND PASS MARKS FIXED BEFORE THE RUN.
WHO IS FORCED / ABSENT: US companies are the biggest single net buyer of their own shares. They may not buy while holding unreleased results, so most buyback
programmes go quiet ('blackout') from about two weeks before each quarter-end until results are out (mid-Jan to mid-Feb, etc.). The bid returns in the 'open window'.
Idea: the index drifts up more in the open window than in the blackout. Account type: IG spread-bet on US Tech 100 / US 500 held through windows (funding charged),
or an index tracker in a share account (same dates, no funding).
RULES (nothing tuned): OPEN window = from the 10th of the quarter's 2nd month to the 14th of its 3rd month: 10 Feb-14 Mar, 10 May-14 Jun, 10 Aug-14 Sep, 10 Nov-14 Dec
(about 24 trading days, ~4 per year). Blackout = everything else. Sleeve: long the index from the close before the window's first day to the close of the window's last day.
Funding: 6.5%/yr charged per calendar night held; spread 1bp round trip. Daily closes of NDX (primary), SPX, RUT (confirmations), data_daily/, 2000-2026.
TRAIN 2000-2012 (shown), TEST 2013-Nov 2026 (verdict), halves of TEST 2013-19 / 2020-26.
BENCHMARK-TILT CONTROL: 2000 'shifted calendars': the same four window lengths with the whole calendar shifted by k calendar days, k=-180..+180 excluding |k|<10.
M1 MONEY: open-window sleeve net of funding > 0 on TEST and in both halves, on NDX.
M2 SPECIFIC: on TEST, (open-window mean daily return minus blackout mean daily return) beats at least 90% of the shifted calendars, and is positive on TRAIN too; and the
  same positive spread on SPX and RUT (confirmation markets).
M3 PROOF: per-window-year t >= 2 (reported only). Verdict: M1+M2 -> demo/paper. M1 only -> in testing (could be plain equity drift). M1 fails -> closed."""
import os, numpy as np, pandas as pd, math
os.chdir(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
def load(s):
    x = pd.read_csv(f"data_daily/{s}.csv", index_col=0); x.index = pd.to_datetime(x.index, utc=True).tz_localize(None).normalize()
    c = x.close[~x.index.duplicated(keep="last")]; return c[c.index < "2026-12-01"]
def windows(years, k=0):
    W = []
    for y in years:
        for m in (2, 5, 8, 11):
            a = pd.Timestamp(y, m, 10) + pd.Timedelta(days=k); b = pd.Timestamp(y, m + 1, 14) + pd.Timedelta(days=k); W.append((a, b))
    return W
def inwin(idx, W):
    f = np.zeros(len(idx), bool)
    for a, b in W: f |= (idx >= a) & (idx <= b)
    return f
def stats(c, lo, hi, k=0):
    r = c.pct_change().dropna(); r = r[(r.index >= lo) & (r.index <= hi)]
    f = inwin(r.index, windows(range(1998, 2028), k)); return r[f], r[~f], f
def sleeve(c, lo, hi):
    r = c.pct_change().dropna(); r = r[(r.index >= lo) & (r.index <= hi)]; f = inwin(r.index, windows(range(1998, 2028)))
    gap = pd.Series(r.index, index=r.index).diff().dt.days.fillna(1).clip(lower=1)
    net = np.where(f, r - 0.065 / 365 * gap, 0.0); net = pd.Series(net, index=r.index)
    ent = f & ~np.r_[False, f[:-1]]; net[ent] -= 0.0001
    return net, f
if __name__ == "__main__":
    for s in ("NDX", "SPX", "RUT"):
        c = load(s)
        for per, lo, hi in (("TRAIN 2000-12", "2000-01-01", "2012-12-31"), ("TEST 2013-26", "2013-01-01", "2026-12-01"), ("TEST A 2013-19", "2013-01-01", "2019-12-31"), ("TEST B 2020-26", "2020-01-01", "2026-12-01")):
            o, b, f = stats(c, lo, hi); net, _ = sleeve(c, lo, hi)
            yrs = net.groupby([net.index.year, np.where(inwin(net.index, windows(range(1998, 2028))), 1, 0)]).sum()
            print(f"{s} {per:15s} open mean {o.mean()*1e4:+5.1f}bp/day (n {len(o)}) blackout {b.mean()*1e4:+5.1f}bp/day (n {len(b)}) spread {(o.mean()-b.mean())*1e4:+5.1f} | sleeve net total {net.sum()*100:+6.1f}% over {len(net)/252:.1f}y, per year {net.sum()/(len(net)/252)*100:+.2f}%, worst window year {net.groupby(net.index.year).sum().min()*100:+.1f}%")
        if True:
            sp = []
            for k in list(range(-180, -9)) + list(range(10, 181)):
                o, b, _ = stats(c, "2013-01-01", "2026-12-01", k); sp.append(o.mean() - b.mean())
            o, b, _ = stats(c, "2013-01-01", "2026-12-01"); real = o.mean() - b.mean()
            print(f"  {s} TEST shifted-calendar control: real spread {real*1e4:+.2f}bp/day beats {np.mean(real > np.array(sp))*100:.0f}% of {len(sp)} shifted calendars (median shifted {np.median(sp)*1e4:+.2f})")
