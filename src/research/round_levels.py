"""Doc 418 (22 Dec 2026): ROUND-NUMBER LEVELS. Written and committed BEFORE the first run.

WHERE THE IDEA COMES FROM: resting orders cluster at round numbers (take-profits AT them, stop-losses just BEYOND them) -- Osler (NY Fed 2000/2003,
proprietary order data, FX). Mechanism: a level where many take-profits sit should reject price (bounce); a level where stops sit just beyond
should, once broken, run (stops fire as market orders). Never tested here (docs 224-263 are crypto liquidation levels only). Retail leveraged
traders (IG's own clients) are exactly the people who put stops at round numbers.

TEST 1 (mechanism, no trading): first-passage race at a level.  For a level L touched from below (mirror from above): after the touch price must
reach L+b (BREAK) or L-b (REJECT) first; random walk = 50% REJECT. Compare ROUND levels with PLACEBO levels on the same market, same b, same
rule: offsets 0.20, 0.35, 0.65, 0.80 of the level spacing (never 0.5 -- the half-level is itself a round-ish number).
  - spacing: EURUSD/GBPUSD/AUDUSD 100 pips, USDJPY 1 yen, XAUUSD $50, US500 100, US Tech 100 500, Wall Street 1000, Germany 40 500.
  - b = K x (mean 1-hour high-low range over the past 120 hours, known before the touch). K in {0.5, 1.0, 2.0}: three settings, all reported, no others.
  - touch event: a 1-min bar whose high (low, for from-above) reaches L, where the previous 60 minutes of bars had every high below L - 0.25 b
    (the market had moved away first) and there was no data gap > 30 min before the bar. Entry assumed AT L (resting limit).
  - race starts at the NEXT bar; a bar that hits both barriers is dropped; events with a data gap > 60 min or no result within 1,440 bars are dropped (counted).
  - one event per level per 24 h. Standard error clustered by calendar day.
TEST 2 (stop run): after price CLOSES beyond L by 0.25 b, does it travel +b further (RUN) before returning to L (FAIL)? round v placebo.
TEST 3 (trade, only if Test 1 or 2 shows the mechanism): fade the touch (limit at L, stop L+b-side, target b the other way) or ride the break
  (stop-entry at L+0.25b), costs = IG spread (below) charged once per round trip, entry at the level with the spread against us.
  IG spreads used (price units, stated typical IG quotes, NOT measured per market): EURUSD 0.6 pip, GBPUSD 0.9, USDJPY 0.7, AUDUSD 0.6,
  gold 0.30, US500 0.4, US Tech 100 1.0, Wall Street 2.0, Germany 40 1.2.

CONFIRMATION (added before it was run): the verdict is on the 11 markets in CONFIRM (FX crosses 2012-26, FTSE, Nikkei, Russell, Brent, WTI), none looked at in Tests 1-2. Direction found on the 9 SEEN markets was OPPOSITE to the hypothesis (round levels are broken more often than placebo, not rejected), so Test 3 is ONLY ride-the-touch: enter in the direction of the touch at L (stop order), target +b, stop -b, spread paid once. Same pass marks, applied to the CONFIRM set, M1 read as: break rate round - placebo > 0, t >= 3.
PASS MARKS (fixed now):
  M1 mechanism: pooled (all markets) round-minus-placebo REJECT rate > 0 with t >= 3.0 (day-clustered), same sign in >= 2/3 of the markets and in BOTH halves
     of 2020-26 (2020-22 / 2023-26). For a stop-run effect the same on RUN.
  T  trade: net of spread positive per trade in both halves, >= 100 trades, positive in >= 65% of calendar years, t >= 2.
  Anything that makes money net but misses t goes to paper tracking, not closed (DK 4 Dec).
EVENT / CALENDAR CHECK (DK 4 Dec): run src/research/event_check_trades.py on any Test-3 trade list that clears M1.
"""
import sys, glob, gzip, numpy as np, pandas as pd

MK = {  # name: (file stem, spacing, spread, scale-divisor applied to the file price for display only)
    "EURUSD": ("EURUSD", 1.0, 0.006), "GBPUSD": ("GBPUSD", 1.0, 0.009), "USDJPY": ("USDJPY", 1.0, 0.007), "AUDUSD": ("AUDUSD", 1.0, 0.006),
    "XAUUSD": ("XAUUSD", 50.0, 0.30), "US500": ("USA500IDXUSD", 100.0, 0.4), "USTECH": ("USATECHIDXUSD", 500.0, 1.0),
    "WALLST": ("USA30IDXUSD", 1000.0, 2.0), "DAX": ("DEUIDXEUR", 500.0, 1.2),
    # CONFIRMATION SET (added 22 Dec after Tests 1-2 on the 9 markets above, BEFORE it was run): markets never looked at, FX crosses back to 2012
    "AUDCAD": ("AUDCAD", 1.0, 0.015), "NZDCAD": ("NZDCAD", 1.0, 0.035), "AUDNZD": ("AUDNZD", 1.0, 0.025), "EURGBP": ("EURGBP", 1.0, 0.009),
    "EURCHF": ("EURCHF", 1.0, 0.02), "USDCHF": ("USDCHF", 1.0, 0.014), "FTSE": ("GBRIDXGBP", 500.0, 1.0), "NIKKEI": ("JPNIDXJPY", 1000.0, 7.0),
    "RUSSELL": ("USSC2000IDXUSD", 100.0, 1.0), "BRENT": ("BRENTCMDUSD", 5.0, 0.03), "WTI": ("LIGHTCMDUSD", 5.0, 0.03)}
SEEN = ["EURUSD", "GBPUSD", "USDJPY", "AUDUSD", "XAUUSD", "US500", "USTECH", "WALLST", "DAX"]
CONFIRM = ["AUDCAD", "NZDCAD", "AUDNZD", "EURGBP", "EURCHF", "USDCHF", "FTSE", "NIKKEI", "RUSSELL", "BRENT", "WTI"]
PLACEBO = (0.20, 0.35, 0.65, 0.80)
KS = (0.5, 1.0, 2.0)

def load(stem):
    fs = sorted(glob.glob(f"data_dukas/{stem}_20[0-9][0-9]_1m.csv.gz")) or [f"data_dukas/{stem}_1m.csv.gz"]
    d = pd.concat([pd.read_csv(f, usecols=["ts", "high", "low", "close"], parse_dates=["ts"]) for f in fs]).drop_duplicates("ts").sort_values("ts")
    return d.reset_index(drop=True)

def prep(d):
    ts = d.ts.values.astype("datetime64[m]").astype(np.int64); h = d.high.values; l = d.low.values; c = d.close.values
    gap = np.r_[0, np.diff(ts)]
    s = pd.Series(h - l, index=d.ts); hr = (pd.Series(h, index=d.ts).resample("1h").max() - pd.Series(l, index=d.ts).resample("1h").min()).dropna()
    hr = hr[hr > 0]; hrm = hr.rolling(120, min_periods=60).mean().shift(1)           # known from the PREVIOUS completed hour
    rng = hrm.reindex(d.ts, method="ffill").values
    return ts, h, l, c, gap, rng

def races(ts, h, l, c, gap, rng, L, K, from_below, mode):
    """returns list of (bar index, outcome 1/0, day) for levels in array L (one level each time)."""
    out = []; n = len(h)
    for lev in L:
        if from_below:     # prefilter only (the rule below still applies): first bar at/above L after a bar below it
            hit = np.flatnonzero((h[1:] >= lev) & (h[:-1] < lev)) + 1
        else:
            hit = np.flatnonzero((l[1:] <= lev) & (l[:-1] > lev)) + 1
        last = -10**9
        for j in hit:
            if j < 61 or ts[j] - last < 1440: continue
            b = K * rng[j]
            if not b > 0: continue
            if gap[j] > 30: last = ts[j]; continue
            w = slice(j - 60, j)
            if from_below and h[w].max() >= lev - 0.25 * b: continue
            if (not from_below) and l[w].min() <= lev + 0.25 * b: continue
            if gap[j - 60:j + 1].max() > 30: continue
            e = min(n, j + 1441); hh = h[j + 1:e]; ll = l[j + 1:e]; gg = gap[j + 1:e]
            if len(hh) < 30: continue
            if (gg > 60).any(): 
                k0 = int(np.argmax(gg > 60)); hh = hh[:k0]; ll = ll[:k0]; cut = True
            else: cut = False
            if len(hh) == 0: continue
            sgn = 1 if from_below else -1
            if mode == "touch":     # race: break = through L by b, reject = back by b
                up = (hh >= lev + b) if from_below else (ll <= lev - b); dn = (ll <= lev - b) if from_below else (hh >= lev + b)
                iu = np.argmax(up) if up.any() else 10**9; idn = np.argmax(dn) if dn.any() else 10**9
                if iu == idn: continue                      # neither, or both in the same bar
                out.append((j, 1 if idn < iu else 0, ts[j] // 1440, b)); last = ts[j]
            else:                    # stop run: wait for a CLOSE beyond L by 0.25b, then +b (RUN) before L (FAIL)
                cc = c[j + 1:j + 1 + len(hh)]
                beyond = (cc >= lev + 0.25 * b) if from_below else (cc <= lev - 0.25 * b)
                if not beyond.any(): last = ts[j]; continue
                m = int(np.argmax(beyond)); p0 = cc[m]
                h2 = hh[m + 1:]; l2 = ll[m + 1:]
                run = (h2 >= p0 + b) if from_below else (l2 <= p0 - b); fail = (l2 <= lev) if from_below else (h2 >= lev)
                ir = np.argmax(run) if run.any() else 10**9; ifl = np.argmax(fail) if fail.any() else 10**9
                if ir == ifl: continue
                out.append((j, 1 if ir < ifl else 0, ts[j] // 1440, b)); last = ts[j]
    return out

def levels(lo, hi, sp, off): 
    k0 = int(np.floor(lo / sp)) - 1; k1 = int(np.ceil(hi / sp)) + 1
    return (np.arange(k0, k1 + 1) + off) * sp

def run(names, mode):
    rows = []
    for nm in names:
        stem, sp, _ = MK[nm]; d = load(stem); ts, h, l, c, gap, rng = prep(d)
        yr = pd.to_datetime(ts * 60, unit="s").year.values
        for off_name, offs in (("round", (0.0,)), ("placebo", PLACEBO)):
            for off in offs:
                # keep only levels the market actually visited
                L = levels(l.min(), h.max(), sp, off); L = L[(L > l.min()) & (L < h.max())]
                for K in KS:
                    for fb in (True, False):
                        for j, o, day, b in races(ts, h, l, c, gap, rng, L, K, fb, mode):
                            rows.append((nm, off_name, off, K, fb, int(yr[j]), int(day), o, b))
        print(nm, mode, len(rows), flush=True)
    return pd.DataFrame(rows, columns=["mkt", "kind", "off", "K", "below", "year", "day", "o", "b"])

def trade_summ(R):
    """TEST 3 (pre-registered): RIDE the touch -- enter in the direction of the touch AT the level (stop order), target +b, stop -b, spread paid once.
    gross per trade = +b on BREAK (o==0), -b on REJECT (o==1); net = gross - spread (price units); also in bp of the level price."""
    out = ["TEST 3 ride-the-touch, net of IG spread"]
    sp = {k: v[2] for k, v in MK.items()}
    R = R.copy(); R["net"] = np.where(R.o == 0, R.b, -R.b) - R.mkt.map(sp); R["netb"] = R.net / R.b
    for K in KS:
        for kind in ("round", "placebo"):
            x = R[(R.K == K) & (R.kind == kind)]
            g = x.groupby(["mkt", "day"]).net.agg(["sum", "count"]); m = x.net.mean(); res = g["sum"] - m * g["count"]; se = np.sqrt((res ** 2).sum()) / g["count"].sum()
            yrs = x.groupby("year").net.sum(); h1 = x[x.year <= 2022].net.mean(); h2 = x[x.year >= 2023].net.mean(); h0 = x[x.year <= 2019].net.mean()
            out.append(f"K {K} {kind:7s} n {len(x)}  gross/b {x.assign(g=np.where(x.o==0,1,-1)).g.mean():+.3f}  net/b {x.netb.mean():+.3f}  t {m/se:+.2f}  net/trade by-period: <=2019 {h0:+.4f} 2020-22 {h1:+.4f} 2023-26 {h2:+.4f}  years+ {(yrs>0).sum()}/{len(yrs)}")
    for K in KS:
        for nm in sorted(R.mkt.unique()):
            x = R[(R.K == K) & (R.mkt == nm) & (R.kind == "round")]; y = R[(R.K == K) & (R.mkt == nm) & (R.kind == "placebo")]
            out.append(f"K {K} {nm:7s} round n {len(x)} net/b {x.netb.mean():+.3f} | placebo n {len(y)} net/b {y.netb.mean():+.3f}")
    return "\n".join(out)

def summ(R):
    out = []
    def ct(x):   # day-clustered mean and se
        g = x.groupby(["mkt", "day"]).o.agg(["sum", "count"]); m = g["sum"].sum() / g["count"].sum()
        res = g["sum"] - m * g["count"]; se = np.sqrt((res ** 2).sum()) / g["count"].sum(); return m, se, int(g["count"].sum())
    for K in KS:
        for lab, sub in (("ALL", R), ("2020-22", R[R.year <= 2022]), ("2023-26", R[R.year >= 2023])):
            x = sub[sub.K == K]; a = x[x.kind == "round"]; p = x[x.kind == "placebo"]
            ma, sa, na = ct(a); mp, sp_, npp = ct(p); d = ma - mp; se = np.hypot(sa, sp_)
            out.append(f"K {K} {lab:8s} round {100*ma:5.1f}% (n {na})  placebo {100*mp:5.1f}% (n {npp})  diff {100*d:+5.2f} pts  t {d/se:+5.2f}")
    for K in KS:
        for nm in sorted(R.mkt.unique()):
            x = R[(R.K == K) & (R.mkt == nm)]; a = x[x.kind == "round"]; p = x[x.kind == "placebo"]
            ma, sa, na = ct(a); mp, sp_, npp = ct(p)
            out.append(f"K {K} {nm:7s} round {100*ma:5.1f}% (n {na})  placebo {100*mp:5.1f}% (n {npp})  diff {100*(ma-mp):+5.2f}  t {(ma-mp)/np.hypot(sa,sp_):+5.2f}")
    return "\n".join(out)

if __name__ == "__main__":
    mode = sys.argv[1]; names = (SEEN if sys.argv[2] == "seen" else CONFIRM if sys.argv[2] == "confirm" else sys.argv[2].split(",")) if len(sys.argv) > 2 else list(MK)
    tag = sys.argv[2] if len(sys.argv) > 2 else "all"
    R = run(names, mode); R.to_csv(f"runs/research/round_levels_{mode}_{tag}.csv.gz", index=False)
    s = summ(R); print(s); s += "\n" + trade_summ(R) if mode == "touch" else ""; print(s) if mode == "touch" else None; open(f"runs/research/round_levels_{mode}_{tag}.txt", "w").write(s)
