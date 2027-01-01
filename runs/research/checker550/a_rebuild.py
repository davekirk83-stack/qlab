"""CHECKER 550 part A/C - own rebuild of the simplified IBS rule on data_daily (own code, nothing imported from src/research).
Rule: at each close, flat and IBS = (close-low)/(high-low) < th -> buy the close. Out at the first close above the previous day's high, else at the
close of the 5th bar after entry. Re-entry allowed on the exit bar (as the runner). Costs: 2bp a round trip + 2bp a night held (proposer's figures).
Daily marked P&L at 1x, not compounded; 'fall' = largest peak-to-trough drop of the summed daily P&L, in % of the stake."""
import sys, numpy as np, pandas as pd
sys.dont_write_bytecode = True
R = "/home/claude/qlab/data_daily/"
def load(n):
    d = pd.read_csv(R + n + ".csv", index_col=0); d.index = pd.to_datetime(d.index, utc=True).tz_localize(None).normalize()
    d = d[(d.high > d.low) | (d.high == d.low)].dropna(); return d[d.index >= "2000-01-01"]
def run(d, lo, hi, rt=2e-4, night=2e-4, maxd=5, only_band=None):
    """trades with entry IBS in [lo, hi). returns trades df and daily pnl series"""
    o, h, l, c = (d[x].values for x in ("open", "high", "low", "close")); n = len(d)
    rng = h - l; ibs = np.where(rng > 0, (c - l) / np.where(rng > 0, rng, 1), 0.5)
    daily = np.zeros(n); tr = []; pos = None
    for i in range(1, n):
        if pos is not None:
            e, ei = pos; daily[i] += c[i] / c[i - 1] * (c[i - 1] / e) - c[i - 1] / e - night   # marked on entry-price stake
            if c[i] > h[i - 1] or i - ei >= maxd:
                daily[i] -= rt; tr.append((d.index[ei], d.index[i], c[i] / e - 1 - rt - night * (i - ei), i - ei, ibs[ei])); pos = None
        if pos is None and lo <= ibs[i] < hi: pos = (c[i], i)
    t = pd.DataFrame(tr, columns=["ent", "out", "r", "days", "ibs"]); return t, pd.Series(daily, index=d.index)
def fall(s): cs = s.cumsum(); return float((cs - cs.cummax()).min())
def line(t, dl, d):
    if not len(t): return "n 0"
    yrs = (d.index[-1] - d.index[0]).days / 365.25; r = t.r; y = t.ent.dt.year
    h1 = r[y <= 2012]; h2 = r[y >= 2013]; t1 = r[y <= 2008]; t2 = r[(y >= 2009) & (y <= 2017)]; t3 = r[y >= 2018]
    by = dl.groupby(dl.index.year).sum(); tt = r.mean() / r.std() * np.sqrt(len(r))
    return (f"n {len(r):4d} ({len(r)/yrs:4.1f}/yr) {1e4*r.mean():+6.1f}bp t {tt:+4.1f} won {100*(r>0).mean():2.0f}% | total {100*r.sum():+6.1f}% halves {100*h1.sum():+6.1f}/{100*h2.sum():+6.1f} "
            f"thirds {100*t1.sum():+6.1f}/{100*t2.sum():+6.1f}/{100*t3.sum():+6.1f} | yrs up {int((by>0).sum()):2d}/{len(by)} worst yr {100*by.min():+5.1f}% | fall {100*fall(dl):+6.1f}% | worst trade {100*r.min():+5.1f}% | in mkt {100*t.days.sum()/len(d):2.0f}%")
THS = [0.05, 0.10, 0.15, 0.20, 0.25, 0.30]
if __name__ == "__main__":
    BOOK = ["SPX", "NDX", "DJI", "RUT"]; PLAC = ["DAX", "FTSE", "N225", "CAC", "STOXX50", "AEX", "SMI", "IBEX", "HSI", "ASX", "KOSPI", "TSX"]
    res = {}
    for nme in BOOK + PLAC:
        d = load(nme); print(f"\n== {nme}  {d.index[0].date()} - {d.index[-1].date()}  ({len(d)} days)" + ("   [NOT in the book: placebo]" if nme in PLAC else ""))
        for th in THS:
            t, dl = run(d, 0.0, th); res[(nme, th)] = (t, dl); print(f"  IBS < {th:.2f}: " + line(t, dl, d))
        for lo, hi in ((0.10, 0.20), (0.10, 0.15), (0.15, 0.20), (0.05, 0.10), (0.20, 0.30)):
            t, dl = run(d, lo, hi); print(f"  band {lo:.2f}-{hi:.2f} alone: " + line(t, dl, d))
        # what the change does: the 0.10 book minus the 0.20 book, year by year
        for a in (0.10, 0.15):
            da = res[(nme, a)][1]; db = res[(nme, 0.20)][1]; df = (da - db); by = df.groupby(df.index.year).sum()
            h1 = by[by.index <= 2012].sum(); h2 = by[by.index >= 2013].sum()
            print(f"  CHANGE 0.20 -> {a:.2f}: total {100*by.sum():+6.1f}% ({100*by.mean():+5.2f}% a year, t {by.mean()/by.std()*np.sqrt(len(by)):+4.1f} on {len(by)} years), better in {int((by>0).sum())} years, worse in {int((by<0).sum())}; halves {100*h1:+6.1f}/{100*h2:+6.1f}; "
                  f"last 5 yrs {100*by[by.index>=2022].sum():+5.1f}%; fall {100*fall(db):+.1f}% -> {100*fall(da):+.1f}%; worst yr {100*db.groupby(db.index.year).sum().min():+.1f}% -> {100*da.groupby(da.index.year).sum().min():+.1f}%")
    # fine grid: smoothness
    print("\n== fine grid, total % (2000-12 / 2013-26) and fall, IBS < th")
    for nme in BOOK + ["DAX", "FTSE", "N225"]:
        d = load(nme); row = f"  {nme:5s}"
        for th in np.arange(0.04, 0.32, 0.02):
            t, dl = run(d, 0.0, th); y = t.ent.dt.year; row += f" | {th:.2f}: {100*t.r.sum():+4.0f} ({100*t.r[y<=2012].sum():+4.0f}/{100*t.r[y>=2013].sum():+4.0f}) f{100*fall(dl):+4.0f}"
        print(row)
    print("\n== narrow bands alone, bp a trade (n), each market: is the 0.10-0.20 weakness on US 500 a smooth decline or one cell?")
    for nme in BOOK + PLAC:
        d = load(nme); row = f"  {nme:7s}"
        for lo in np.arange(0.0, 0.30, 0.05):
            t, dl = run(d, lo, lo + 0.05); row += f" | {lo:.2f}-{lo+0.05:.2f}: {1e4*t.r.mean():+6.1f} ({len(t)})"
        print(row)
    print("\n== sub-periods, US 500 and US Tech 100: total % at 0.10 / 0.15 / 0.20 and the band 0.10-0.20 alone bp (n)")
    for nme in ("SPX", "NDX", "DJI"):
        d = load(nme)
        for a, b in ((2000, 2004), (2005, 2009), (2010, 2014), (2015, 2019), (2020, 2023), (2024, 2026)):
            row = f"  {nme} {a}-{b}:"
            for th in (0.10, 0.15, 0.20):
                t, dl = res[(nme, th)]; x = dl[(dl.index.year >= a) & (dl.index.year <= b)]; row += f"  <{th:.2f} {100*x.sum():+6.1f}% (fall {100*fall(x):+5.1f})"
            t, dl = run(d, 0.10, 0.20); y = t.ent.dt.year; x = t.r[(y >= a) & (y <= b)]; row += f"  | band {1e4*x.mean():+6.1f}bp (n {len(x)})"
            print(row)
