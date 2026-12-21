"""Doc 412 - gold and oil as their own subjects, step 1: which part of the day pays? (DK 20 Dec: "Whole careers are built on gold and oil trading on
their own"; 21 Dec: "Do all of them please".)  Rules fixed before the run.
LOOKED ONLINE FIRST: a 2019 Copenhagen Business School study ("Gold price dynamics around the clock") reports gold rising during eastern hours and falling
the rest of the day (Sharpe up to 1.61 before costs, "some profitability" after); the World Gold Council's H1 2026 split as reported by FXStreet: gold
+12.9% in Asian hours, -15% in North American hours. Nothing comparable found for oil; oil is run as the control and for its own structure.
DATA: Dukascopy minute bars (sell side) 2020 - Nov 2026: gold (XAUUSD), silver (XAGUSD), US crude (LIGHTCMDUSD), Brent (BRENTCMDUSD); yearly files plus fill files.
SESSIONS (clock times in their own cities, so summer time is handled):
 ASIA   19:00 New York (Brent 01:05 London, when this feed reopens, so no overnight funding; found when the first run had no Brent prices at 19:00 New York) -> 08:00 London (next day)      EUROPE 08:00 London -> 08:30 New York      US 08:30 New York -> 16:30 New York
 GAP    16:30 New York  -> 19:00 New York (rollover and daily break; reported, not traded)
 A session counts only if a price exists within 10 minutes after its start and within 10 minutes before its end.
COST (IG, measured 21 Dec): one spread per session trade - gold 0.82bp (1.37 at the Asian open, used for ASIA), silver 9.3bp, US crude 3.7bp, Brent 5.9bp.
 No financing for EUROPE and US (flat by 22:00 London); ASIA holds through the 22:00 London funding time: 2.5bp a night charged (7.5 on the Wednesday... 
 simplified to 2.5 x calendar nights between entry and exit dates in London).
MEASURES per market and session: mean return per session before and after cost, t, % a year, years with the same sign out of 7, and Mon-Fri split.
 12 market-session cells are examined, so the PASS mark is strict: after cost, t above 3 AND the same sign in at least 6 of 7 years.
 A pass goes to the independent checker and then to the IG demo. Money first."""
import glob, numpy as np, pandas as pd
MK = {"GOLD": ("XAUUSD", 0.82, 1.37), "SILVER": ("XAGUSD", 9.3, 9.3), "USCRUDE": ("LIGHTCMDUSD", 3.7, 3.7), "BRENT": ("BRENTCMDUSD", 5.9, 5.9)}
def load(code):
    d = pd.concat(pd.read_csv(f, index_col=0, parse_dates=True) for f in sorted(glob.glob(f"data_dukas/{code}_*1m.csv.gz")))
    d = d[~d.index.duplicated()].sort_index(); d.index = d.index.tz_localize("UTC"); return d.close
def at(s, ts, side):
    """price within 10 min after (side=+1) or before (side=-1) each timestamp"""
    idx = s.index; pos = idx.searchsorted(ts, side="left" if side > 0 else "right") - (0 if side > 0 else 1)
    pos = np.clip(pos, 0, len(idx) - 1); got = idx[pos]; ok = (abs((got - ts).total_seconds()) <= 600)
    return pd.Series(np.where(ok, s.values[pos], np.nan), index=ts)
out = []; rows = []; DBG = False
for m, (code, sp, sp_asia) in MK.items():
    s = load(code); days = pd.date_range(s.index[0].date(), s.index[-1].date(), freq="D")
    ny = lambda hh, mm, off=0: (pd.DatetimeIndex(days + pd.Timedelta(days=off)).tz_localize("America/New_York") + pd.Timedelta(hours=hh, minutes=mm)).tz_convert("UTC")
    ld = lambda hh, mm, off=0: (pd.DatetimeIndex(days + pd.Timedelta(days=off)).tz_localize("Europe/London") + pd.Timedelta(hours=hh, minutes=mm)).tz_convert("UTC")
    S = {"ASIA": (ld(1, 5) if m == "BRENT" else ny(19, 0, -1), ld(8, 0), sp_asia, 0),  # 19:00 New York is midnight London (23:00 in the mismatch weeks): after the 22:00 funding time, exit before the next -> 0 nights under the rule above (first run wrongly charged 2.5)
          "EUROPE": (ld(8, 0), ny(8, 30), sp, 0), "US": (ny(8, 30), ny(16, 30), sp, 0), "GAP": (ny(16, 30), ny(19, 0), 0, 0)}
    for nm, (a, b, cost, fin) in S.items():
        pa = at(s, a, +1).values; pb = at(s, b, -1).values; r = 1e4 * (pb / pa - 1)
        x = pd.DataFrame({"day": days, "r": r}); print(m, nm, len(x), x.r.notna().sum(), np.isnan(pa).sum(), np.isnan(pb).sum()) if DBG else None; x = x.dropna(); x = x[x.day.dt.dayofweek < 5]
        if nm == "ASIA": x = x[x.day.dt.dayofweek != 0].copy()   # Monday's Asia starts Sunday evening; left out (reopen gap, wide spreads)
        if len(x) < 50: out.append(f"{m:8s} {nm:6s} no prices at these times in this feed"); continue
        x["net_long"] = x.r - cost - fin; x["net_short"] = -x.r - cost - fin
        rows.append(x.assign(mkt=m, ses=nm))
        t = x.r.mean() / (x.r.std() / len(x) ** .5); side = "net_long" if x.r.mean() > 0 else "net_short"; n = x[side]
        tn = n.mean() / (n.std() / len(n) ** .5); yr = n.groupby(x.day.dt.year).mean(); py = len(x) / x.day.dt.year.nunique()
        dow = " ".join(f"{'MTWTF'[k]}{v:+.1f}" for k, v in x.groupby(x.day.dt.dayofweek).r.mean().items())
        ok = (nm != "GAP") and tn > 3 and (yr > 0).sum() >= 6
        out.append(f"{m:8s} {nm:6s} n {len(x):4d} | before cost {x.r.mean():+.2f}bp (t {t:+.1f}) | {'LONG' if side=='net_long' else 'SHORT'} after cost {n.mean():+.2f}bp (t {tn:+.1f}), {n.mean()*py/100:+.1f}%/yr, years right {(yr>0).sum()}/{len(yr)} [{' '.join(f'{v:+.1f}' for v in yr)}] | by day {dow} | PASS {ok}")
print("\n".join(out)); open("runs/research/gold_oil_sessions.txt", "w").write("\n".join(out))
pd.concat(rows).to_csv("runs/research/gold_oil_sessions.csv.gz", index=False)
