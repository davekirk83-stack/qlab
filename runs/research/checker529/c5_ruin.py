"""Check 5: chance of reaching the floor from today's account. Floor (src/live_limits.py Pot.entries_ok + config tier floor 0.4 under 1,000):
entries stop when trading loss since the start > 0.4 x (500 - 1.42 withdrawn) = 199.43, i.e. account 493.68 - 1.42 - 199.43 = 292.83 (pot 299.15).
Account now 395.67 (pot 401.99): room 102.84 pounds = 25.6% of the pot the stakes are sized on.
Daily returns come from replay daylogs (cash resets taken out). Methods: (1) calendar-month block bootstrap, (2) 20-day circular block bootstrap,
(3) every historical start date. Variants: as replayed after spread + financing; minus the dealing-time loss; no edge at all (mean removed);
plus the live intraday books as zero-mean noise (4 pounds a day = 1% of the pot, their December figure)."""
import json, sys, numpy as np, pandas as pd
sys.dont_write_bytecode = True
THR = 1 - 102.84 / 401.99; rng = np.random.default_rng(529)
def rets(f):
    o = json.load(open(f)); d = pd.DataFrame(o["daylog"]); pot = d[1].astype(float).values; cash = d[7].astype(float).values if d.shape[1] > 7 else np.zeros(len(d))
    prev = np.r_[o["start"], pot[:-1]]; r = (pot - cash) / prev - 1; return pd.Series(r, index=pd.to_datetime(d[0])), pd.Series(pot, index=pd.to_datetime(d[0]))
def month_boot(r, months, n=20000, extra_sd=0.0):
    blocks = [g.values for _, g in r.groupby([r.index.year, r.index.month])]; hit = 0; ends = np.empty(n)
    for i in range(n):
        x = np.concatenate([blocks[j] for j in rng.integers(0, len(blocks), months)])
        if extra_sd: x = x + rng.normal(0, extra_sd, len(x))
        p = np.cumprod(1 + x); hit += p.min() <= THR; ends[i] = p[-1]
    return hit / n, np.median(ends), np.quantile(ends, .05)
def circ_boot(r, days, n=20000, L=20):
    v = r.values; N = len(v); hit = 0
    for i in range(n):
        st = rng.integers(0, N, days // L + 1); x = np.concatenate([np.take(v, np.arange(s, s + L), mode="wrap") for s in st])[:days]
        hit += np.cumprod(1 + x).min() <= THR
    return hit / n
def hist(r, days):
    I = np.r_[1.0, np.cumprod(1 + r.values)]; worst = 0; wd = None; hits = 0; n = len(I) - 21
    for t in range(n):
        lo = I[t + 1:t + 1 + days].min() / I[t] - 1
        if lo < worst: worst, wd = lo, r.index[min(t, len(r) - 1)]
        hits += lo <= THR - 1
    return worst, wd, hits / n
def report(tag, r):
    out = [f"{tag}: days {len(r)}, mean day {1e4*r.mean():+.1f}bp, sd {100*r.std():.2f}%, a year {100*((1+r).prod()**(252/len(r))-1):+.1f}%, worst day {100*r.min():.1f}%, worst month {100*((1+r).groupby([r.index.year,r.index.month]).prod()-1).min():.1f}%"]
    for nm, x, sd in (("as replayed (after spread and financing)", r, 0), ("minus dealing-time loss (0.3 x mean)", r - 0.3 * r.mean(), 0), ("no edge (mean removed)", r - r.mean(), 0), ("as replayed + intraday books as noise", r, 0.01), ("no edge + intraday noise", r - r.mean(), 0.01)):
        a = month_boot(x, 12, extra_sd=sd); b = month_boot(x, 24, extra_sd=sd)
        s_ = f"   {nm:42s} floor within 12m {100*a[0]:5.1f}%  24m {100*b[0]:5.1f}% | 12m median {395*(a[1]-1):+5.0f} pounds, 1-in-20 bad year {395*(a[2]-1):+5.0f}"
        if sd == 0: s_ += f" | 20-day blocks: {100*circ_boot(x,252):.1f}% / {100*circ_boot(x,504):.1f}%"
        out.append(s_)
    for dd, nm in ((252, "12m"), (504, "24m")):
        w, wd, fr = hist(r, dd); out.append(f"   worst historical start, lowest point within {nm}: {100*w:.1f}% = {401.99*w:+.0f} pounds (start {wd.date() if wd is not None else None}); {'REACHES' if w <= THR-1 else 'does not reach'} the floor (-25.6%); {100*fr:.1f}% of start dates reach it")
    print("\n".join(out), flush=True)
if __name__ == "__main__":
    print(f"floor = {100*(THR-1):.1f}% from today's pot")
    for tag, files in [a.split("=") for a in sys.argv[1:]]:
        cap = None
        if "@" in files: files, cap = files.split("@"); cap = float(cap)
        rs = []
        for f in files.split(","):
            r, pot = rets(f)
            if cap: r = r[(pot.shift().fillna(0) < cap).values]   # only the days the account was still small (pot under the cap the day before)
            rs.append(r)
        report(tag, pd.concat(rs))
