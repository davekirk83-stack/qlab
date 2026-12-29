"""Doc 517 - MAP (no rule): the range ladder and the EMA cross book, each trade tagged with what the structure scanner said at the time.
DK 29 Dec 13:22 Barbados: "I feel like your understanding of technical trading elements has improved in the last 24 hours. I wonder if this will help any
of our others." Both books have been run blind to whether the market was in an established range. The scanner (v2, 4-hour bars) now says so.
TRADES: the books' own long-history simulations, unchanged, after costs: range ladder BASE (src/research/ladder_improve2.py; 5 markets, long and short,
2020-26; result in % of the ladder's budget) and EMA cross BASE (src/research/emac_long_history.py; 4 indices; result in ATR).
TAG at each trade's start, from the last COMPLETED 4-hour bar (nothing later): is a range live; where price is in it (0 = bottom, 1 = top; for shorts the
mirror, so 'own edge' = bottom for a long, top for a short); range width in ATR; daily trend (EMA50 v EMA200, prior day) with or against the trade;
if no range is live, how long since the last one broke and whether it broke the trade's way.
QUESTION: does the ladder pay inside ranges and lose outside; does EMA cross pay outside ranges / just after a break and lose inside? No rule is chosen here."""
import sys, numpy as np, pandas as pd, warnings; warnings.filterwarnings("ignore")
sys.path.insert(0, "src"); sys.path.insert(0, "src/research"); import structure_scanner as S, ladder_improve2 as LI, ladder_improve as L1, emac_long_history as EM
def state(d):
    d4 = d.resample("4h").agg({"open": "first", "high": "max", "low": "min", "close": "last"}).dropna(); d4["vol"] = 1.0; cl, cur, X = S.walk(d4); n = len(d4); RH = np.full(n, np.nan); RL = np.full(n, np.nan); brk = np.zeros(n); since = np.full(n, np.nan)
    for r in cl + ([cur] if cur else []):
        e = r.get("end", n - 1); RH[r["det"]:e + (0 if "end" in r else 1)] = r["RH"]; RL[r["det"]:e + (0 if "end" in r else 1)] = r["RL"]
        if "end" in r: brk[e] = r["exit"]
    lastdir = 0; lasti = -1; ld = np.zeros(n)
    for i in range(n):
        if brk[i] != 0: lastdir, lasti = brk[i], i
        ld[i] = lastdir; since[i] = (i - lasti) / 6 if lasti >= 0 else np.nan
    dd = d.resample("1D").agg({"close": "last"}).dropna().close; up = (dd.ewm(span=50, adjust=False).mean() > dd.ewm(span=200, adjust=False).mean()).shift(1)
    return pd.DataFrame(dict(RH=RH, RL=RL, C=X["C"], A=X["A"], ld=ld, since=since), index=d4.index + pd.Timedelta(hours=4)), up          # index = time the bar is complete
def tag(T, st, up, rcol):
    ti = pd.DatetimeIndex(T.t); ix = st.index.searchsorted(ti, side="right") - 1; s = st.iloc[np.clip(ix, 0, None)]; ux = up.index.searchsorted(ti.normalize(), side="right") - 1; u = up.iloc[np.clip(ux, 0, None)].fillna(False).values.astype(bool)
    w = (s.RH - s.RL).values; pos = (s.C.values - s.RL.values) / w; sd = T.side.values; T["live"] = np.isfinite(w); T["pos"] = np.where(sd > 0, pos, 1 - pos); T["wid"] = w / s.A.values; T["trend"] = np.where(sd > 0, u, ~u)
    T["since"] = s.since.values; T["brk"] = s.ld.values * sd; return T
def rep(T, rcol, unit, mult=1.0):
    P1 = T.t < "2023-01-01"
    def ln(g): return f"{len(g):5d} trades | {g[rcol].mean() * mult:+.3f}{unit} each | total {g[rcol].sum() * mult:+8.1f}{unit} | won {(g[rcol] > 0).mean():4.0%} | 2020-22 {g[P1[g.index]][rcol].mean() * mult:+.3f} | 2023-26 {g[~P1[g.index]][rcol].mean() * mult:+.3f} | by market " + " ".join(f"{k} {x * mult:+.0f}" for k, x in g.groupby('mkt')[rcol].sum().items()) if len(g) >= 20 else f"{len(g):5d} (too few)"
    I = T[T.live]; O = T[~T.live]
    for lab, g in (("ALL", T), ("RANGE LIVE", I), ("  own edge (outer fifth, or beyond it)", I[I.pos < 0.2]), ("     of which beyond the edge", I[I.pos < 0]), ("  own half, not the edge (0.2-0.5)", I[(I.pos >= 0.2) & (I.pos < 0.5)]), ("  far half (0.5-0.8)", I[(I.pos >= 0.5) & (I.pos < 0.8)]), ("  far edge (over 0.8)", I[I.pos >= 0.8]),
                   ("  range live, with the daily trend", I[I.trend]), ("  range live, against the daily trend", I[~I.trend]), ("  narrow range (under 6 ATR)", I[I.wid < 6]), ("  wide range (6 ATR and over)", I[I.wid >= 6]),
                   ("  own edge + with the daily trend", I[(I.pos < 0.2) & I.trend]), ("  own edge + against the daily trend", I[(I.pos < 0.2) & ~I.trend]),
                   ("NO RANGE LIVE", O), ("  last range broke the trade's way, under 5 days ago", O[(O.brk > 0) & (O.since < 5)]), ("  broke the trade's way, 5-20 days ago", O[(O.brk > 0) & (O.since >= 5) & (O.since < 20)]), ("  broke the trade's way, over 20 days ago", O[(O.brk > 0) & (O.since >= 20)]),
                   ("  last range broke AGAINST the trade, under 5 days ago", O[(O.brk < 0) & (O.since < 5)]), ("  broke against, 5-20 days ago", O[(O.brk < 0) & (O.since >= 5) & (O.since < 20)]), ("  broke against, over 20 days ago", O[(O.brk < 0) & (O.since >= 20)]),
                   ("  no range, with the daily trend", O[O.trend]), ("  no range, against the daily trend", O[~O.trend])):
        print(f"  {lab:54s} {ln(g)}")
if __name__ == "__main__":
    rows = []; ST = {}
    for k, (sym, sp) in L1.MK.items():
        d = L1.load(sym); ST[k] = state(d); K = 2 * d.high.max(); m = pd.DataFrame({"open": K - d.open, "high": K - d.low, "low": K - d.high, "close": K - d.close}, index=d.index)
        for side, x in ((1, d), (-1, m)):
            T = pd.DataFrame([(k, side, t, r, why) for t, r, why in LI.sim(x, sp)], columns=["mkt", "side", "t", "r", "why"]); T["t"] = pd.to_datetime(T.t, utc=True); rows.append(tag(T, *ST[k], "r"))
        print(k, "ladder done", flush=True)
    LAD = pd.concat(rows, ignore_index=True); LAD.to_csv("runs/research/maps/ladder_by_structure.csv", index=False); print(f"\nRANGE LADDER (BASE), {len(LAD)} ladders, result in % of the ladder's budget, after costs. Share of ladders opened with a range live: {LAD.live.mean():.0%}"); rep(LAD, "r", "%", 100)
    print("  by exit, range live: " + str((100 * LAD[LAD.live].groupby("why").r.agg(["size", "mean"])).round(3).to_dict("index")) + "\n  by exit, no range:   " + str((100 * LAD[~LAD.live].groupby("why").r.agg(["size", "mean"])).round(3).to_dict("index")))
    rows = []
    for k, (sym, cost) in EM.MK.items():
        d = EM.load(sym); st, up = ST[k] if k in ST else state(d); T = EM.run(d, cost, k); T["t"] = pd.to_datetime(T.t, utc=True); rows.append(tag(T, st, up, "R"))
    E = pd.concat(rows, ignore_index=True); E.to_csv("runs/research/maps/emac_by_structure.csv", index=False); print(f"\nEMA CROSS (BASE), {len(E)} trades, result in ATR, after costs. Share opened with a range live: {E.live.mean():.0%}"); rep(E, "R", " ATR")
