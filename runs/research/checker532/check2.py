"""Part 2: gold timing, oil data, tradeability, GPR audit, Cuba ranges."""
import sys; sys.dont_write_bytecode = True
sys.path.insert(0, "/home/claude/qlab/runs/research/checker532")
from lib import *
raw = load_markets()
M = {k: Mkt(k, p, kind) for k, (p, kind) in raw.items()}
cal = M["SPX"].p.index
G = R + "runs/research/geo_playbook/"
E0 = pd.read_csv(G + "events.csv"); CUBA = E0[E0.date == "2026-12-28"]; E0 = E0[E0.date != "2026-12-28"].reset_index(drop=True)
C = pd.read_csv(R + "runs/research/checker532/date_corrections.csv")
E1 = E0.copy(); E1["date"] = E1.date.replace(dict(zip(C.old_date, C.new_date)))
A = pd.read_csv(R + "runs/research/checker532/additions.csv"); A = A[~A.note.fillna("").str.contains("CONFOUNDED")].drop(columns=["note"]).reset_index(drop=True)
ALL = pd.concat([E1, A]).sort_values("date").reset_index(drop=True)
P = lambda *a: print(*a)

# ============ 4a GOLD
P("===== 4a. GOLD: data and timing")
gf = ohlc("data_commod/GOLD.csv"); gd = ohlc("data_daily/GOLD.csv"); gld = ohlc("data_commod/ETF_GLD.csv")
j = gf.join(gd, rsuffix="_d", how="inner")
P(f"  data_commod/GOLD vs data_daily/GOLD: {len(j)} common days, closes differ by >0.1% on {((j.close/j.close_d-1).abs()>.001).sum()} days (same Yahoo GC=F series)")
P("  share of days with open=high=low=close (no real bar) by period:", {k: round(float(((v.open == v.close) & (v.high == v.low)).mean()), 2) for k, v in gf.groupby(gf.index.year // 5 * 5)})
P("  share of days with volume < 100 by period:", {k: round(float((v.volume < 100).mean()), 2) for k, v in gf.groupby(gf.index.year // 5 * 5)})
rf = gf.close.pct_change(); rg = gld.close.pct_change(); jj = pd.concat([rf, rg, rg.shift(-1), rg.shift(1)], axis=1).dropna(); jj.columns = ["fut", "gld", "gld_next", "gld_prev"]
P(f"  corr futures close-close with GLD same day {jj.fut.corr(jj.gld):.3f}, with GLD next day {jj.fut.corr(jj.gld_next):.3f}, GLD previous day {jj.fut.corr(jj.gld_prev):.3f}")
# regression fut_t on gld_t and gld_{t-1}: if futures close is stamped EARLIER than GLD close, GLD_t-1 afternoon leaks into fut_t
X = np.column_stack([np.ones(len(jj)), jj.gld, jj.gld_prev, jj.gld_next]); b = np.linalg.lstsq(X, jj.fut.values, rcond=None)[0]
P(f"  regression futures_t = {b[1]:.2f}*GLD_t + {b[2]:.2f}*GLD_t-1 + {b[3]:.2f}*GLD_t+1  (a positive t-1 weight = the futures close is taken EARLIER in the day than GLD's 4pm close)")
for per in (("2004", "2012"), ("2013", "2019"), ("2020", "2026")):
    q = jj[per[0]:per[1]]; X = np.column_stack([np.ones(len(q)), q.gld, q.gld_prev, q.gld_next]); b = np.linalg.lstsq(X, q.fut.values, rcond=None)[0]
    P(f"     {per}: GLD_t {b[1]:.2f}, GLD_t-1 {b[2]:.2f}, GLD_t+1 {b[3]:.2f}")


def gold_table(E, lab):
    rows = []
    for d in E.date:
        d = pd.Timestamp(d)
        i = gld.index.searchsorted(d)
        if i < 1 or i + 2 >= len(gld) or (gld.index[i] - d).days > 10: continue
        k = gf.index.searchsorted(d)
        c_1, o0, c0, o1, c1 = gld.close.iloc[i - 1], gld.open.iloc[i], gld.close.iloc[i], gld.open.iloc[i + 1], gld.close.iloc[i + 1]
        rows.append(dict(date=d, gap0=100 * (o0 / c_1 - 1), oc0=100 * (c0 / o0 - 1), cc0=100 * (c0 / c_1 - 1), gap1=100 * (o1 / c0 - 1), oc1=100 * (c1 / o1 - 1), cc1=100 * (c1 / c0 - 1),
                         fut0=100 * (gf.close.iloc[k] / gf.close.iloc[k - 1] - 1), fut1=100 * (gf.close.iloc[k + 1] / gf.close.iloc[k] - 1),
                         fut_oc1=100 * (gf.close.iloc[k + 1] / gf.open.iloc[k + 1] - 1), fut_gap1=100 * (gf.open.iloc[k + 1] / gf.close.iloc[k] - 1)))
    T = pd.DataFrame(rows)
    P(f"  {lab}: n {len(T)} (GLD era, Nov 2004 on)")
    for c, nm in (("fut0", "futures day 0 close-close"), ("cc0", "GLD day 0 close-close"), ("gap0", "GLD day 0 overnight gap"), ("oc0", "GLD day 0 open-to-close"),
                  ("fut1", "futures next day close-close"), ("fut_gap1", "futures next day close-to-open"), ("fut_oc1", "futures next day open-to-close"),
                  ("cc1", "GLD next day close-close"), ("gap1", "GLD next day close-to-open"), ("oc1", "GLD next day open-to-close")):
        P(f"     {nm:34s} mean {T[c].mean():+.2f}% med {T[c].median():+.2f} t {tstat(T[c]):+.1f} up {(T[c]>0).mean():.0%}")
    return T


TG0 = gold_table(E0, "proposer list"); TGA = gold_table(A, "my additions"); TGC = gold_table(ALL, "combined")
m = M["GOLD"]; up = m.mm[(m.mm.d0 >= .5)]
P(f"  any gold day up 0.5% or more since 2000 (n {len(up)}): next day mean {up.f1.mean():+.3f}%, up {(up.f1>0).mean():.0%}; day up >=1% (n {(m.mm.d0>=1).sum()}): next {m.mm[m.mm.d0>=1].f1.mean():+.3f}%")
X = m.moves(E0); P(f"  proposer events: corr(day 0, next day) {X.d0.corr(X.f1):+.2f}; events where gold ROSE on day 0 (n {(X.d0>0).sum()}): next day {X[X.d0>0].f1.mean():+.2f}; where it rose >=1% (n {(X.d0>=1).sum()}): {X[X.d0>=1].f1.mean():+.2f}")
X = m.moves(A); P(f"  additions: day 0 rose (n {(X.d0>0).sum()}): next day {X[X.d0>0].f1.mean():+.2f}; rose >=1% (n {(X.d0>=1).sum()}): {X[X.d0>=1].f1.mean():+.2f}")
X = m.moves(E0).sort_values("f1"); P("  proposer list, five biggest next-day falls:", [(str(a)[:10], round(b, 1)) for a, b in zip(X.day[:5], X.f1[:5])], "| next-day mean without them:", round(X.f1[5:].mean(), 2))

# ============ 4b OIL
P("\n===== 4b. OIL: data")
for nm in ("WTI", "BRENT"):
    p = M[nm].p; bd = pd.bdate_range(p.index[0], p.index[-1]); miss = bd.difference(p.index)
    P(f"  FRED {nm}: {len(miss)} business days with no price ({len(miss)/len(bd):.1%}; about 9 a year would be holidays = ~{9*41})")
    bad = []
    for d in E0.date:
        d = pd.Timestamp(d); i = p.index.searchsorted(d)
        span = (p.index[i] - p.index[i - 1]).days if 0 < i < len(p) else 0
        nb = len(pd.bdate_range(p.index[i - 1], p.index[i])) - 1 if 0 < i < len(p) else 0
        if nb > 1 and not (nb == 2 and False): bad.append(f"{str(d.date())}:{str(p.index[i-1].date())[5:]}->{str(p.index[i].date())[5:]}({nb}bd)")
    P(f"     proposer events whose 'on the day' move spans more than one business day in FRED {nm}: {len(bad)} -> " + ", ".join(bad))
P("  1991-01-17: FRED WTI 32.25 -> 21.48 (-33.4%), Brent 30.28 -> 21.10 (-30.3%). Genuine (crude collapsed when the air war went well), not a bad print - but one observation.")
fw = close("data_commod/WTI.csv"); fb = close("data_commod/BRENT.csv"); uso = close("data_commod/ETF_USO.csv"); bno = close("data_commod/ETF_BNO.csv")
fw = fw[fw > 0]
ALT = {"WTI future": Mkt("WTIF", fw, "pct"), "Brent future": Mkt("BRF", fb, "pct"), "USO": Mkt("USO", uso, "pct"), "BNO": Mkt("BNO", bno, "pct")}
P("  alt series start:", {k: str(v.p.index[0].date()) for k, v in ALT.items()})
P("  2020-04-20: FRED WTI negative print dropped by the proposer; WTI future file min:", round(float(close("data_commod/WTI.csv").min()), 2))
OL = [("on the day, unannounced", "d0", lambda e: e.announced == 0), ("+60d, unannounced", "f60", lambda e: e.announced == 0), ("+60d, no supply risk", "f60", lambda e: e.supply == 0),
      ("+60d, unannounced & no supply", "f60", lambda e: (e.supply == 0) & (e.announced == 0)), ("+5d, war outbreaks", "f5", lambda e: e.kind == "war"), ("on the day, announced", "d0", lambda e: e.announced == 1),
      ("day5->day60, unann & no supply", "x", lambda e: (e.supply == 0) & (e.announced == 0))]
for lab, E in (("proposer list", E0), ("additions", A), ("combined", ALL)):
    P(f"  -- {lab}")
    for ln, c, f in OL:
        s = f"     {ln:32s}"
        for nm, mk in list({"FRED WTI": M["WTI"], "FRED Brent": M["BRENT"]}.items()) + list(ALT.items()):
            X = mk.moves(E[f(E)])
            if c == "x":
                X["x"] = 100 * ((1 + X.f60 / 100) / (1 + X.f5 / 100) - 1); base = 100 * ((1 + mk.mm.f60 / 100) / (1 + mk.mm.f5 / 100) - 1)
            else:
                base = mk.mm[c]
            x = X[c].dropna()
            if len(x) < 5: s += f" | {nm} n{len(x)}"; continue
            s += f" | {nm} n{len(x)} mean {x.mean():+.1f} med {x.median():+.1f} (ord {base.mean():+.1f}/{base.median():+.1f}) t {tstat(x-base.mean()):+.1f}"
        P(s)
# same events on spot and future
P("  -- proposer list, events since 2007-08 only, same events on each series (mean / median):")
for ln, c, f in OL[:6]:
    s = f"     {ln:32s}"
    for nm, mk in (("FRED Brent", M["BRENT"]), ("Brent future", ALT["Brent future"]), ("FRED WTI", M["WTI"]), ("WTI future", ALT["WTI future"])):
        X = mk.moves(E0[f(E0) & (E0.date >= "2007-08-01")]); x = X[c].dropna(); s += f" | {nm} n{len(x)} {x.mean():+.2f}/{x.median():+.2f}"
    P(s)
X = M["WTI"].moves(E0[E0.supply == 0]).sort_values("f60")
P("  proposer 'no supply risk' WTI +60d by event:", ", ".join(f"{str(d)[:10]} {v:+.0f}" for d, v in zip(X.day, X.f60)))
P("     by era: " + ", ".join(f"{k}: n{len(v)} mean {v.f60.mean():+.1f}" for k, v in X.groupby(pd.cut(X.day.dt.year, [1985, 1999, 2007, 2013, 2016, 2027]))))
X = M["WTI"].moves(A[A.supply == 0]).sort_values("f60")
P("  additions 'no supply risk' WTI +60d by event:", ", ".join(f"{str(d)[:10]} {v:+.0f}" for d, v in zip(X.day, X.f60)))
X = M["WTI"].moves(E0[E0.kind == "war"]).sort_values("f5")
P("  proposer war outbreaks WTI +5d by event:", ", ".join(f"{str(d)[:10]} {v:+.1f}" for d, v in zip(X.day, X.f5)), "| mean without the top two:", round(X.f5.iloc[:-2].mean(), 2))
X = M["WTI"].moves(A[A.kind == "war"]).sort_values("f5")
P("  additions war outbreaks WTI +5d by event:", ", ".join(f"{str(d)[:10]} {v:+.1f}" for d, v in zip(X.day, X.f5)))

# ============ 4c splices
P("\n===== 4c. S&P and dollar splices")
y = close("data_hist/SPX_yahoo.csv"); f = fred("SP500"); jn = pd.concat([y, f], axis=1).dropna(); jn.columns = ["y", "f"]
P(f"  S&P Yahoo v FRED overlap {len(jn)} days: max |diff| {((jn.y/jn.f-1).abs().max())*100:.3f}%; Yahoo ends {y.index[-1].date()}; FRED-only days after: {(f.index>y.index[-1]).sum()}; business days missing from spliced S&P since 1986: {len(pd.bdate_range('1986-01-01', cal[-1]).difference(cal))}")
dm, db = fred("DTWEXM"), fred("DTWEXBGS"); q = pd.concat([dm.pct_change(), db.pct_change()], axis=1).dropna(); q.columns = ["m", "b"]
P(f"  dollar: major v broad daily-return corr on the 2006-2019 overlap {q.m.corr(q.b):.2f}; daily vol major {q.m.std()*100:.2f}% v broad {q.b.std()*100:.2f}% (a different, calmer basket after 2006 - the splice changes what is measured)")

# ============ 6 TRADES
P("\n===== 6. TRADEABILITY (net of round-trip cost and financing; close-to-close)")


def trades(p, E, entry_off, hold, side, cost, fin, lab):
    rows = []
    v = p.values
    for d in E.date:
        d = pd.Timestamp(d); i = p.index.searchsorted(d)
        if i < 1 or i >= len(p) or (p.index[i] - d).days > 10: continue
        e = i + entry_off; x = e + hold
        if x >= len(p): continue
        days = (p.index[x] - p.index[e]).days
        g = side * (v[x] / v[e] - 1) * 100
        path = side * (v[e + 1:x + 1] / v[e] - 1) * 100
        rows.append(dict(date=p.index[e], gross=g, net=g - cost - fin * days / 365 * 100, mae=min(path.min(), 0), days=days))
    T = pd.DataFrame(rows)
    if len(T) < 3: P(f"  {lab}: n {len(T)}"); return T
    T = T.sort_values("date"); lose = (T.net <= 0).astype(int).values; run = mx = 0
    for z in lose:
        run = run + 1 if z else 0; mx = max(mx, run)
    yrs = (p.index[-1] - max(p.index[0], pd.Timestamp("1986-01-01"))).days / 365.25
    dec = " ".join(f"{k}s {v.net.mean():+.2f}({len(v)})" for k, v in T.groupby(T.date.dt.year // 10 * 10))
    s14 = T[T.date >= "2014"]
    P(f"  {lab}: n {len(T)} ({len(T)/yrs:.1f}/yr) gross {T.gross.mean():+.2f} | NET mean {T.net.mean():+.2f} med {T.net.median():+.2f} t {tstat(T.net):+.1f} win {(T.net>0).mean():.0%} worst {T.net.min():+.1f} worst run of losers {mx} | "
      f"adverse move inside hold: med {T.mae.median():.1f} p80 {T.mae.quantile(.2):.1f} p95 {T.mae.quantile(.05):.1f} worst {T.mae.min():.1f} | by decade {dec} | since 2014 {s14.net.mean():+.2f} ({len(s14)}, win {(s14.net>0).mean():.0%})")
    return T


def uncond(p, hold, side, cost, fin, start="1986"):
    q = p[start:]; g = side * (q.shift(-hold) / q - 1) * 100; return g.mean() - cost - fin * hold * 1.45 / 365 * 100, (g - cost - fin * hold * 1.45 / 365 * 100 > 0).mean()


spx, ndq, gold, wti, brent = M["SPX"].p, M["NDQ"].p, M["GOLD"].p, M["WTI"].p, M["BRENT"].p
gldc = gld.close
for lab, E in (("PROPOSER LIST (my dates)", E1), ("MY ADDITIONS", A), ("COMBINED", ALL)):
    P(f" --- {lab}")
    for off, tag in ((0, "entry at event close"), (1, "entry ONE DAY LATE")):
        trades(gold, E, off, 1, -1, .03, .03, f"(i) short gold future 1 day, {tag}")
        trades(gldc, E, off, 1, -1, .03, .03, f"(i) short GLD 1 day, {tag}")
        trades(spx, E, off, 20, 1, .03, .07, f"(ii) long S&P 20d all, {tag}")
        trades(ndq, E, off, 20, 1, .03, .07, f"(ii) long Nasdaq 20d all, {tag}")
        trades(spx, E[E.kind == "strike"], off, 20, 1, .03, .07, f"(ii) long S&P 20d strikes, {tag}")
        trades(ndq, E[E.kind == "strike"], off, 20, 1, .03, .07, f"(ii) long Nasdaq 20d strikes, {tag}")
        Es = E[(E.supply == 0) & (E.announced == 0)]
        trades(wti, Es, 5 + off, 55, -1, .10, .03, f"(iii) short FRED WTI day5->day60, unann & no supply, {tag}")
        trades(brent, Es, 5 + off, 55, -1, .10, .03, f"(iii) short FRED Brent day5->day60, unann & no supply, {tag}")
        trades(fw, Es, 5 + off, 55, -1, .10, .03, f"(iii) short WTI future day5->day60 (2000 on), {tag}")
        trades(wti, E[E.kind == "war"], off, 5, 1, .10, .07, f"(iv) long FRED WTI 5d after war outbreak, {tag}")
        trades(fw, E[E.kind == "war"], off, 5, 1, .10, .07, f"(iv) long WTI future 5d after war outbreak (2000 on), {tag}")
        trades(uso, E[E.kind == "war"], off, 5, 1, .10, .07, f"(iv) long USO 5d after war outbreak (2006 on), {tag}")
L439 = ['1990-08-02', '2006-07-12', '2011-02-21', '2014-06-10', '2019-09-16', '2020-01-03', '2022-02-24', '2023-10-09', '2024-04-15', '2024-10-01', '2025-06-13', '2026-03-02',
        '2001-09-12', '2002-04-08', '2008-08-08', '2011-03-21', '2013-08-27', '2017-06-05', '2018-04-16', '2019-06-13', '2019-06-20', '2021-05-10', '2022-03-07', '2024-01-12', '2024-04-19']
E439 = pd.DataFrame({"date": L439})
P(" --- CHECKER-439 LIST (25 oil events)")
for off, tag in ((0, "as specified"), (1, "one day late")):
    trades(brent, E439, 5 + off, 55, -1, .10, .03, f"(iii-439) short FRED Brent day5->day60, {tag}")
    trades(fb, E439, 5 + off, 55, -1, .10, .03, f"(iii-439) short Brent future day5->day60 (2007 on), {tag}")
    trades(brent, E439, off, 60, -1, .10, .03, f"(iii-439) short FRED Brent day0->day60, {tag}")
P(" --- reference: the same trade on ANY day (net of the same costs)")
for nm, p, h, sd, c, fn, st in (("short gold 1d", gold, 1, -1, .03, .03, "2000"), ("long S&P 20d", spx, 20, 1, .03, .07, "1986"), ("long Nasdaq 20d", ndq, 20, 1, .03, .07, "1986"), ("long S&P 20d since 2014", spx, 20, 1, .03, .07, "2014"),
                               ("long Nasdaq 20d since 2014", ndq, 20, 1, .03, .07, "2014"), ("short WTI 55d", wti, 55, -1, .10, .03, "1986"), ("long WTI 5d", wti, 5, 1, .10, .07, "1986")):
    a, b = uncond(p, h, sd, c, fn, st); P(f"     {nm:28s} net mean {a:+.2f}% win {b:.0%}")

# ============ 7 GPR
P("\n===== 7. GPR OBJECTIVE LIST AUDIT")
g = pd.read_csv(R + "data_risk/gpr_daily.csv", usecols=["date", "GPRD", "GPRD_ACT", "N10D"]); g["date"] = pd.to_datetime(g.date); g = g.set_index("date")
GE = pd.read_csv(G + "gpr_events.csv")
wd = pd.to_datetime(GE.date).dt.day_name().str[:3].value_counts().to_dict()
P("  weekday of the 42 index dates:", wd, "| all-days share of Sat+Sun = 29%")
P("  GPRD_ACT mean by weekday (whole sample):", g.GPRD_ACT.groupby(g.index.day_name().str[:3]).mean().round(0).to_dict(), "| articles N10D by weekday:", g.N10D.groupby(g.index.day_name().str[:3]).mean().round(0).to_dict())
P("  GPRD_ACT daily: median", round(g.GPRD_ACT.median()), "sd of day-to-day ratio to trailing 30d mean:", round((g.GPRD_ACT / g.GPRD_ACT.shift(1).rolling(30).mean()).std(), 2), "| days meeting 3x&200 before spacing:", int(((g.GPRD_ACT / g.GPRD_ACT.shift(1).rolling(30).mean() >= 3) & (g.GPRD_ACT >= 200)).sum()))
named = pd.to_datetime(pd.concat([E0.date, A.date]))
P("  each GPR date: weekday, acts level, days since the nearest listed event before it (mine or the proposer's), S&P two-day move")
for d in pd.to_datetime(GE.date):
    prev = named[named <= d]; lag = (d - prev.max()).days if len(prev) else None
    i0 = cal.searchsorted(d) - 1
    mv = 100 * (M["SPX"].p.iloc[i0 + 1] / M["SPX"].p.iloc[i0 - 1] - 1) if i0 + 1 < len(cal) else np.nan
    P(f"     {d.date()} {d.day_name()[:3]} act {g.GPRD_ACT[d]:4.0f} lag {lag} S&P {mv:+.1f}")
hit = sum(((pd.to_datetime(GE.date) - e).dt.days.between(0, 4)).any() for e in pd.to_datetime(E0.date))
P(f"  proposer named events (57) that have a GPR spike date 0-4 days after them: {hit}; GPR dates (1986 on) within 0-4 days after ANY listed event (134): {sum(((d - named).dt.days.between(0, 4)).any() for d in pd.to_datetime(GE.date) if d.year >= 1986)} of {(pd.to_datetime(GE.date).dt.year >= 1986).sum()}")


def gpr_lines(dates, lab, shift_back=1):
    """proposer convention: i0 = last trading day strictly before index date; d0 = i0-1 -> i0+1 ; forward from i0+1"""
    P(f"  -- {lab} ({len(dates)} dates)")
    for nm, c in (("GOLD", "d0"), ("GOLD", "f1"), ("SPX", "f20"), ("NDQ", "f20"), ("DAX", "d0"), ("BRENT", "d0"), ("WTI", "d0"), ("BRENT", "f60"), ("WTI", "f60"), ("WTI", "f5"), ("VIX", "f20")):
        mk = M[nm]; p = mk.p; rows = []
        for d in pd.to_datetime(dates):
            i0 = p.index.searchsorted(d) - 1; i = i0 + 1; b = i0 - 1
            if b < 0 or i >= len(p) or (p.index[i] - d).days > 10: continue
            if c == "d0":
                rows.append((100 * (p.iloc[i] / p.iloc[b] - 1) if mk.kind == "pct" else p.iloc[i] - p.iloc[b]) - 2 * mk.base["d0"])
            else:
                rows.append(mk.mm[c].iloc[i] - mk.base[c])
        x = pd.Series(rows).dropna()
        P(f"     {nm:6s} {c:4s} n {len(x):3d} excess {x.mean():+6.2f} med {x.median():+6.2f} t {tstat(x):+5.1f} share>0 {(x>0).mean():.0%}")


gpr_lines(GE.date, "proposer's 3x-spike list, proposer's market-day convention")
# alternative defined before returns: top 40 days by GPRD_ACT LEVEL since 1986, greedy with 30-calendar-day spacing
s = g.GPRD_ACT["1986":].sort_values(ascending=False); pick = []
for d in s.index:
    if all(abs((d - q).days) >= 30 for q in pick): pick.append(d)
    if len(pick) == 40: break
pick = sorted(pick)
P("  alternative list (top 40 by acts level, 30-day spacing):", ", ".join(str(d.date()) for d in pick))
P("     by year:", pd.Series([d.year for d in pick]).value_counts().sort_index().to_dict())
gpr_lines([str(d.date()) for d in pick], "alternative: top-40 level list, same market-day convention")
s = g.GPRD["1986":].sort_values(ascending=False); pick2 = []
for d in s.index:
    if all(abs((d - q).days) >= 30 for q in pick2): pick2.append(d)
    if len(pick2) == 40: break
gpr_lines([str(d.date()) for d in sorted(pick2)], "alternative 2: top-40 by headline GPRD level")

# ============ 9 CUBA
P("\n===== 9. CUBA 28 Dec 2026: what the data shows so far, and the historical ranges")
for nm in ("SPX", "NDQ", "DAX", "VIX", "GOLD", "WTI", "BRENT", "Y10", "USD"):
    mk = M[nm]; i = mk.p.index.searchsorted(pd.Timestamp("2026-12-28"))
    if i >= len(mk.p): P(f"  {nm}: no data yet (series ends {mk.p.index[-1].date()})"); continue
    P(f"  {nm}: {mk.p.index[i].date()} on the day {mk.mm.d0.iloc[i]:+.2f}" + (f", next day {mk.mm.d0.iloc[i+1]:+.2f}" if i + 1 < len(mk.p) else "") + f" (series ends {mk.p.index[-1].date()})")
for nm, s_ in (("WTI future", fw), ("Brent future", fb), ("GLD", gldc)):
    i = s_.index.searchsorted(pd.Timestamp("2026-12-28")); P(f"  {nm}: on the day {100*(s_.iloc[i]/s_.iloc[i-1]-1):+.2f}" + (f", next day {100*(s_.iloc[i+1]/s_.iloc[i]-1):+.2f}" if i + 1 < len(s_) else ""))
GR = {"all limited strikes (combined list)": ALL[ALL.kind == "strike"], "US limited strikes (combined)": ALL[(ALL.kind == "strike") & (ALL.us_role == "striker")],
      "strikes, no supply risk, unannounced (combined)": ALL[(ALL.kind == "strike") & (ALL.supply == 0) & (ALL.announced == 0)], "US strikes outside the Middle East (combined)": ALL[(ALL.us_role == "striker") & (ALL.region == "other") & (ALL.kind != "crisis")],
      "all events (combined)": ALL}
for nm in ("SPX", "NDQ", "WTI", "BRENT", "GOLD"):
    mk = M[nm]
    P(f"  {nm}: ordinary (any day since 1986/series start) quartiles: " + " | ".join(f"{c} {mk.mm[c].quantile(.25):+.1f}/{mk.mm[c].median():+.1f}/{mk.mm[c].quantile(.75):+.1f} mean {mk.mm[c].mean():+.1f}" for c in ("f5", "f20", "f60")))
    for gl, EE in GR.items():
        X = mk.moves(EE)
        P(f"     {gl:48s} n {len(X):3d}: " + " | ".join(f"{c} {X[c].quantile(.25):+.1f}/{X[c].median():+.1f}/{X[c].quantile(.75):+.1f} mean {X[c].mean():+.1f} up {(X[c]>0).mean():.0%}" for c in ("f5", "f20", "f60")))
X = M["SPX"].moves(ALL[(ALL.us_role == "striker") & (ALL.region == "other") & (ALL.kind != "crisis")])
P("  US strikes outside the Middle East:", ", ".join(f"{d} S&P20d {v:+.1f}" for d, v in zip(X.date, X.f20)))
