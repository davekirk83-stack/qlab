"""Doc 359 - why 2025 was weak for the coil book (gates off, doc 358): his logger method on the book's own trades. DK 6 Dec 16:47: "Continue this work".
Every trade of the gates-off book 2024-Nov 2026 (runs/research/coil_his_panel_G0_2024_26.csv) is tagged with readings known at the signal bar's close.
VARIABLES, FIXED NOW (no others will be looked at in this run):
  session (evening 18:05-24:00 NY / overnight 00:00-09:30 / cash 09:30-16:00); side; trend gate pass; range-expansion gate pass;
  ATR in points (<20 / 20-35 / >35) - the stop is a fixed 50 points, so this is "how big is the stop relative to the market";
  expansion ratio (<1.6 / 1.6-2.2 / >2.2); contraction (<2.5 / 2.5-3.25 / >3.25); trade number in the trading day (1 / 2 / 3 / 4-5);
  with or against the last 24 hours (sign of close minus close 288 bars earlier); weekday.
DISCOVERY = 2024 and 2025 separately. CONFIRMATION = Dec 2025-Nov 2026, not split by any variable until the choice is made.
SELECTION RULE, FIXED NOW: a bucket is BAD if its average gross points a trade is below zero in BOTH 2024 and 2025 with at least 60 trades in each.
  If there are bad buckets, the filter drops the single bad bucket with the largest combined loss (one variable only - one change per test).
CONFIRMATION RULE: the filter is kept only if, in Dec 2025-Nov 2026, the dropped bucket's average is below the average of the rest AND the book re-run
  with the filter (real one-position book, so freed slots are refilled) makes more after IG cost than without it over that period.
  If nothing is bad in both years, the conclusion is that 2025 was the year, not a fixable fault, and nothing changes. Money first."""
import sys, glob, numpy as np, pandas as pd
sys.path.insert(0, "src/research"); import coil_ignition_his_panel as HP
CE = HP.CE; TZ = CE.TZ
def tag(F, c):
    ny = F.index.tz_convert(TZ); m = np.asarray(ny.hour * 60 + ny.minute); G = pd.DataFrame(index=F.index)
    G["session"] = np.where(m >= 1080, "evening", np.where(m < 570, "overnight", "cash")); G["side"] = np.where(F.core > 0, "long", "short")
    G["trend"] = np.where(F.pHTF, "pass", "fail"); G["rexp"] = np.where(F.pR, "pass", "fail")
    G["atr"] = pd.cut(F.atr, [0, 20, 35, 1e9], labels=["<20", "20-35", ">35"]).astype(str); G["expa"] = pd.cut(F.expa, [0, 1.6, 2.2, 1e9], labels=["<1.6", "1.6-2.2", ">2.2"]).astype(str)
    G["contract"] = pd.cut(F.contract, [0, 2.5, 3.25, 1e9], labels=["<2.5", "2.5-3.25", ">3.25"]).astype(str)
    d24 = (c - c.shift(288)).values; G["day24h"] = np.where(np.sign(d24) == np.sign(F.core.values), "with", "against"); G["weekday"] = ny.day_name().str[:3]
    return G
if __name__ == "__main__":
    fs = sorted(set(glob.glob("data_dukas/USATECHIDXUSD_*1m.csv.gz")) | set(glob.glob("data_dukas/USATECHIDXUSD_1m.csv.gz")))
    m1 = pd.concat([pd.read_csv(f, usecols=["ts", "open", "high", "low", "close"], parse_dates=["ts"]) for f in fs]).drop_duplicates("ts").set_index("ts").sort_index(); m1.index = pd.to_datetime(m1.index, utc=True)
    hist = pd.concat([pd.read_csv(f, index_col=0, parse_dates=True) for f in sorted(glob.glob("data_nq_cache/nq_5m_20*.csv.gz"))]); hist.index = pd.to_datetime(hist.index, utc=True); hist = hist[~hist.index.duplicated()].sort_index()
    near = pd.read_csv("data_nq_cache/nq_5m.csv", index_col=0, parse_dates=True); near.index = pd.to_datetime(near.index, utc=True)
    full = pd.concat([hist[(hist.index >= "2023-12-15") & (hist.index < near.index[0])], near[near.index <= "2026-11-20 22:00"]]); full = full[~full.index.duplicated()].sort_index()
    F = CE.features(full, -1.0); G = tag(F, full.close.astype(float))
    def book(mask_extra=None):
        K = F[F.core != 0]; keep = np.ones(len(K), bool) if mask_extra is None else mask_extra.reindex(K.index).values
        s = np.zeros(len(F), int); s[F.index.get_indexer(K.index[keep])] = K.core[keep].values; T = CE.simulate(F, s, m1); T = T[T.t >= "2024-01-01"].copy()
        T["sig"] = (T.t.dt.floor("5min") - pd.Timedelta(minutes=5)); pos = F.index.get_indexer(T.sig, method="pad"); T["sig"] = F.index[pos]
        T["day"] = (T.t.dt.tz_convert(TZ) + pd.Timedelta(hours=6)).dt.date; T["nth"] = T.groupby("day").cumcount() + 1; T["nth"] = np.where(T.nth >= 4, "4-5", T.nth.astype(str)); T["ig"] = T.pts - np.where(T.cash, 1.2, 2.2)
        return T.rename(columns={"side": "sd"}).join(G, on="sig")   # code fix only: column name clash; no rule changed
    T = book(); VARS = ["session", "side", "trend", "rexp", "atr", "expa", "contract", "nth", "day24h", "weekday"]
    Y = {"2024": T[T.t < "2025-01-01"], "2025": T[(T.t >= "2025-01-01") & (T.t < "2025-12-01")]}; C = T[T.t >= "2025-12-01"]
    bad = []
    for v in VARS:
        print(f"\n{v}:")
        for b in sorted(T[v].dropna().unique()):
            a = [(len(y[y[v] == b]), y[y[v] == b].pts.mean(), y[y[v] == b].pts.sum()) for y in Y.values()]
            flag = all(n >= 60 and mu < 0 for n, mu, _ in a); print(f"   {b:10s} 2024: n {a[0][0]:4d} {a[0][1]:+6.2f}/trade ({a[0][2]:+6.0f}) | 2025: n {a[1][0]:4d} {a[1][1]:+6.2f}/trade ({a[1][2]:+6.0f}) {'<-- BAD in both' if flag else ''}")
            if flag: bad.append((a[0][2] + a[1][2], v, b))
    if not bad: print("\nNO bucket lost in both years. By the rule fixed beforehand: 2025 was the year, nothing changes.")
    else:
        bad.sort(); loss, v, b = bad[0]; print(f"\nbad buckets: {[(x[1], x[2], round(x[0])) for x in bad]}\nFILTER by the rule: drop {v} = {b} (combined gross {loss:+.0f} in 2024-25)")
        inb = C[C[v] == b]; rest = C[C[v] != b]; print(f"CONFIRMATION Dec 2025-Nov 2026: dropped bucket n {len(inb)} {inb.pts.mean():+.2f}/trade ({inb.pts.sum():+.0f}) | rest n {len(rest)} {rest.pts.mean():+.2f}/trade")
        if v == "nth": print("  (trade-number filter = a lower daily cap; re-run by cap)"); 
        K = F[F.core != 0]; keep = pd.Series(G.loc[K.index, v].values != b, index=K.index) if v != "nth" else None
        if keep is not None:
            T2 = book(keep)
            for nm, a, z in (("2024", "2024-01-01", "2025-01-01"), ("Jan-Nov 2025", "2025-01-01", "2025-12-01"), ("Dec 2025-Nov 2026 (confirmation)", "2025-12-01", "2027-01-01")):
                m0 = (T.t >= a) & (T.t < z); m2 = (T2.t >= a) & (T2.t < z); print(f"   {nm:34s} unfiltered n {int(m0.sum()):4d} after IG {T.ig[m0].sum():+7.0f} | filtered n {int(m2.sum()):4d} after IG {T2.ig[m2].sum():+7.0f}")
            eq = T2.ig.cumsum(); print(f"   filtered book total after IG {T2.ig.sum():+.0f}, worst stretch {(eq - eq.cummax()).min():.0f} (unfiltered {T.ig.sum():+.0f})"); T2.to_csv("runs/research/coil_2025_logger_filtered.csv", index=False)
