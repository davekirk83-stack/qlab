"""Doc 504 - MAP, not a rule (method of doc 503b). US Tech 100, Dukascopy 1-minute, 2020 - Nov 2026, New York cash session 09:30-16:00.
Question: what does price do when it reaches a level where other people's stops sit? Levels known before the event: overnight high / low (18:00 the day
before to 09:29), yesterday's cash-session high / low. Event = the first 1-minute bar of the cash session that trades through the level.
Measured from the level price itself (not from a close): move over the next 5 / 15 / 30 / 60 minutes and to 16:00, in basis points, signed so that
PLUS = price carried on through the level, MINUS = it came back. Also the furthest it went through (run) and the furthest it came back (pullback) in
the next 60 minutes. Split by time of day, by whether the day's 50-day trend agrees with the break, and by how far the open was from the level.
No stops, no targets, no costs: this is the picture the trade gets designed from."""
import glob, numpy as np, pandas as pd, warnings; warnings.filterwarnings("ignore")
fs = sorted(glob.glob("data_dukas/USATECHIDXUSD*1m.csv.gz")); d = pd.concat([pd.read_csv(f, index_col=0, parse_dates=True) for f in fs]); d = d[~d.index.duplicated()].sort_index(); d = d[d.index >= "2020-01-01"]
d.index = d.index.tz_localize("UTC").tz_convert("America/New_York"); d["date"] = d.index.normalize(); hm = d.index.hour * 60 + d.index.minute
rth = d[(hm >= 570) & (hm < 960)]; dly = rth.groupby("date").agg(o=("open", "first"), h=("high", "max"), l=("low", "min"), c=("close", "last"), n=("close", "size")); dly = dly[dly.n > 300]
dly["ma50"] = dly.c.rolling(50).mean().shift(1); dly["pdh"] = dly.h.shift(1); dly["pdl"] = dly.l.shift(1); dly["adr"] = ((dly.h - dly.l) / dly.c).rolling(20).mean().shift(1)
on = d[(hm >= 1080) | (hm < 570)].copy(); on["sess"] = np.where(on.index.hour >= 18, on.date + pd.Timedelta(days=1), on.date); og = on.groupby("sess").agg(onh=("high", "max"), onl=("low", "min")); dly = dly.join(og)
rows = []
for dt, g in rth.groupby("date"):
    if dt not in dly.index: continue
    r = dly.loc[dt]
    if not np.isfinite(r.ma50) or not np.isfinite(r.onh): continue
    H, L, C, O = g.high.values, g.low.values, g.close.values, g.open.values; n = len(C); mins = (g.index.hour * 60 + g.index.minute - 570).values
    for nm, lvl, sd in (("overnight high", r.onh, 1), ("overnight low", r.onl, -1), ("yesterday's high", r.pdh, 1), ("yesterday's low", r.pdl, -1)):
        if not np.isfinite(lvl): continue
        if (sd == 1 and O[0] >= lvl) or (sd == -1 and O[0] <= lvl): continue          # opened beyond it already: no touch event
        w = np.nonzero(H >= lvl)[0] if sd == 1 else np.nonzero(L <= lvl)[0]
        if not len(w): rows.append(dict(date=dt, lvl=nm, hit=False)); continue
        k = w[0]; out = dict(date=dt, lvl=nm, hit=True, sd=sd, t=mins[k], trend=(r.o > r.ma50) == (sd == 1), dist=abs(O[0] - lvl) / lvl / r.adr, year=dt.year)
        for m in (5, 15, 30, 60):
            j = min(k + m, n - 1); out[f"m{m}"] = sd * (C[j] - lvl) / lvl * 1e4
        out["eod"] = sd * (C[-1] - lvl) / lvl * 1e4; j = min(k + 60, n - 1)
        out["run60"] = ((H[k:j + 1].max() - lvl) if sd == 1 else (lvl - L[k:j + 1].min())) / lvl * 1e4; out["back60"] = ((lvl - L[k:j + 1].min()) if sd == 1 else (H[k:j + 1].max() - lvl)) / lvl * 1e4
        rows.append(out)
T = pd.DataFrame(rows); T.to_csv("runs/research/maps/nq_levels.csv", index=False); E = T[T.hit == True].copy(); E["tb"] = pd.cut(E.t, [-1, 15, 60, 150, 270, 400], labels=["first 15 min", "09:45-10:30", "10:30-12:00", "12:00-14:00", "after 14:00"])
def ln(g): return f"{len(g):5d} | 5m {g.m5.mean():+5.1f} | 15m {g.m15.mean():+5.1f} | 30m {g.m30.mean():+5.1f} | 60m {g.m60.mean():+5.1f} | close {g.eod.mean():+6.1f} (carried on {(g.eod > 0).mean():.0%}) | run {g.run60.median():4.1f} back {g.back60.median():4.1f}"
print(f"days {dly.index.nunique()}  average daily range {dly.adr.mean() * 1e4:.0f}bp.  PLUS = carried on through the level, MINUS = came back. bp from the level price.")
for nm, g in T.groupby("lvl"): print(f"{nm:17s} reached on {(g.hit == True).mean():.0%} of the days it started the session on the near side ({len(g)})")
for nm, g in E.groupby("lvl"):
    print(f"\n== {nm}\n  all            {ln(g)}")
    for k, x in g.groupby("tb"): print(f"  {k:14s} {ln(x)}")
    print(f"  with 50d trend {ln(g[g.trend])}\n  against trend  {ln(g[~g.trend])}"); print(f"  open near (<0.25 of day range) {ln(g[g.dist < 0.25])}\n  open far  (>0.5)               {ln(g[g.dist > 0.5])}")
    print("  to the close by year: " + ", ".join(f"{y} {x.eod.mean():+.0f}" for y, x in g.groupby("year")))
