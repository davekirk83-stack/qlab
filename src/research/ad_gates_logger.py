"""Doc 352 - which of AuclairsDad's gates separates his trades from the ones our copy takes and he skips. DK 5 Dec 08:48: "Good. We can do this!"

METHOD = his own logger ("a filter that only ever sees the trades it let through can never be evaluated"): every price-only ignition bar
(doc 351: true range >= 1.3 x ATR14(prev), close in the top/bottom 20%) is logged with each gate's pass/fail and the outcome it WOULD have had
under his exit (stop 50, trail arms +30, trails 10; scaled to price / 30,800; 1-minute path), each setup judged on its own (no position overlap rule).
GATES (his names; settings from his CoilIgnition source or his posts; none tuned here):
  coil     : range of the 20 bars before the signal bar <= 4.0 x ATR                  (his "compression armed"; CoilIgnition default)
  brk      : signal bar closes beyond the high/low of those 20 bars                    (CoilIgnition core)
  htf      : close above EMA36 and EMA72 and EMA36 > EMA72 for longs, mirror shorts    (CoilIgnition filter 1, shipped ON)
  rexp     : bar range >= 1.3 x mean true range of the 20 bars                         (CoilIgnition filter 2, shipped ON)
  htf_slow : 5-minute close above the EMA of the last 288 bars (one day) for longs     (his "HTF Trend" line; a slower reading)
  evening  : entry 18:05-24:00 New York                                                (seen in doc 351 runs, so it needs confirming, not assuming)
  flow     : ask/bid volume >= 1.5 on the bar's side (his stated threshold)            (true-flow window only)
SPLIT, FIXED NOW. Discovery = 2020-2023. Confirmation = 2024-Nov 2025 and Apr-Nov 2026, not looked at by gate until the choice is made.
SELECTION RULE, FIXED NOW. A gate is adopted if, in discovery, setups that pass it beat setups that fail it by at least 1.0 point a setup in BOTH
  halves (2020-21 and 2022-23). The book = price-only entry + every adopted gate. No other combination is tried.
CONFIRMATION. The book is then run as a real one-position book (doc 351 run 2 rules: 8 a day, 3-bar cooloff, -200 day stop) on 2024-Nov 2025 and
  Apr-Nov 2026. PASS = money after IG cost (1.2 cash hours / 2.2 outside) in both periods. Also reported: how many of his five located fills it keeps,
  and its points on his 15 posted days. Money first. Not final until an independent checker has rebuilt it."""
import glob, sys, numpy as np, pandas as pd
sys.path.insert(0, "src/research"); import ad_flow_ignition_v2 as V
TZ = V.TZ; P = V.P
def feats(d):
    o, h, l, c = (d[k].values.astype(float) for k in ("open", "high", "low", "close")); S = pd.Series; pc = np.r_[c[0], c[:-1]]
    tr = np.maximum(h - l, np.maximum(abs(h - pc), abs(l - pc))); atr = S(tr).ewm(alpha=1 / 14, adjust=False).mean().values; pa = np.r_[np.nan, atr[:-1]]
    sg = V.sigs(d, False); hh = S(h).rolling(20).max().shift(1).values; ll = S(l).rolling(20).min().shift(1).values
    e36 = S(c).ewm(span=36, adjust=False).mean().values; e72 = S(c).ewm(span=72, adjust=False).mean().values; e288 = S(c).ewm(span=288, adjust=False).mean().values
    ny = d.index.tz_convert(TZ); mn = np.asarray(ny.hour * 60 + ny.minute)
    G = pd.DataFrame(index=d.index); G["sg"] = sg
    G["coil"] = (hh - ll) / pa <= 4.0; G["brk"] = np.where(sg > 0, c > hh, c < ll)
    G["htf"] = np.where(sg > 0, (c > e36) & (c > e72) & (e36 > e72), (c < e36) & (c < e72) & (e36 < e72))
    G["rexp"] = (h - l) >= 1.3 * S(tr).rolling(20).mean().shift(1).values
    G["htf_slow"] = np.where(sg > 0, c > e288, c < e288); G["evening"] = (mn >= 1080) | (mn < 5) if False else (mn >= 1080)
    if "buy" in d: b, s = d.buy.values.astype(float), d.sell.values.astype(float); G["flow"] = np.where(sg > 0, b >= 1.5 * np.maximum(s, 1), s >= 1.5 * np.maximum(b, 1))
    return G
def outcomes(d, sg, m1):
    """each setup on its own under his exit; returns pts aligned to d (nan where no setup / no path)."""
    ti = m1.index.values.astype("datetime64[ns]").astype("int64"); O, H, L = (m1[k].values for k in ("open", "high", "low")); nym = m1.index.tz_convert(TZ); mm = np.asarray(nym.hour * 60 + nym.minute)
    ny = d.index.tz_convert(TZ); mins = np.asarray(ny.hour * 60 + ny.minute); dow = np.asarray(ny.dayofweek)
    closed = ((mins >= 950) & (mins < 1085)) | (dow == 5) | ((dow == 6) & (mins < 1085)) | ((dow == 4) & (mins >= 950)); bt = d.index.values.astype("datetime64[ns]").astype("int64"); FIVE = 5 * 60 * 10**9
    out = np.full(len(d), np.nan)
    for i in np.where(sg != 0)[0]:
        if closed[i]: continue
        sd = int(sg[i]); k = np.searchsorted(ti, bt[i] + FIVE)
        if k >= len(ti) or ti[k] - (bt[i] + FIVE) > 10 * 60 * 10**9: continue
        e = O[k]; f = e / V.REF; stop = e - sd * P["stop"] * f; best = e; j = k; x = None
        while j < len(ti):
            if j > k and (955 <= mm[j] < 1085 or ti[j] - ti[j - 1] > 90 * 60 * 10**9): x = O[j]; break
            if sd == 1:
                if L[j] <= stop: x = min(O[j], stop); break
                if H[j] > best:
                    best = H[j]
                    if best - e >= P["act"] * f: stop = max(stop, best - P["off"] * f)
            else:
                if H[j] >= stop: x = max(O[j], stop); break
                if L[j] < best:
                    best = L[j]
                    if e - best >= P["act"] * f: stop = min(stop, best + P["off"] * f)
            j += 1
        if x is not None: out[i] = (x - e) * sd * (V.REF / e)   # in today's-points (scaled to 30,800) so years compare
    return out
def table(G, lab, gates):
    K = G[G.pts.notna()]; print(f"\n{lab}: {len(K)} setups, {K.pts.mean():+.2f} pts each (scaled to NQ 30,800), {(K.pts > 0).mean():.0%} won")
    for g in gates:
        a, b = K[K[g].astype(bool)], K[~K[g].astype(bool)]; print(f"   {g:9s} pass n {len(a):5d} {a.pts.mean():+6.2f} ({(a.pts > 0).mean():.0%}) | fail n {len(b):5d} {b.pts.mean():+6.2f} ({(b.pts > 0).mean():.0%}) | gap {a.pts.mean() - b.pts.mean():+.2f}")
if __name__ == "__main__":
    fs = sorted(set(glob.glob("data_dukas/USATECHIDXUSD_*1m.csv.gz")) | set(glob.glob("data_dukas/USATECHIDXUSD_1m.csv.gz")))
    m1 = pd.concat([pd.read_csv(f, usecols=["ts", "open", "high", "low", "close"], parse_dates=["ts"]) for f in fs]).drop_duplicates("ts").set_index("ts").sort_index(); m1.index = pd.to_datetime(m1.index, utc=True)
    hist = pd.concat([pd.read_csv(f, index_col=0, parse_dates=True) for f in sorted(glob.glob("data_nq_cache/nq_5m_20*.csv.gz"))]); hist.index = pd.to_datetime(hist.index, utc=True); hist = hist[~hist.index.duplicated()].sort_index(); hist = hist[hist.index < "2025-12-01"].drop(columns=[c for c in ("buy", "sell") if c in hist.columns], errors="ignore")
    t = pd.read_csv("data_nq_cache/nq_true_delta_5m.csv.gz"); t["ts"] = pd.to_datetime(t.ts_recv, utc=True); t = t.set_index("ts")
    GATES = ["coil", "brk", "htf", "rexp", "htf_slow", "evening"]
    Gh = feats(hist); Gh["pts"] = outcomes(hist, Gh.sg.values, m1); D = Gh[Gh.index < "2024-01-01"]
    table(D, "DISCOVERY 2020-23", GATES); h1, h2 = D[D.index < "2022-01-01"], D[D.index >= "2022-01-01"]; table(h1, " half 2020-21", GATES); table(h2, " half 2022-23", GATES)
    adopt = []
    for g in GATES:
        gaps = [x[x[g].astype(bool) & x.pts.notna()].pts.mean() - x[~x[g].astype(bool) & x.pts.notna()].pts.mean() for x in (h1, h2)]
        if min(gaps) >= 1.0: adopt.append(g)
    print("\nADOPTED by the fixed rule:", adopt or "none")
    def book(d, G):
        sg = G.sg.values.copy()
        for g in adopt: sg[~G[g].values.astype(bool)] = 0
        return V.simulate(d, sg, m1, True)
    print("\n== CONFIRMATION ==")
    hc = hist[hist.index >= "2023-12-15"]; Gc = feats(hc); Tc = book(hc, Gc); Tc = Tc[Tc.t >= "2024-01-01"]; V.rep(Tc, "book 2024-Nov 2025"); y = Tc.t.dt.year
    print("   by year after IG:", {int(yy): int((Tc.pts - Tc.ig)[y == yy].sum()) for yy in sorted(y.unique())}); Tb = V.simulate(hc, Gc.sg.values, m1, True); Tb = Tb[Tb.t >= "2024-01-01"]; V.rep(Tb, "  (ungated, same period)")
    Gt = feats(t); Tt = book(t, Gt); V.rep(Tt, "book Apr-Nov 2026"); print("   by month after IG:", (Tt.pts - Tt.ig).groupby(Tt.t.dt.strftime("%Y-%m")).sum().round(0).astype(int).to_dict())
    Gt["pts"] = outcomes(t, Gt.sg.values, m1); table(Gt, "LOGGER on Apr-Nov 2026 (for the record, incl. flow)", GATES + ["flow"])
    print("\nhis five located fills - gate readings on the signal bar:")
    for ts in ("2026-10-13 22:20", "2026-10-14 00:05", "2026-10-14 01:20", "2026-10-01 06:35", "2026-10-01 08:05"):
        r = Gt.loc[pd.Timestamp(ts, tz="UTC")]; kept = all(bool(r[g]) for g in adopt); print(f"   {ts}: " + " ".join(f"{g}={'Y' if bool(r[g]) else 'n'}" for g in GATES + ["flow"]) + f" | kept by book: {'YES' if kept else 'no'}")
    HIS = ["2026-07-31", "2026-08-18", "2026-08-26", "2026-09-21", "2026-09-23", "2026-09-25", "2026-10-05", "2026-10-07", "2026-10-08", "2026-10-12", "2026-10-13", "2026-10-15", "2026-10-16", "2026-10-19", "2026-11-05"]
    by = Tt.groupby("day").pts.sum(); ours = [by.get(pd.Timestamp(k).date(), 0.0) for k in HIS]; print(f"his 15 posted days: ours sum {sum(ours):+.0f} (his +3054), positive on {sum(o > 0 for o in ours)}; our average active day {by.mean():+.1f}")
    Tc.to_csv("runs/research/ad_gates_book_2024_25.csv", index=False); Tt.to_csv("runs/research/ad_gates_book_2026.csv", index=False)
