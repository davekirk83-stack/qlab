"""Doc 451 -- YEN CARRY-UNWIND FLUSH (new idea, 24 Dec 2026; doc 450 request 5, mechanism first). RULES AND PASS MARKS FIXED BEFORE THE RUN.
WHO IS FORCED: yen-funded carry positions (long US tech, EM currencies, high-yield FX, funded in yen) are held on margin. When the yen jumps, margin calls force
leveraged holders to sell WHATEVER IS LIQUID, whatever its value (Aug 2024: Nikkei -12% in a day, VIX intraday 65, fully reversed within weeks). The forced selling ends when
the margin is cleared, so the price drop that comes with a fast yen jump should be partly reversed in days. Why it might NOT work: Oct 2008 and Mar 2020 were
yen jumps inside a real bear market, where the fall continued. This test reports both. Account: IG spread bet (US 500 / US Tech 100 / Germany 40 / Japan 225), hold 1-20 days.
Also the contingency question for the S&P short held by DK in the investing account (research only): what does the S&P do in the days after a yen spike?
TRIGGERS (DK's own alert thresholds from doc 450, so nothing is tuned): on USDJPY daily closes (data_daily/USDJPY.csv, 2000-2026, date D = the bar's date):
  A = 5-day: close_D / close_{D-5 rows} - 1 <= -3.1%   (5 yen at 161.8)
  B = 1-day: close_D / close_{D-1 row}  - 1 <= -2.0%
  Clustering: after a trigger of a variant, the next 10 rows of that variant are ignored (first day of a cluster is the event).
NO LOOK-AHEAD: USDJPY's daily bar is midnight-to-midnight UTC, so its close is only known at the end of D. Entry is therefore at the first bar of the traded market
that begins AFTER D: for US 500 / US Tech 100 / Germany 40 the OPEN of the first trading date > D (14:30 / 14:30 / 08:00 UTC, after the USDJPY close); for Japan 225,
gold and BTC (whose daily bars open at or before the end of D) the CLOSE of the first trading date > D (one day more conservative).
HOLD h in {1, 5, 20} bars: open-entry exits at the close of bar E+h-1; close-entry exits at the close of bar E+h (E = entry bar). Trades whose calendar span is
more than 3h+4 days (data gaps) are dropped.
COSTS (net returns): round trip US500 4bp, NDX 5bp, DAX 6bp, N225 8bp, gold 4bp, BTC 20bp (assumed IG-like spreads, not checked against live quotes) PLUS financing per
calendar night held: 1.9bp (7%/yr) for indices and gold, 3.5bp for BTC. Long only (direction from the mechanism).
BASELINE: the same instrument, entry mode and hold on EVERY day 2000-2026 (unconditional drift, net of the same costs). PERMUTATION CONTROL: 10,000 draws of n random entry
dates; percentile of the event mean among them.
PRIMARY TESTS (the verdict): US 500 and US Tech 100, hold 5 bars, triggers A and B (four cells). Everything else is reported, not part of the verdict.
PASS MARKS (answer 1, did it make money): M1 = at least 12 events with a valid trade, mean NET return > 0, positive in BOTH halves of the events (split at the median event date),
  and still > 0 after dropping the two best events. M2 (answer 2, beyond luck, reported never decisive): event mean above the 95th percentile of the permutation draws
  and t >= 2 (events treated as independent).
VERDICT RULE: a primary cell that meets M1 -> PAPER TRACKING / DEMO candidate (M2 only decides whether it can be called proven). M1 not met but the mean is positive -> in testing.
Mean <= 0 -> closed for that cell. Event check (CPI/FOMC/payrolls, months, weekdays) is run on the US 500 A 5-bar trade list with src/research/event_check_trades.py.
EXPLORATORY (labelled so, not in the verdict): split the events by whether the S&P was more than 15% below its 250-day high at D (bear-market yen jumps) or not; what the
RSI4-family dip books (runs/research/dip_books_improve_trades.csv.gz; t = entry date) did when they entered within 7 calendar days after an A event, against their average.
NAMED EVENTS from doc 450 (Aug 2007, Oct 2008, Mar 2011, Aug 2015, Jan 2016, Aug 2024 and Mar 2020, Apr 2025): reported whether the triggers caught them.
DATA CAVEAT: USDJPY daily from Yahoo (spot FX close), index data Yahoo daily; Oct 1998 (LTCM) is before the data starts, so it is not tested."""
import os, numpy as np, pandas as pd
os.chdir(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
OUT = "runs/research"; os.makedirs(OUT, exist_ok=True)
INST = {  # name: (file, entry mode, round-trip bp, funding bp/night)
    "SPX": ("SPX", "open", 4, 1.9), "NDX": ("NDX", "open", 5, 1.9), "DAX": ("DAX", "open", 6, 1.9),
    "N225": ("N225", "close", 8, 1.9), "GOLD": ("GOLD", "close", 4, 1.9), "BTC": ("BTC", "close", 20, 3.5)}
HOLDS = (1, 5, 20)

def load(n):
    x = pd.read_csv(f"data_daily/{n}.csv", index_col=0); x.index = pd.to_datetime(x.index, utc=True).tz_localize(None).normalize()
    x = x[~x.index.duplicated(keep="last")].sort_index(); return x[["open", "close"]].dropna()

def triggers():
    u = load("USDJPY").close; out = {}
    for v, s in {"A": u / u.shift(5) - 1 <= -0.031, "B": u / u.shift(1) - 1 <= -0.02}.items():
        idx = np.where(s.values)[0]; keep = []; last = -999
        for i in idx:
            if i - last > 10: keep.append(i)
            last = i if i - last > 10 else last
        out[v] = pd.DataFrame({"D": u.index[keep], "ch5": (u / u.shift(5) - 1).values[keep], "ch1": (u / u.shift(1) - 1).values[keep]})
    return out

def trade(X, mode, rt, fund, D, h):
    """Return (entry_date, exit_date, net return) for an event date D or None."""
    ix = X.index; e = ix.searchsorted(D, side="right")
    if e >= len(ix): return None
    xi = e + h - 1 if mode == "open" else e + h
    if xi >= len(ix) or (ix[e] - D).days > 7: return None
    if (ix[xi] - ix[e]).days > 3 * h + 4: return None
    p0 = X.open.iloc[e] if mode == "open" else X.close.iloc[e]; p1 = X.close.iloc[xi]
    nights = (ix[xi] - ix[e]).days if mode == "open" else (ix[xi] - ix[e]).days
    return ix[e], ix[xi], p1 / p0 - 1 - (rt + fund * max(nights, 1)) / 1e4

def all_days(X, mode, rt, fund, h):
    ix = X.index; n = len(ix); e = np.arange(0, n - h - 1)
    xi = e + h - 1 if mode == "open" else e + h
    ok = (ix[xi] - ix[e]).days <= 3 * h + 4; e, xi = e[ok], xi[ok]
    p0 = (X.open if mode == "open" else X.close).values[e]; p1 = X.close.values[xi]
    nights = np.maximum((ix[xi] - ix[e]).days.values, 1)
    return pd.Series(p1 / p0 - 1 - (rt + fund * nights) / 1e4, index=ix[e])

def stats(r, dates, base, bday, rng):
    n = len(r)
    if n == 0: return None
    r = np.asarray(r); d = pd.DatetimeIndex(dates); o = np.argsort(d.values); r, d = r[o], d[o]
    half = n // 2; srt = np.sort(r)
    t = r.mean() / (r.std(ddof=1) / np.sqrt(n)) if n > 2 and r.std() > 0 else np.nan
    draws = rng.choice(base.values, size=(10000, n)).mean(axis=1)
    return dict(n=n, mean=r.mean() * 100, med=np.median(r) * 100, win=(r > 0).mean() * 100, t=t, h1=r[:half].mean() * 100, h2=r[half:].mean() * 100,
                ex2=(srt[:-2].mean() * 100 if n > 2 else np.nan), worst=r.min() * 100, base=base.mean() * 100, pct=(draws < r.mean()).mean() * 100)

def main():
    rng = np.random.default_rng(1); trg = triggers(); X = {k: load(v[0]) for k, v in INST.items()}; vix = load("VIX").close
    spx_hi = X["SPX"].close.rolling(250, min_periods=120).max()
    print("EVENT COUNTS:", {k: len(v) for k, v in trg.items()})
    for v, T in trg.items():
        print(f"\n=== TRIGGER {v}: events (D = USDJPY bar date; SPX/NDX/N225 entry-to-close returns, gross, hold 1/5/20) ===")
        rows = []
        for _, r in T.iterrows():
            D = r.D; vx = vix.reindex([D], method="ffill").iloc[0] if D >= vix.index[0] else np.nan
            ddn = X["SPX"].close.reindex([D], method="ffill").iloc[0] / spx_hi.reindex([D], method="ffill").iloc[0] - 1
            s = []
            for k in ("SPX", "NDX", "N225"):
                _, mode, rt, fd = INST[k]
                for h in HOLDS:
                    q = trade(X[k], mode, 0, 0, D, h); s.append(np.nan if q is None else q[2] * 100)
            rows.append((D.date(), r.ch5 * 100, r.ch1 * 100, vx, ddn * 100, *s))
        cols = ["D", "ch5%", "ch1%", "VIX", "SPXdd%"] + [f"{k}{h}" for k in ("SPX", "NDX", "N225") for h in HOLDS]
        E = pd.DataFrame(rows, columns=cols); E.to_csv(f"{OUT}/yen451_events_{v}.csv", index=False)
        with pd.option_context("display.width", 250, "display.max_columns", 30, "display.float_format", lambda x: f"{x:+.1f}"): print(E.to_string(index=False))
    print("\n=== RESULTS: net of costs (mean %, median, win%, t, halves, ex-top-2, worst, baseline mean%, permutation percentile) ===")
    prim = {}
    for v, T in trg.items():
        for k, (f, mode, rt, fd) in INST.items():
            for h in HOLDS:
                res = [trade(X[k], mode, rt, fd, D, h) for D in T.D]; res = [q for q in res if q]
                base = all_days(X[k], mode, rt, fd, h); s = stats([q[2] for q in res], [q[0] for q in res], base, None, rng)
                if s is None: continue
                tag = "PRIMARY " if k in ("SPX", "NDX") and h == 5 else "        "
                print(f"{tag}{v} {k:5s} h{h:2d}: n {s['n']:2d} mean {s['mean']:+6.2f}% med {s['med']:+6.2f} win {s['win']:3.0f}% t {s['t']:+5.2f} | halves {s['h1']:+6.2f}/{s['h2']:+6.2f} | ex-top2 {s['ex2']:+6.2f} worst {s['worst']:+6.1f} | base {s['base']:+5.2f} perm-pct {s['pct']:4.0f}")
                if tag.strip():
                    prim[(v, k)] = s
                    if k == "SPX":
                        pd.DataFrame({"t0": [q[0] for q in res], "t1": [q[1] for q in res], "bp": [q[2] * 1e4 for q in res]}).to_csv(f"{OUT}/yen451_trades_SPX_{v}_h5.csv", index=False)
    print("\n=== VERDICT PER PRIMARY CELL ===")
    for (v, k), s in prim.items():
        m1 = s["n"] >= 12 and s["mean"] > 0 and s["h1"] > 0 and s["h2"] > 0 and s["ex2"] > 0; m2 = s["pct"] >= 95 and s["t"] >= 2
        verdict = "M1 MET -> paper tracking/demo candidate" if m1 else ("in testing (mean>0, M1 not met)" if s["mean"] > 0 else "CLOSED for this cell (mean<=0)")
        print(f"  {v} {k} h5: n {s['n']} mean {s['mean']:+.2f}%  M1 {'MET' if m1 else 'not met'}  M2 {'MET' if m2 else 'not met'}  -> {verdict}")
    # exploratory: bear-market vs not
    print("\n=== EXPLORATORY (not in verdict): SPX 5-bar net, trigger A and B, split by SPX >15% below its 250d high at D ===")
    for v, T in trg.items():
        for lab, cond in (("bear (>15% below high)", lambda d: d < -0.15), ("not bear", lambda d: d >= -0.15)):
            rr = []
            for D in T.D:
                ddn = X["SPX"].close.reindex([D], method="ffill").iloc[0] / spx_hi.reindex([D], method="ffill").iloc[0] - 1
                if np.isnan(ddn) or not cond(ddn): continue
                q = trade(X["SPX"], "open", 4, 1.9, D, 5)
                if q: rr.append(q[2] * 100)
            if rr: print(f"  {v} {lab:24s}: n {len(rr):2d} mean {np.mean(rr):+6.2f}% win {np.mean(np.array(rr) > 0) * 100:3.0f}% worst {min(rr):+6.1f}")
    # named events
    print("\n=== NAMED EVENTS (doc 450): did a trigger fire inside the window? (and the most negative USDJPY 5-day change in it) ===")
    u = load("USDJPY").close; c5 = u / u.shift(5) - 1; c1 = u / u.shift(1) - 1
    for nm, a, b in [("Aug 2007", "2007-08-06", "2007-08-20"), ("Oct 2008", "2008-10-01", "2008-10-31"), ("Mar 2011", "2011-03-09", "2011-03-20"), ("Aug 2015", "2015-08-17", "2015-08-28"),
                     ("Jan 2016", "2016-01-04", "2016-01-20"), ("Mar 2020", "2020-03-02", "2020-03-20"), ("Aug 2024", "2024-07-29", "2024-08-08"), ("Apr 2025", "2025-04-01", "2025-04-15")]:
        fa = [d.date() for d in trg["A"].D if pd.Timestamp(a) <= d <= pd.Timestamp(b)]; fb = [d.date() for d in trg["B"].D if pd.Timestamp(a) <= d <= pd.Timestamp(b)]
        print(f"  {nm}: A fired {fa or 'no'}; B fired {fb or 'no'}; min 5d {c5[a:b].min() * 100:+.1f}%, min 1d {c1[a:b].min() * 100:+.1f}%")
    # dip books
    print("\n=== EXPLORATORY: dip-book trades (RSI4 family, 16 indices) entered within 7 calendar days after an A event, vs all their trades ===")
    dp = pd.read_csv(f"{OUT}/dip_books_improve_trades.csv.gz"); dp["t"] = pd.to_datetime(dp.t)
    for book in ("RSI4", "RSI4_ANY"):
        g = dp[dp.book == book]; hit = np.zeros(len(g), bool)
        for D in trg["A"].D: hit |= ((g.t > D) & (g.t <= D + pd.Timedelta(days=7))).values
        for lab, m in (("all 16", np.ones(len(g), bool)), ("S&P+Nasdaq", g.mkt.isin(["SPX", "NDX"]).values)):
            a = g[hit & m].r; b = g[m].r
            print(f"  {book:9s} {lab:11s}: after-event n {len(a):3d} mean {a.mean() * 1e4 if len(a) else np.nan:+7.1f}bp win {(a > 0).mean() * 100 if len(a) else np.nan:3.0f}% | all trades n {len(b)} mean {b.mean() * 1e4:+6.1f}bp")

if __name__ == "__main__": main()
