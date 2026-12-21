"""Checker 412 - independent check of the gold Asia-session claim. Own code."""
import sys, numpy as np, pandas as pd
sys.path.insert(0, "/home/claude/qlab/runs/research/checker412")
from load import load
d = load(); IDX = d.index.values.astype("datetime64[ns]"); OP = d.open.values; CL = d.close.values
TOL = np.timedelta64(10, "m")
def px_after(ts, tol=TOL):
    """open of first bar at/after ts (bid at that moment), nan if later than tol"""
    t = ts.tz_convert("UTC").tz_localize(None).values.astype("datetime64[ns]")
    p = np.searchsorted(IDX, t, "left"); pc = np.clip(p, 0, len(IDX) - 1)
    ok = (p < len(IDX)) & (IDX[pc] - t <= tol); return np.where(ok, OP[pc], np.nan)
def px_before(ts, tol=TOL):
    """close of last bar starting before ts, nan if bar started more than tol before"""
    t = ts.tz_convert("UTC").tz_localize(None).values.astype("datetime64[ns]")
    p = np.searchsorted(IDX, t, "left") - 1; pc = np.clip(p, 0, len(IDX) - 1)
    ok = (p >= 0) & (t - IDX[pc] <= tol); return np.where(ok, CL[pc], np.nan)
DAYS = pd.date_range("2020-01-01", "2026-11-27", freq="D")   # exit (morning) date
def loc(tz, hh, mm=0, off=0):
    return (DAYS + pd.Timedelta(days=off)).tz_localize(tz) + pd.Timedelta(hours=hh, minutes=mm)
NY = lambda hh, mm=0, off=0: loc("America/New_York", hh, mm, off)
LD = lambda hh, mm=0, off=0: loc("Europe/London", hh, mm, off)
def stats(r):
    r = np.asarray(r, float); r = r[~np.isnan(r)]; n = len(r)
    return n, r.mean(), r.mean() / (r.std(ddof=1) / n ** .5)
def ses(a, b, tol=TOL):
    return pd.Series(1e4 * (px_before(b, tol) / px_after(a, tol) - 1), index=DAYS)
P = print
dow = DAYS.dayofweek
SP = 1.37
# ---------- 1 reproduce
asia = ses(NY(19, 0, -1), LD(8)); tf = (dow >= 1) & (dow <= 4)
x = asia[tf].dropna()
n, m, t = stats(x); net = x - SP; nn, mn, tn = stats(net)
P("1. ASIA 19:00NY->08:00LDN Tue-Fri mornings")
P(f"   n {n}  gross {m:+.2f}bp t {t:+.2f} | net of {SP} {mn:+.2f}bp t {tn:+.2f} | median {x.median():+.2f} | win% {100*(x>0).mean():.1f} | sd {x.std():.1f}bp")
yr = x.groupby(x.index.year).agg(["size", "mean"]); P("   by year gross:", " ".join(f"{y}:{v:+.2f}(n{int(k)})" for y, (k, v) in yr.iterrows()))
P("   by year net  :", " ".join(f"{v-SP:+.2f}" for v in yr["mean"]), "| nights/yr", round(n / 6.9, 0), f"| %/yr net {mn*n/6.9/100:+.2f}")
P("   by exit weekday gross:", " ".join(f"{'MTWTFSS'[k]}{v:+.2f}" for k, v in asia.dropna().groupby(asia.dropna().index.dayofweek).mean().items()))
tt_ = NY(19, 0, -1).tz_convert("UTC").tz_localize(None).values.astype("datetime64[ns]"); p_ = np.clip(np.searchsorted(IDX, tt_, "left"), 0, len(IDX) - 1)
pc_ = np.where(IDX[p_] - tt_ <= TOL, CL[p_], np.nan); xc = pd.Series(1e4 * (px_before(LD(8)) / pc_ - 1), index=DAYS)[tf].dropna(); yc = xc.groupby(xc.index.year).mean()
P(f"   same with entry at the CLOSE of the 19:00 bar (i.e. 19:01): n {len(xc)} gross {xc.mean():+.2f} t {stats(xc)[2]:+.2f} net {xc.mean()-SP:+.2f} t {stats(xc-SP)[2]:+.2f} years net [{' '.join(f'{v-SP:+.1f}' for v in yc)}]")
# robust: trimmed, bootstrap
xs = np.sort(x.values); k = int(0.01 * n); P(f"   trimmed 1% each tail gross {xs[k:-k].mean():+.2f} | drop best 10 nights {xs[:-10].mean():+.2f} | drop worst 10 {xs[10:].mean():+.2f}")
rng = np.random.default_rng(1); bs = np.array([rng.choice(net.values, n).mean() for _ in range(5000)]); P(f"   bootstrap net mean 90% CI [{np.percentile(bs,5):+.2f}, {np.percentile(bs,95):+.2f}]  P(net<=0) {100*(bs<=0).mean():.1f}%")
# other sessions
eu = ses(LD(8), NY(8, 30)); us = ses(NY(8, 30), NY(16, 30)); gap = ses(NY(16, 30), NY(19, 0))
for nm, s in [("EUROPE", eu), ("US", us), ("GAP", gap)]:
    s2 = s[dow < 5].dropna(); n2, m2, t2 = stats(s2); y2 = s2.groupby(s2.index.year).mean()
    P(f"   {nm:6s} n {n2} gross {m2:+.2f}bp t {t2:+.2f} years>0 {(y2>0).sum()}/7 [{' '.join(f'{v:+.1f}' for v in y2)}]")
# ---------- 2 sensitivity
P("\n2. Entry/exit grid, gross bp per night (t) [n], Tue-Fri mornings; entry NY time prev evening, exit London time")
ents = [(18, 5), (18, 30), (19, 0), (20, 0), (21, 0)]; exs = [(2, 0), (3, 0), (7, 0), (8, 0)]
P("   entry\\exit " + "".join(f"{h:02d}:{mi:02d}LDN".rjust(22) for h, mi in exs))
for eh, em in ents:
    row = f"   {eh:02d}:{em:02d}NY  "
    for xh, xm in exs:
        s = ses(NY(eh, em, -1), LD(xh, xm))[tf].dropna(); n2, m2, t2 = stats(s); row += f"{m2:+.2f} ({t2:+.1f}) [{n2}]".rjust(22)
    P(row)
P("   legs (same nights where all exist):")
pts = [("18:05NY", NY(18, 5, -1)), ("19:00NY", NY(19, 0, -1)), ("20:00NY", NY(20, 0, -1)), ("21:00NY", NY(21, 0, -1)), ("02:00LD", LD(2)), ("03:00LD", LD(3)), ("07:00LD", LD(7)), ("08:00LD", LD(8))]
pr = pd.DataFrame({k: px_after(v) for k, v in pts}, index=DAYS)[tf].dropna()
for (a, _), (b, _) in zip(pts[:-1], pts[1:]):
    r = 1e4 * (pr[b] / pr[a] - 1); n2, m2, t2 = stats(r); P(f"     {a}->{b}: {m2:+.2f}bp t {t2:+.2f} n {n2}")
P(f"   break-even entry spread = gross = {m:+.2f}bp; net at spreads 1.0/1.37/2.0/2.5/3.0/3.5: " + " ".join(f"{m-s:+.2f}" for s in [1, 1.37, 2, 2.5, 3, 3.5]))
# fixed-points spread: if IG spread is fixed in $ (points), bp cost was higher at lower gold prices
pe = pd.Series(px_after(NY(19, 0, -1)), index=DAYS)[tf].reindex(x.index)
for pts_ in [0.3, 0.5, 0.6]:
    c = 1e4 * pts_ / pe; nt = x - c; n2, m2, t2 = stats(nt); y2 = nt.groupby(nt.index.year).mean()
    P(f"   spread fixed at {pts_:.1f}pt: avg cost {c.mean():.2f}bp (2020 {c[c.index.year==2020].mean():.2f}, 2026 {c[c.index.year==2026].mean():.2f}) net {m2:+.2f}bp t {t2:+.2f} years [{' '.join(f'{v:+.1f}' for v in y2)}]")
P(f"   gold price at entry, last 20 nights mean {pe.tail(20).mean():.0f}: 1.37bp = {1.37e-4*pe.tail(20).mean():.2f} pts")
# ---------- 3 drift
P("\n3. Drift")
# full 24h partition 19:00NY(d-1) -> 19:00NY(d): asia, europe, us, gap  (exit dates Tue-Fri, all four present)
day24 = ses(NY(19, 0, -1), NY(19, 0))
A = pd.DataFrame({"asia": asia, "eu": eu, "us": us, "gap": gap, "d24": day24})
B = A[tf].dropna(); hrs = {"asia": 8, "eu": 5.5, "us": 8, "gap": 2.5}
P(f"   Tue-Fri 24h blocks with all four sessions, n {len(B)}; sum bp: 24h {B.d24.sum():+.0f}")
for k in hrs:
    n2, m2, t2 = stats(B[k]); P(f"     {k:5s} hours {hrs[k]:>4} ({100*hrs[k]/24:.0f}% of day) sum {B[k].sum():+7.0f}bp = {100*B[k].sum()/B[['asia','eu','us','gap']].sum().sum():5.1f}% of total | mean {m2:+.2f} t {t2:+.2f} | per hour {m2/hrs[k]:+.3f}")
ex = B.asia - (8 / 24) * B.d24; n2, m2, t2 = stats(ex); P(f"   Asia minus 8/24 of same-day 24h return: {m2:+.2f}bp t {t2:+.2f}  (H0: Asia earns only its share of hours)")
ex2 = B.asia / 8 - (B.eu + B.us + B.gap) / 16; n2, m2, t2 = stats(ex2); P(f"   Asia per-hour minus rest-of-day per-hour: {m2:+.3f}bp/h t {t2:+.2f}")
ex3 = B.asia / 8 - (B.eu + B.us) / 13.5; n2, m2, t2 = stats(ex3); P(f"   Asia per-hour minus Europe+US per-hour (gap excluded): {m2:+.3f}bp/h t {t2:+.2f}")
# whole-sample drift incl. weekends, per hour
tot = 1e4 * np.log(CL[-1] / OP[0]); cal_h = (IDX[-1] - IDX[0]) / np.timedelta64(1, "h"); trd_h = cal_h * (5 * 23 / (7 * 24))
P(f"   total gold log return {tot:+.0f}bp over sample; per trading hour {tot/trd_h:+.3f}bp -> an 8h window 'deserves' {8*tot/trd_h:+.2f}bp from drift alone (Asia gross {m:+.2f})")
# all nights incl Monday mornings, share of all return
wkend = tot - A[["asia", "eu", "us", "gap"]].sum().sum()
P(f"   all days: asia {A.asia.sum():+.0f} eu {A.eu.sum():+.0f} us {A.us.sum():+.0f} gap {A.gap.sum():+.0f} | unassigned (weekend gaps/missing) {wkend:+.0f}")
# placebo: windows on a 30-min grid of London-clock starts, lengths 8..13h, all weekdays where both ends exist; skip windows spanning weekend
res = []
for st in np.arange(0, 24, 0.5):
    for L in [8, 9, 10, 11, 12, 13]:
        a = LD(int(st), int(60 * (st % 1)), -1); b = a + pd.Timedelta(hours=L)
        s = pd.Series(1e4 * (px_before(b) / px_after(a) - 1), index=DAYS)
        s = s[(a.dayofweek < 5) & (b.dayofweek < 5) & (a.dayofweek <= b.dayofweek)].dropna()   # no weekend inside
        if len(s) < 800: continue
        n2, m2, t2 = stats(s); y2 = s.groupby(s.index.year).mean(); res.append((st, L, n2, m2, t2, m2 / L, (y2 > 0).sum()))
R = pd.DataFrame(res, columns=["startLDN", "len", "n", "mean", "t", "perh", "yrs"])
R.to_csv("/home/claude/qlab/runs/research/checker412/placebo_windows.csv", index=False)
P(f"   placebo: {len(R)} fixed-clock windows (London start every 30min, 8-13h, no weekend inside): mean of means {R['mean'].mean():+.2f}bp, sd {R['mean'].std():.2f}; share with mean >= {m:.2f}: {100*(R['mean']>=m).mean():.1f}%; share with t >= {t:.2f}: {100*(R.t>=t).mean():.1f}%; share 7/7 years: {100*(R.yrs==7).mean():.1f}%")
P("   top 8 windows by t:"); P(R.sort_values("t", ascending=False).head(8).round(2).to_string(index=False))
P("   bottom 5 windows by t:"); P(R.sort_values("t").head(5).round(2).to_string(index=False))
P("   mean bp by start hour (8h windows):"); r8 = R[R.len == 8]; P("   " + " ".join(f"{s:04.1f}:{v:+.1f}" for s, v in zip(r8.startLDN, r8["mean"])))
# random-time placebo: random start minute per night, random length 8-13h, 2000 draws of a 'strategy' = fixed (start,len) drawn at random at minute resolution
rng = np.random.default_rng(7); pm = []
for _ in range(600):
    st = int(rng.integers(0, 1440)); L = int(rng.integers(480, 781)); a = LD(0, 0, -1) + pd.Timedelta(minutes=st); b = a + pd.Timedelta(minutes=L)
    s = pd.Series(1e4 * (px_before(b) / px_after(a) - 1), index=DAYS)
    s = s[(a.dayofweek < 5) & (b.dayofweek < 5) & (a.dayofweek <= b.dayofweek)].dropna()
    if len(s) < 800: continue
    pm.append(stats(s)[1:])
pm = np.array(pm); P(f"   random-minute placebo {len(pm)} windows: mean {pm[:,0].mean():+.2f}bp; share with mean >= Asia {100*(pm[:,0]>=m).mean():.1f}%; share t >= Asia {100*(pm[:,1]>=t).mean():.1f}%")
# down / sideways stretches
P("   sub-periods (gross / net 1.37, t gross, n, gold change over period):")
def sub(lbl, a, b):
    s = x[a:b]; n2, m2, t2 = stats(s); g = d.close[a:b]; P(f"     {lbl:38s} {m2:+.2f} / {m2-SP:+.2f}  t {t2:+.2f} n {n2}  gold {100*(g.iloc[-1]/g.iloc[0]-1):+.1f}%")
sub("2021-2022 (sideways)", "2021-01-01", "2022-12-31"); sub("Aug 2020 peak -> Mar 2021 low", "2020-08-07", "2021-03-08"); sub("Mar 2022 peak -> Nov 2022 low", "2022-03-08", "2022-11-03")
sub("2026 Jan-Nov", "2026-01-01", "2026-11-30"); sub("2020-2023", "2020-01-01", "2023-12-31"); sub("2024-2026", "2024-01-01", "2026-11-30")
dc = d.close.resample("D").last().dropna(); dc.index = dc.index.tz_localize(None); tr = (dc / dc.shift(60) - 1).shift(1).reindex(x.index, method="ffill")
for lbl, msk in [("trailing 60d gold return < 0", tr < 0), ("trailing 60d gold return >= 0", tr >= 0)]:
    n2, m2, t2 = stats(x[msk]); P(f"     {lbl:38s} {m2:+.2f} / {m2-SP:+.2f}  t {t2:+.2f} n {n2}")
mth = d.close.resample("ME").last().pct_change(); mm = x.groupby(x.index.to_period("M")).mean(); mr = pd.Series(mth.values, index=mth.index.tz_localize(None).to_period("M")).reindex(mm.index)
P(f"     months gold fell: mean nightly {mm[mr<0].mean():+.2f}bp ({(mr<0).sum()} months, {100*(mm[mr<0]>0).mean():.0f}% positive) | months gold rose: {mm[mr>0].mean():+.2f}bp ({(mr>0).sum()} months, {100*(mm[mr>0]>0).mean():.0f}% positive)")
# ---------- 4 funding timing
P("\n4. Funding timing")
e = NY(19, 0, -1)[tf]; el = e.tz_convert("Europe/London"); xl = LD(8)[tf]
P("   19:00 NY expressed in London clock, count of nights:", dict(pd.Series(el.strftime("%H:%M")).value_counts()))
f22 = (el.normalize() + pd.Timedelta(hours=22)); crosses = ((el < f22) & (xl > f22)) | ((el < f22 + pd.Timedelta(days=1)) & (xl > f22 + pd.Timedelta(days=1)))
P(f"   nights where the position is open at a 22:00 London mark: {int(crosses.sum())} of {len(e)}")
n17 = e.normalize() + pd.Timedelta(hours=17); P(f"   nights open at a 17:00 New York mark: {int(((e < n17) | (xl.tz_convert('America/New_York') > n17 + pd.Timedelta(days=1))).sum())}")
P(f"   hold length hours: {dict(pd.Series(((xl - e) / pd.Timedelta(hours=1))).round(1).value_counts())}")
for f in [1.9, 2.5]:
    nt = x - SP - f; n2, m2, t2 = stats(nt); P(f"   if {f}bp funding were charged every night: net {m2:+.2f}bp t {t2:+.2f}, {m2*n/6.9/100:+.2f}%/yr")
# ---------- 5 missing days
P("\n5. Missing nights")
allm = asia[tf]; P(f"   Tue-Fri mornings in range {len(allm)}, used {allm.notna().sum()}, dropped {allm.isna().sum()}")
miss = allm[allm.isna()].index; pe_ = pd.Series(px_after(NY(19, 0, -1)), index=DAYS); px_ = pd.Series(px_before(LD(8)), index=DAYS)
P(f"   dropped: no entry price {int(pe_[miss].isna().sum())}, no exit price {int(px_[miss].isna().sum())}; by year {dict(pd.Series(miss.year).value_counts().sort_index())}")
P("   dropped dates:", " ".join(str(z.date()) for z in miss))
# relaxed: take nearest available price within 6h after entry / before exit... and bound: price before gap -> after gap
wide = ses(NY(19, 0, -1), LD(8), np.timedelta64(180, "m"))[tf]; w = wide[miss].dropna()
P(f"   with a 3h tolerance {len(w)} of the dropped nights get a return: mean {w.mean():+.2f}bp, sum {w.sum():+.0f}bp; adding them: gross {pd.concat([x, w]).mean():+.2f}bp")
# return around dropped nights: last price before entry time -> first price after exit time (whatever the gap)
def lastbefore(ts):
    t_ = ts.tz_convert("UTC").tz_localize(None).values.astype("datetime64[ns]"); p = np.clip(np.searchsorted(IDX, t_, "left") - 1, 0, len(IDX) - 1); return CL[p]
def firstafter(ts):
    t_ = ts.tz_convert("UTC").tz_localize(None).values.astype("datetime64[ns]"); p = np.clip(np.searchsorted(IDX, t_, "left"), 0, len(IDX) - 1); return OP[p]
sp_ = pd.Series(1e4 * (firstafter(LD(8)) / lastbefore(NY(19, 0, -1)) - 1), index=DAYS)[miss]
P(f"   span return (last price before 19:00NY -> first price after 08:00LDN, any gap) over dropped nights: mean {sp_.mean():+.1f}bp sum {sp_.sum():+.0f}bp median {sp_.median():+.1f} (overlapping spans double count; an upper bound on what was skipped)")
P(f"   worst case: if every dropped night had lost 50bp: gross {(x.sum()-50*len(miss))/(n+len(miss)):+.2f}bp; if each had the span return: {(x.sum()+sp_.sum())/(n+len(miss)):+.2f}bp")
# night after / before a missing day vs others
nxt = x[x.index.isin(miss + pd.Timedelta(days=1))]; P(f"   used nights immediately after a dropped one: n {len(nxt)} mean {nxt.mean():+.2f}bp")
# ---------- 6 the gap
P("\n6. Gap 16:30-19:00 NY (bid quotes), Mon-Fri")
gp = pd.DataFrame({"1630": px_after(NY(16, 30)), "1655": px_before(NY(16, 55)), "1659": px_before(NY(17, 0)), "1800": px_after(NY(18, 0)), "1805": px_after(NY(18, 5)), "1815": px_after(NY(18, 15)), "1830": px_after(NY(18, 30)), "1900": px_after(NY(19, 0)), "2000": px_after(NY(20, 0))}, index=DAYS)[dow < 4]   # Mon-Thu evenings (Fri has no reopen)
for a, b in [("1630", "1900"), ("1630", "1655"), ("1655", "1659"), ("1659", "1800"), ("1800", "1805"), ("1805", "1815"), ("1815", "1830"), ("1830", "1900"), ("1900", "2000"), ("1630", "1659"), ("1659", "1900"), ("1805", "1900")]:
    r = (1e4 * (gp[b] / gp[a] - 1)).dropna(); n2, m2, t2 = stats(r); y2 = r.groupby(r.index.year).mean()
    P(f"   {a}->{b}: {m2:+.2f}bp t {t2:+.2f} n {n2} median {r.median():+.2f} win% {100*(r>0).mean():.0f} yrs>0 {(y2>0).sum()}/7")
P(f"   first bar after the break: minutes after 18:00 NY, distribution:")
t18 = NY(18, 0)[dow < 4]; tt = t18.tz_convert("UTC").tz_localize(None).values.astype("datetime64[ns]"); p = np.clip(np.searchsorted(IDX, tt, "left"), 0, len(IDX) - 1); lag = (IDX[p] - tt) / np.timedelta64(1, "m")
P("   ", pd.Series(lag[lag < 600]).describe().round(1).to_dict())
tl = NY(17, 0)[dow < 4]; tt = tl.tz_convert("UTC").tz_localize(None).values.astype("datetime64[ns]"); p = np.clip(np.searchsorted(IDX, tt, "left") - 1, 0, len(IDX) - 1); lead = (tt - IDX[p]) / np.timedelta64(1, "m")
P("    last bar before 17:00 NY, minutes before:", pd.Series(lead[lead < 600]).describe().round(1).to_dict())
g = gap[dow < 5].dropna(); n2, m2, t2 = stats(g)
P(f"   gap as claimed incl Fridays? n {n2} mean {m2:+.2f} t {t2:+.2f}; by weekday of 16:30: " + " ".join(f"{'MTWTF'[k]}{v:+.2f}(n{c})" for k, (v, c) in g.groupby(g.index.dayofweek).agg(['mean', 'size']).iterrows()))
for f, s_ in [(1.9, 1.37), (2.5, 1.37), (1.9, 3.0), (2.5, 3.0)]:
    P(f"   gap long net of funding {f} and spread {s_}: {m2-f-s_:+.2f}bp")
# ---------- 7 risk
P("\n7. Risk of nightly series net of 1.37bp (unlevered, bp of notional)")
P(f"   worst night {net.min():+.1f}bp on {net.idxmin().date()}; 5 worst: " + ", ".join(f"{k.date()} {v:+.0f}" for k, v in net.nsmallest(5).items()))
P(f"   best night {net.max():+.1f}bp on {net.idxmax().date()}; 1st/5th/95th/99th pct {np.percentile(net,1):+.0f} {np.percentile(net,5):+.0f} {np.percentile(net,95):+.0f} {np.percentile(net,99):+.0f}")
mo = net.groupby(net.index.to_period("M")).sum(); P(f"   worst month {mo.min():+.0f}bp ({mo.idxmin()}); best {mo.max():+.0f}bp ({mo.idxmax()}); months positive {100*(mo>0).mean():.0f}% of {len(mo)}")
eq = net.cumsum(); dd = eq - eq.cummax(); tr_ = dd.idxmin(); pk = eq[:tr_].idxmax(); rec = eq[tr_:][eq[tr_:] >= eq[pk]]
P(f"   max drawdown {dd.min():+.0f}bp ({dd.min()/100:+.2f}%) from {pk.date()} to {tr_.date()}; recovered {rec.index[0].date() if len(rec) else 'not by end of sample'}")
P(f"   total net {eq.iloc[-1]:+.0f}bp ({eq.iloc[-1]/100:+.1f}%) over 6.9y; annualised sd {net.std()*(n/6.9)**.5/100:.1f}%; Sharpe net {mn/net.std()*(n/6.9)**.5:+.2f}; gross {m/x.std()*(n/6.9)**.5:+.2f}")
# intranight adverse excursion using lows
lo = d.low.values; ea = NY(19, 0, -1)[tf].tz_convert("UTC").tz_localize(None).values.astype("datetime64[ns]"); xa = LD(8)[tf].tz_convert("UTC").tz_localize(None).values.astype("datetime64[ns]")
i0 = np.searchsorted(IDX, ea, "left"); i1 = np.searchsorted(IDX, xa, "left"); ok = allm.notna().values
mae = np.array([1e4 * (lo[a:b].min() / OP[a] - 1) for a, b, o in zip(i0, i1, ok) if o]); P(f"   worst intranight dip below entry: {mae.min():+.0f}bp; 1st pct {np.percentile(mae,1):+.0f}bp; median {np.median(mae):+.0f}bp")
# equity by half
net.to_csv("/home/claude/qlab/runs/research/checker412/asia_nightly_net.csv", header=["net_bp"])
