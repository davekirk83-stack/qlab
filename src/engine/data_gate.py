"""Doc 287 step 2 - data gate. Every test loads its bars through here; it checks them against the real exchange calendar
and reports (or refuses on) holes. Bars: DataFrame indexed by UTC timestamps with open/high/low/close.
  audit(bars, cal, freq_min, start, end) -> dict(sessions_expected, sessions_present, missing_days[], thin_days[], bar_coverage)
  gate(bars, cal, freq_min, max_missing=0.01, max_thin=0.02) -> raises DataHole unless the data is clean enough
Calendars: "XNYS" (US cash), "XETR", "XLON", "XPAR", "XTKS", "XASX", "XHKG", "CMES"(CME futures ~23h), "24/5" FX, "24/7" crypto."""
import numpy as np, pandas as pd
import exchange_calendars as xc
class DataHole(Exception): pass
def _sessions(cal, start, end):
    if cal in ("24/5", "24/7"):
        d = pd.date_range(start, end, freq="D"); return d if cal == "24/7" else d[d.weekday < 5]
    c = xc.get_calendar(cal); return c.sessions_in_range(pd.Timestamp(start).normalize(), pd.Timestamp(end).normalize())
def _session_minutes(cal, sess):
    """expected trading minutes for each session (handles half days)"""
    if cal in ("24/5", "24/7"): return pd.Series(1440, index=sess)
    c = xc.get_calendar(cal)
    o = c.schedule.loc[sess, "open"]; cl = c.schedule.loc[sess, "close"]
    return ((cl - o).dt.total_seconds() / 60).values, o.values, cl.values
def audit(bars, cal="XNYS", freq_min=5, start=None, end=None):
    idx = pd.DatetimeIndex(bars.index); idx = idx.tz_localize("UTC") if idx.tz is None else idx.tz_convert("UTC")
    start = start or idx[0]; end = end or idx[-1]
    sess = _sessions(cal, pd.Timestamp(start).tz_localize(None) if pd.Timestamp(start).tzinfo else start, pd.Timestamp(end).tz_localize(None) if pd.Timestamp(end).tzinfo else end)
    if cal in ("24/5", "24/7"):
        day = idx.normalize().tz_localize(None); cnt = pd.Series(1, index=day).groupby(level=0).size().reindex(sess, fill_value=0)
        exp = pd.Series(1440 // freq_min, index=sess)
    else:
        mins, o, cl = _session_minutes(cal, sess)
        exp = pd.Series(mins / freq_min, index=sess)
        # count bars falling inside each session's open..close window
        s_open = pd.DatetimeIndex(o).tz_localize("UTC") if pd.DatetimeIndex(o).tz is None else pd.DatetimeIndex(o)
        s_close = pd.DatetimeIndex(cl).tz_localize("UTC") if pd.DatetimeIndex(cl).tz is None else pd.DatetimeIndex(cl)
        pos_o = idx.searchsorted(s_open); pos_c = idx.searchsorted(s_close)
        cnt = pd.Series(pos_c - pos_o, index=sess)
    cov = (cnt / exp).clip(upper=1.0)
    missing = list(cov[cov == 0].index.date); thin = list(cov[(cov > 0) & (cov < 0.9)].index.date)
    return dict(cal=cal, sessions_expected=len(sess), sessions_present=int((cov > 0).sum()), missing_days=missing, thin_days=thin,
                missing_share=round(len(missing) / max(len(sess), 1), 4), thin_share=round(len(thin) / max(len(sess), 1), 4),
                bar_coverage=round(float(cov.mean()), 4), per_year=cov.groupby(cov.index.year).agg(lambda v: f"{(v>0).sum()}/{len(v)} cov {v.mean():.2f}").to_dict())
def gate(bars, cal="XNYS", freq_min=5, max_missing=0.01, max_thin=0.02, **kw):
    a = audit(bars, cal, freq_min, **kw)
    if a["missing_share"] > max_missing or a["thin_share"] > max_thin:
        raise DataHole(f"{cal}: missing {a['missing_share']:.1%} of sessions, thin {a['thin_share']:.1%}, coverage {a['bar_coverage']:.1%}")
    return a
