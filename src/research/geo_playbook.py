"""Geopolitical playbook map (doc 532). Rules and event lists: runs/research/geo_playbook/RULES.md and events.csv, committed before this ran.
Measures how each market moved on the day of a military strike / war outbreak / crisis and over the following 1-60 trading days, against ordinary periods."""
import numpy as np, pandas as pd, warnings; warnings.filterwarnings("ignore")
OUT = "runs/research/geo_playbook/"
def fred(n, d="data_geo"):
    x = pd.read_csv(f"{d}/{n}.csv"); x.columns = ["date", "v"]; x["date"] = pd.to_datetime(x.date); return pd.to_numeric(x.set_index("date").v, errors="coerce").dropna()
def yh(p, col="close"):
    x = pd.read_csv(p); x = x.rename(columns={x.columns[0]: "date"}); x.columns = [c.lower() for c in x.columns]; x["date"] = pd.to_datetime(x.date.astype(str).str[:10]); return pd.to_numeric(x.set_index("date")[col], errors="coerce").dropna()
spx = yh("data_hist/SPX_yahoo.csv"); s2 = fred("SP500"); spx = pd.concat([spx, s2[s2.index > spx.index[-1]]])
dm, db = fred("DTWEXM"), fred("DTWEXBGS"); r = pd.concat([dm.pct_change()[:"2005-12-31"], db.pct_change()["2006-01-01":]]).dropna(); usd = (1 + r).cumprod()
M = {"S&P 500": (spx, "pct"), "Nasdaq": (fred("NASDAQCOM"), "pct"), "DAX": (yh("data_daily/DAX.csv"), "pct"), "FTSE": (yh("data_daily/FTSE.csv"), "pct"), "VIX": (fred("VIXCLS"), "pts"),
     "Brent": (fred("DCOILBRENTEU")[lambda s: s > 0], "pct"), "WTI": (fred("DCOILWTICO")[lambda s: s > 0], "pct"), "Gold": (yh("data_commod/GOLD.csv"), "pct"),
     "10y yield": (fred("DGS10"), "pts"), "2y yield": (fred("DGS2"), "pts"), "Dollar": (usd, "pct"), "Yen per $": (fred("DEXJPUS"), "pct"), "Franc per $": (fred("DEXSZUS"), "pct"), "Bitcoin": (yh("data_daily/BTC.csv"), "pct")}
H = [1, 5, 10, 20, 40, 60]
def chg(p, a, b, kind): return (100 * (p.iloc[b] / p.iloc[a] - 1)) if kind == "pct" else (p.iloc[b] - p.iloc[a])
def measure(p, kind, d, two_day=False):
    """d = first reaction date. returns dict or None. two_day: event day = last obs strictly before d, on-day spans that day and the next (objective list)."""
    if two_day:
        i0 = p.index.searchsorted(pd.Timestamp(d)) - 1; i = i0 + 1; base = i0 - 1
    else:
        i = p.index.searchsorted(pd.Timestamp(d)); base = i - 1
    if base < 0 or i >= len(p) or (p.index[i] - pd.Timestamp(d)).days > 10: return None
    o = dict(day=p.index[i], d0=chg(p, base, i, kind))
    for h in H: o[f"f{h}"] = chg(p, i, i + h, kind) if i + h < len(p) else np.nan
    w = p.iloc[i + 1:i + 21]
    if len(w) == 20 and kind == "pct": o["low20"] = 100 * (w.min() / p.iloc[i] - 1); o["high20"] = 100 * (w.max() / p.iloc[i] - 1); o["back20"] = float((w >= p.iloc[base]).any()) if o["d0"] < 0 else float((w <= p.iloc[base]).any())
    return o
def ordinary(p, kind, start):
    q = p[start:]; return {f"f{h}": ((100 * (q.shift(-h) / q - 1)) if kind == "pct" else (q.shift(-h) - q)).mean() for h in H} | {"d0": ((100 * q.pct_change()) if kind == "pct" else q.diff()).mean()}
def tstat(x): x = x.dropna(); return x.mean() / (x.std(ddof=1) / len(x) ** .5) if len(x) > 2 and x.std() > 0 else np.nan
def table(E, two_day=False):
    rows = []
    for nm, (p, kind) in M.items():
        for _, e in E.iterrows():
            m = measure(p, kind, e["date"], two_day)
            if m: rows.append(dict(market=nm, unit=kind, **e.to_dict(), **m))
    return pd.DataFrame(rows)
def summ(T, label, cols=["d0"] + [f"f{h}" for h in H], minn=5):
    out = []
    for nm, (p, kind) in M.items():
        X = T[T.market == nm]
        if len(X) < minn: continue
        base = ordinary(p, kind, str(max(p.index[0], pd.Timestamp("1986-01-01")).date())); X = X.sort_values("date"); half = len(X) // 2
        for c in cols:
            x = X[c].dropna()
            if len(x) < minn: continue
            ex = x - base[c]; out.append(dict(group=label, market=nm, unit=kind, horizon=c, n=len(x), mean=x.mean(), median=x.median(), up=(x > 0).mean(), ordinary=base[c], excess=ex.mean(), t=tstat(ex), h1=ex.iloc[:half].mean() if c in X else np.nan, h2=ex.iloc[half:].mean()))
    return pd.DataFrame(out)
def show(S, title, hz=("d0", "f1", "f5", "f20", "f60")):
    print("\n==", title)
    for nm in M:
        X = S[S.market == nm]
        if not len(X): continue
        u = "%" if X.unit.iloc[0] == "pct" else "pt"
        print(f"  {nm:12s} n {int(X.n.max()):3d} | " + " | ".join(f"{h}: {X[X.horizon==h].excess.iloc[0]:+5.2f}{u} (t {X[X.horizon==h].t.iloc[0]:+4.1f}, up {X[X.horizon==h].up.iloc[0]:3.0%}, h {X[X.horizon==h].h1.iloc[0]:+.1f}/{X[X.horizon==h].h2.iloc[0]:+.1f})" for h in hz if len(X[X.horizon == h])))
if __name__ == "__main__":
    E = pd.read_csv(OUT + "events.csv"); cuba = E[E.date == "2026-12-28"]; En = E[E.date != "2026-12-28"]
    T = table(En); T.to_csv(OUT + "named_event_moves.csv", index=False)
    S = summ(T, "all named"); show(S, f"ALL NAMED EVENTS ({len(En)}): excess over ordinary (t, share up, first half / second half)"); allS = [S]
    splits = {"kind=strike": En.kind == "strike", "kind=war": En.kind == "war", "kind=crisis": En.kind == "crisis", "kind=terror": En.kind == "terror", "US is the striker": En.us_role == "striker", "US not the striker": En.us_role != "striker",
              "oil supply at risk": En.supply == 1, "no oil supply at risk": En.supply == 0, "Middle East": En.region == "mideast", "elsewhere": En.region == "other", "announced": En.announced == 1, "not announced": En.announced == 0,
              "US strike, limited (strike+striker)": (En.kind == "strike") & (En.us_role == "striker"), "since 2014": En.date >= "2014", "before 2014": En.date < "2014"}
    for k, m in splits.items():
        s = summ(T[T.date.isin(En[m].date)], k); allS.append(s); show(s, f"{k} ({int(m.sum())} events)")
    # by size of the first-day reaction in the market itself
    print("\n== BY FIRST-DAY REACTION (largest third by |d0| in that market, in its own direction, against the rest): does the first day continue?")
    for nm in M:
        X = T[T.market == nm].dropna(subset=["d0", "f5", "f20"])
        if len(X) < 15: continue
        big = X[X.d0.abs() >= X.d0.abs().quantile(2 / 3)]; sg = np.sign(big.d0)
        print(f"  {nm:12s} big first day n {len(big)}: next 5d in the same direction {(sg*big.f5).mean():+.2f} (cont. {((sg*big.f5)>0).mean():.0%}), 20d {(sg*big.f20).mean():+.2f} ({((sg*big.f20)>0).mean():.0%}), 60d {(sg*big.f60).mean():+.2f} | corr(d0,f20) all {X.d0.corr(X.f20):+.2f}")
    # shares: dip and recovery
    for nm in ("S&P 500", "Nasdaq", "DAX"):
        X = T[T.market == nm].dropna(subset=["low20"]); dn = X[X.d0 < 0]
        print(f"\n  {nm}: fell on the day in {len(dn)}/{len(X)} (avg {X.d0.mean():+.2f}%, worst {X.d0.min():+.1f}%); lowest close in next 20d avg {X.low20.mean():+.1f}% med {X.low20.median():+.1f}% worst {X.low20.min():+.1f}%; of the down days, first-day loss recovered within 20d: {dn.back20.mean():.0%}; +20d avg {X.f20.mean():+.2f}% (up {(X.f20>0).mean():.0%}); +60d {X.f60.mean():+.2f}% (up {(X.f60>0).mean():.0%})")
    # objective list
    g = pd.read_csv("data_risk/gpr_daily.csv", usecols=["date", "GPRD_ACT"]); g["date"] = pd.to_datetime(g.date); a = g.set_index("date").GPRD_ACT; ratio = a / a.shift(1).rolling(30).mean(); c = a[(ratio >= 3) & (a >= 200)]
    keep = []; last = pd.Timestamp("1900-01-01")
    for d in c.index:
        if (d - last).days >= 30: keep.append(d); last = d
    G = pd.DataFrame({"date": [str(d.date()) for d in keep], "act": [a[d] for d in keep], "ratio": [ratio[d] for d in keep]}); G.to_csv(OUT + "gpr_events.csv", index=False); print(f"\nOBJECTIVE LIST: {len(G)} GPR-acts spike days:", ", ".join(G.date))
    TG = table(G, two_day=True); TG.to_csv(OUT + "gpr_event_moves.csv", index=False); SG = summ(TG, "GPR objective"); show(SG, f"GPR OBJECTIVE LIST ({len(G)}): excess over ordinary; 'd0' = the day before the index date and the index date together"); allS.append(SG)
    A = pd.concat(allS); A.to_csv(OUT + "summary.csv", index=False)
    # playbook lines by the registered marks
    print("\n== PLAYBOOK LINES BY THE REGISTERED MARKS (named list; objective list must agree in sign)")
    obj = SG.set_index(["market", "horizon"]).excess
    for grp in A.group.unique():
        if grp == "GPR objective": continue
        for _, r_ in A[A.group == grp].iterrows():
            if abs(r_.t) >= 2 and np.sign(r_.h1) == np.sign(r_.h2) == np.sign(r_.excess) and (r_.up if r_.excess > 0 else 1 - r_.up) >= .6:
                o = obj.get((r_.market, r_.horizon), np.nan); ok = np.sign(o) == np.sign(r_.excess)
                print(f"  {'SUPPORTED ' if ok else 'in testing'} {grp:38s} {r_.market:12s} {r_.horizon:4s} n {r_.n:3d} excess {r_.excess:+6.2f} t {r_.t:+.1f} up {r_.up:.0%} halves {r_.h1:+.2f}/{r_.h2:+.2f} | objective list {o:+.2f}")
    # Cuba so far
    print("\n== CUBA 28 Dec 2026 so far (day itself, and next day where the data has it)")
    for nm, (p, kind) in M.items():
        m = measure(p, kind, "2026-12-28")
        if m: print(f"  {nm:12s} {str(m['day'].date())} on the day {m['d0']:+.2f}{'%' if kind=='pct' else 'pt'}  next day {m['f1']:+.2f}" if not np.isnan(m['f1']) else f"  {nm:12s} {str(m['day'].date())} on the day {m['d0']:+.2f}")
    # per-event table for the four main markets
    P = T[T.market.isin(["S&P 500", "Brent", "Gold", "Dollar", "10y yield"])].pivot_table(index=["date", "name"], columns="market", values=["d0", "f5", "f20", "f60"]).round(1); P.to_csv(OUT + "per_event.csv"); print("\n", P["d0"].join(P["f20"], lsuffix=" day", rsuffix=" +20d").to_string())
