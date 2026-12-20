"""Doc 391 - EMA contraction ("EMA cross") book on the long history, and five fixed improvements. DK 20 Dec 05:12 (Barbados): "I feel like you could
definitely improve EMA cross and range ladder if you tried".
WHY: the book's only test (doc 251) was ONE year, Nov 2025-Nov 2026, on the IG cache, spread only. The demo has taken 2 trades. We hold Dukascopy
1-minute data for all four of its markets from Jan 2020. So first: does the rule make money on the five years and ten months it was NOT built on?
FIXED BEFORE THE RUN (this file committed first).
RULE = the demo engine (src/ig_emac_engine.py): 1-hour bars; EMAs 20/50/100/200; squeeze = (highest - lowest EMA) / ATR14 in the bottom 20% of the last
500 hours (min 200) at any of the last 6 bars; signal when the hour closes out of the bunch (above the highest EMA having been at or below it the hour
before, or the mirror) in the direction of the 200-EMA's 10-hour change. Entry at the NEXT hour's open (the engine sends a market order once the bar
completes). Stop 1.5 ATR, target 3 ATR from the signal close's ATR, both resting; if one hour touches both, the stop is taken. Time exit at the close
of the 48th hour. One position per market.
COSTS: IG spread per round trip NQ 2.2, US500 0.7, WALLST 4.0, DAX 3.0 points (the wider out-of-hours figures of doc 361, charged on every trade),
plus overnight financing for each 22:00 UTC crossed (three on a Friday): longs 1.9bp of price a night, shorts 0.5bp.
PERIODS: UNSEEN-1 2020-2022; UNSEEN-2 2023-Oct 2025; BUILT-ON Nov 2025-Nov 2026 (shown, not counted). Results in ATR per trade and in points.
VARIANTS, each a single change:  BASE as above;  T2 target 2 ATR;  T4 target 4 ATR;  NOEXT skip a signal whose close is more than 1 ATR beyond the edge
of the bunch (a late entry);  FRESH the squeeze must still be on at the bar before the signal (not merely within the last 6);  CASH entries only when the
signal hour starts 13:00-20:00 UTC (US markets) or 07:00-16:00 UTC (DAX).
The ONE variant with the most pooled ATR after cost on UNSEEN-1 is the candidate (BASE counts as a variant).
PASS (the candidate becomes the demo book's rule; nothing live): pooled after-cost result positive in UNSEEN-1 AND UNSEEN-2, AND positive over the
whole unseen period in at least 3 of the 4 markets. Money first. Not final until independently rebuilt."""
import glob, numpy as np, pandas as pd
MK = {"NQ": ("USATECHIDXUSD", 2.2), "US500": ("USA500IDXUSD", 0.7), "WALLST": ("USA30IDXUSD", 4.0), "DAX": ("DEUIDXEUR", 3.0)}
def load(sym):
    fs = sorted(set(glob.glob(f"data_dukas/{sym}_*1m.csv.gz") + glob.glob(f"data_dukas/{sym}_1m.csv.gz")))
    m = pd.concat([pd.read_csv(f, usecols=["ts", "open", "high", "low", "close"], parse_dates=["ts"]) for f in fs]).drop_duplicates("ts").set_index("ts").sort_index()
    m.index = pd.to_datetime(m.index, utc=True); return m.resample("1h", label="left", closed="left").agg({"open": "first", "high": "max", "low": "min", "close": "last"}).dropna()
def run(d, cost, mkt, tgt=3.0, noext=False, fresh=False, cash=False):
    c = d.close; E = pd.concat([c.ewm(span=s, adjust=False).mean() for s in (20, 50, 100, 200)], axis=1)
    tr = np.maximum(d.high - d.low, np.maximum((d.high - c.shift()).abs(), (d.low - c.shift()).abs())); A = tr.rolling(14).mean()
    sp = (E.max(axis=1) - E.min(axis=1)) / A; tight = sp < sp.rolling(500, min_periods=200).quantile(0.2); was = tight.rolling(6).max().fillna(0).astype(bool)
    if fresh: was = tight.shift(1).fillna(False).astype(bool)
    slope = E.iloc[:, 3].diff(10); hi, lo = E.max(axis=1), E.min(axis=1)
    up = was & (c > hi) & (c.shift() <= hi.shift()) & (slope > 0); dn = was & (c < lo) & (c.shift() >= lo.shift()) & (slope < 0)
    if noext: up &= (c - hi) <= A; dn &= (lo - c) <= A
    if cash:
        h = d.index.hour; ok = ((h >= 7) & (h < 16)) if mkt == "DAX" else ((h >= 13) & (h < 20)); up &= ok; dn &= ok
    O, H, L, C, a = d.open.values, d.high.values, d.low.values, c.values, A.values; idx = d.index; out = []; nxt = 0
    for i in np.where((up | dn).values)[0]:
        if i < nxt or i < 220 or i + 50 >= len(C) or not np.isfinite(a[i]) or a[i] <= 0: continue
        s = 1 if up.iloc[i] else -1; e = O[i + 1]; st = e - s * 1.5 * a[i]; tg = e + s * tgt * a[i]; x = None
        for j in range(i + 1, i + 49):
            if (s > 0 and L[j] <= st) or (s < 0 and H[j] >= st): x = (min(st, O[j]) if s > 0 else max(st, O[j])); break
            if (s > 0 and H[j] >= tg) or (s < 0 and L[j] <= tg): x = tg; break
        if x is None: j = i + 48; x = C[j]
        days = pd.date_range(idx[i + 1].normalize(), idx[j].normalize(), freq="D"); nights = sum((3 if dd.dayofweek == 4 else 1) for dd in days if idx[i + 1] < dd + pd.Timedelta(hours=22) <= idx[j] and dd.dayofweek < 5)
        fin = nights * e * (0.00019 if s > 0 else 0.00005); pts = s * (x - e) - cost - fin
        out.append(dict(t=idx[i + 1], mkt=mkt, side=s, pts=pts, R=pts / a[i], gross=s * (x - e), fin=fin)); nxt = j
    return pd.DataFrame(out)
PER = {"UNSEEN-1 2020-22": ("2020-01-01", "2023-01-01"), "UNSEEN-2 2023-Oct25": ("2023-01-01", "2025-11-01"), "BUILT-ON Nov25-Nov26": ("2025-11-01", "2027-01-01")}
VAR = {"BASE": {}, "T2": dict(tgt=2.0), "T4": dict(tgt=4.0), "NOEXT": dict(noext=True), "FRESH": dict(fresh=True), "CASH": dict(cash=True)}
if __name__ == "__main__":
    D = {k: load(v[0]) for k, v in MK.items()}; R = {}
    for k, d in D.items(): print(f"{k}: 1h bars {d.index[0].date()} to {d.index[-1].date()}, n {len(d)}")
    for v, kw in VAR.items():
        T = pd.concat([run(D[k], MK[k][1], k, **kw) for k in MK]).sort_values("t"); R[v] = T; T.to_csv(f"runs/research/emac_long_{v}.csv", index=False); line = f"{v:6s}"
        for pn, (a, b) in PER.items():
            x = T[(T.t >= a) & (T.t < b)]; line += f" | {pn}: n {len(x):3d} {x.R.mean():+.3f} ATR/trade, sum {x.R.sum():+6.1f}, won {(x.R > 0).mean():.0%}"
        u = T[T.t < "2025-11-01"]; line += " | unseen by market " + ", ".join(f"{k} {u[u.mkt == k].R.sum():+.1f} (n{(u.mkt == k).sum()})" for k in MK) + " | by year " + str(u.R.groupby(u.t.dt.year).sum().round(1).to_dict())
        print(line)
    key = lambda v: R[v][(R[v].t >= "2020-01-01") & (R[v].t < "2023-01-01")].R.sum(); cand = max(VAR, key=key); T = R[cand]; u = T[T.t < "2025-11-01"]
    u1 = T[T.t < "2023-01-01"].R.sum(); u2 = T[(T.t >= "2023-01-01") & (T.t < "2025-11-01")].R.sum(); mk = sum(u[u.mkt == k].R.sum() > 0 for k in MK)
    b = R["BASE"]; bu = b[b.t < "2025-11-01"]
    print(f"\nBASE on the unseen years: n {len(bu)}, {bu.R.mean():+.3f} ATR a trade, sum {bu.R.sum():+.1f}; gross before spread and financing {(bu.gross / (bu.pts + 0) * 0).sum() + (bu.gross.sum()):+.0f} pts across markets; financing {bu.fin.sum():.0f} pts")
    print(f"CANDIDATE (most ATR on UNSEEN-1): {cand}: UNSEEN-1 {u1:+.1f}, UNSEEN-2 {u2:+.1f}, markets positive {mk}/4\nPASS: {u1 > 0 and u2 > 0 and mk >= 3}")
