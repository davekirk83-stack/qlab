"""Doc 357a — GOLD FESTIVAL STOCKING (new idea, 6 Dec 2026). RULES AND PASS MARKS FIXED BEFORE THE RUN.
WHERE IT CAME FROM: China and India are the two biggest buyers of physical gold jewellery/bars and their buying is tied to fixed festival dates
(Chinese New Year gift/red-packet demand; Diwali/Dhanteras, the main Indian buying day). Jewellers and wholesalers must stock up in the weeks BEFORE the date:
a dated, forced physical bid that does not depend on the western price view. Idea: gold rises in the 30 days up to the festival more than in other 30-day stretches.
Account: IG spread-bet gold (funding charged), or a gold ETC in a share account. Holds ~21 trading days, ~2 per year.
RULES (nothing tuned): long gold from the close 30 calendar days before the festival date to the close the day before it. Festival dates are hard-coded below
(CNY = first day of lunar year; Diwali = main day). Funding 6.5%/yr per calendar night held; round-trip spread 3bp (assumed, not checked against live quotes).
Data data_daily/GOLD.csv (2000-08 to Dec 2026). TRAIN events 2001-2012 (shown), TEST events 2013-2026 (verdict); TEST halves 2013-19 / 2020-26.
BENCHMARK-TILT CONTROL: shifted calendars: same 30-day window with all festival dates shifted by k calendar days, k=-180..+180 excluding |k|<15 (about 330 calendars);
for each, the mean per-event NET return on the same years. The real calendar must beat the shifted ones (gold's own drift is in all of them).
M1 MONEY: mean net return per event > 0 on TEST, and > 0 in both TEST halves, for CNY and Diwali combined.
M2 SPECIFIC: TEST combined mean beats >= 90% of shifted calendars, and the combined mean is > 0 on TRAIN as well.
M3 PROOF (reported only): per-event t >= 2 (about 28 events: expected to fail by size).
Verdict: M1+M2 -> paper tracking/demo. M1 only -> in testing (could be gold drift). M1 fails -> closed. Event check (CPI/FOMC/payrolls, months) only if M1 passes."""
import os, numpy as np, pandas as pd
os.chdir(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
CNY = ["2001-01-24","2002-02-12","2003-02-01","2004-01-22","2005-02-09","2006-01-29","2007-02-18","2008-02-07","2009-01-26","2010-02-14","2011-02-03","2012-01-23",
       "2013-02-10","2014-01-31","2015-02-19","2016-02-08","2017-01-28","2018-02-16","2019-02-05","2020-01-25","2021-02-12","2022-02-01","2023-01-22","2024-02-10","2025-01-29","2026-02-17"]
DIW = ["2001-11-14","2002-11-04","2003-10-25","2004-11-12","2005-11-01","2006-10-21","2007-11-09","2008-10-28","2009-10-17","2010-11-05","2011-10-26","2012-11-13",
       "2013-11-03","2014-10-23","2015-11-11","2016-10-30","2017-10-19","2018-11-07","2019-10-27","2020-11-14","2021-11-04","2022-10-24","2023-11-12","2024-11-01","2025-10-20"]
FUND = 0.065 / 365; SPREAD = 0.0003; LEAD = 30
def load():
    x = pd.read_csv("data_daily/GOLD.csv", index_col=0); x.index = pd.to_datetime(x.index, utc=True).tz_localize(None).normalize()
    c = x.close[~x.index.duplicated(keep="last")]; return c[c.index < "2026-12-01"]
def event_ret(c, fest, k=0):
    f = pd.Timestamp(fest) + pd.Timedelta(days=k); a = f - pd.Timedelta(days=LEAD)
    i0 = c.index.searchsorted(a, side="right") - 1          # last close on/before entry date
    i1 = c.index.searchsorted(f, side="left") - 1           # last close strictly before festival
    if i0 < 0 or i1 <= i0 or c.index[i1] > f: return None
    nights = (c.index[i1] - c.index[i0]).days
    return c.iloc[i1] / c.iloc[i0] - 1 - FUND * nights - SPREAD
def events(c, lo, hi, k=0):
    out = []
    for name, L in (("CNY", CNY), ("DIW", DIW)):
        for d in L:
            if lo <= int(d[:4]) <= hi:
                r = event_ret(c, d, k)
                if r is not None: out.append((name, d, r))
    return out
def m(ev): return np.mean([e[2] for e in ev]) if ev else np.nan
if __name__ == "__main__":
    c = load(); rows = []
    for nm, lo, hi in (("TRAIN 2001-12", 2001, 2012), ("TEST 2013-26", 2013, 2026), ("TEST 2013-19", 2013, 2019), ("TEST 2020-26", 2020, 2026)):
        ev = events(c, lo, hi); r = np.array([e[2] for e in ev])
        for sub in ("ALL", "CNY", "DIW"):
            s = r if sub == "ALL" else np.array([e[2] for e in ev if e[0] == sub])
            t = s.mean() / (s.std(ddof=1) / np.sqrt(len(s))) if len(s) > 2 else np.nan
            rows.append((nm, sub, len(s), s.mean() * 100, (s > 0).mean() * 100, s.min() * 100, t))
            print(f"{nm:14s} {sub:4s} n={len(s):2d} mean net {s.mean()*100:+.2f}%  hit {(s>0).mean()*100:3.0f}%  worst {s.min()*100:+.1f}%  t {t:+.2f}")
    ks = [k for k in range(-180, 181) if abs(k) >= 15]
    for nm, lo, hi in (("TRAIN", 2001, 2012), ("TEST", 2013, 2026)):
        real = m(events(c, lo, hi)); sh = np.array([m(events(c, lo, hi, k)) for k in ks]); sh = sh[~np.isnan(sh)]
        print(f"{nm}: real {real*100:+.2f}%  shifted median {np.median(sh)*100:+.2f}%  percentile {(sh < real).mean()*100:.0f}  (n cal {len(sh)})")
    pd.DataFrame(rows, columns=["period","fest","n","mean_net_pct","hit_pct","worst_pct","t"]).to_csv("runs/research/gold_festival.csv", index=False)
    pd.DataFrame(events(c, 2001, 2026), columns=["fest","date","net"]).to_csv("runs/research/gold_festival_events.csv", index=False)
