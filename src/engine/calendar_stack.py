"""Doc 290 (DK 29 Nov 12:43 "Are you still applying the previously discussed non-trading days to avoid volatility where appropriate?" / "And to avoid drawdowns"):
the doc 249 calendar method applied to the new stack (NM, ONF, S3), 2016 - Nov 2026, daily returns from runs/research/combined_book_daily.csv.
A return is tagged with the trading day it is earned on (ONF: the morning it is sold, i.e. it was held INTO that day's 08:30 news).
Walk-forward skip rule (doc 249): in year Y an event is skipped only if its summed return over all earlier years (>= 4 of them) is negative.
A skip qualifies only if, out of sample, it adds profit, or cuts max drawdown by 10%+ while keeping 90%+ of profit.
CPI dates: official BLS release list (data_cpi_dates.txt). FOMC: src/events_test.FOMC."""
import sys, os, numpy as np, pandas as pd, exchange_calendars as xc
sys.path.insert(0, "src"); from events_test import FOMC
X = pd.read_csv("runs/research/combined_book_daily.csv", index_col=0, parse_dates=True)[["NM", "ONF", "S3"]]
days = X.index; cal = xc.get_calendar("XNYS"); sch = cal.schedule.loc["2015-12-01":"2026-12-31"]; sess = sch.index.tz_localize(None) if sch.index.tz else sch.index
def tnext(ds): return sorted({sess[sess.searchsorted(pd.Timestamp(d))] for d in ds if pd.Timestamp(d) <= sess[-1]})
cpi = tnext(open("data_cpi_dates.txt").read().split())
fomc = tnext([d for d in FOMC if d >= pd.Timestamp("2016-01-01")])
fri1 = tnext([d for d in pd.date_range("2016-01-01", "2026-12-31", freq="WOM-1FRI")])
opex = tnext([d for d in pd.date_range("2016-01-01", "2026-12-31", freq="WOM-3FRI")])
gaps = pd.Series(sess[1:], index=sess[1:]).diff().dt.days if False else None
after_hol = [s for p, s in zip(sess[:-1], sess[1:]) if (s - p).days > (3 if s.weekday() == 0 else 1)]
half = [d for d, c in zip(sess, sch.close) if c.tz_convert("America/New_York").hour < 16]
qend = [sess[sess.searchsorted(pd.Timestamp(d), side="right") - 1] for d in pd.date_range("2016-01-01", "2026-12-31", freq="QE")]
mend = [sess[sess.searchsorted(pd.Timestamp(d), side="right") - 1] for d in pd.date_range("2016-01-01", "2026-12-31", freq="ME")]
xmas = [d for d in sess if (d.month == 12 and d.day >= 24) or (d.month == 1 and d.day <= 2)]
EV = {"CPI day": cpi, "FOMC day": fomc, "Jobs Friday (1st Fri)": fri1, "Monthly opex": opex, "Day after US holiday": after_hol, "Half day": half,
      "Quarter end": qend, "Month end": mend, "Christmas-New Year": xmas, "Day before CPI": [sess[sess.searchsorted(d) - 1] for d in cpi], "Day before FOMC": [sess[sess.searchsorted(d) - 1] for d in fomc]}
def mdd(r): e = (1 + r).cumprod(); return float((e / e.cummax() - 1).min())
rows = []
for k in X:
    r = X[k]; active = r != 0
    for ev, ds in EV.items():
        m = days.isin(pd.DatetimeIndex(ds)) & active
        if m.sum() < 15: continue
        # walk-forward skip
        yr = days.year; ev_by_year = r[m].groupby(yr[m]).sum(); skip = pd.Series(False, index=days)
        for y in sorted(set(yr)):
            prior = ev_by_year[ev_by_year.index < y]
            if len(prior) >= 4 and prior.sum() < 0: skip |= (m & (yr == y))
        r2 = r.where(~skip, 0.0); oos = days.year >= 2020
        base_p, new_p = r[oos].sum(), r2[oos].sum(); base_dd, new_dd = mdd(r[oos]), mdd(r2[oos])
        qual = new_p > base_p + 1e-9 or (new_dd > base_dd * 0.9 and new_p >= 0.9 * base_p)
        rows.append(dict(stream=k, event=ev, n=int(m.sum()), event_avg_bp=round(r[m].mean() * 1e4, 1), other_avg_bp=round(r[active & ~m].mean() * 1e4, 1),
                         event_win=round((r[m] > 0).mean(), 2), skipped_days_oos=int((skip & oos).sum()), oos_profit=f"{base_p:+.1%} -> {new_p:+.1%}",
                         oos_maxdd=f"{base_dd:.1%} -> {new_dd:.1%}", qualifies=bool(qual and (skip & oos).sum() > 0)))
R = pd.DataFrame(rows); pd.set_option("display.width", 260); print(R.to_string(index=False)); R.to_csv("runs/research/calendar_stack.csv", index=False)
