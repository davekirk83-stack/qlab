"""Doc 477 - Russell 2000: targeted ways to make the two dip trades pay more.  FIXED BEFORE THE RUN.
DK 26 Dec: "try to find targeted ways to make the Russell trades more profitable". Doc 476: on the Russell 2000 (data_daily/RUT, 2010-26, after 0.04% spread and
0.025% a night financing) IBS made +0.16% a trade and RSI4L +0.23%, positive in both halves, t 1.5 and 1.4.
Each variant changes ONE thing, each has a reason from the published work on these trades or from what we found on our own books:
 IBS  I0 base: close in the bottom 20% of the day's range -> buy the close; out at the first close above the previous day's high or after 5 days; stop 5 ATR
      I1 deeper: bottom 10% of the range
      I2 a real down day: and the close is 1% or more below the previous close
      I3 fear present: and the VIX closed above its own 10-day average
      I4 small caps the weak one: and the Russell has lagged the S&P 500 over the last 5 days
      I5 pullback already under way: and the close is below its 10-day average
      I6 in an uptrend only: and the close is above its 200-day average
      I7 below the 200-day only
      I8 exit at the first close above the entry price (or 5 days)
      I9 hold to 8 days instead of 5 (doc 467: holding beat a time stop on our books)
      I10 add one unit at the close of day 2 if under water (the demo add rule of doc 473)
 RSI4L R0 base: above the 200-day and RSI(4) below 35 -> buy the next open; out at the open after RSI(4) closes above 55 or after 10 days; stop 3 ATR
      R1 deeper: RSI(4) below 25      R2 fear present (VIX above its 10-day average)      R3 Russell lagged the S&P over 5 days
      R4 exit at RSI(4) above 65      R5 add one unit at the open after day 3 if under water (doc 473)      R6 no stop
Halves 2010-18 and 2019-26. 'A year' = sum of net % a year (what one unit of stake earns), so a variant that only cuts trades does not win by default.
BETTER = net a trade above the base in BOTH halves AND net a year not below the base in both halves AND t of at least 2.0 over the whole period.
GUARD against fitting the Russell alone: the same variant must not lower net a trade on the S&P 500 and the US Tech 100 taken together (2010-26).
17 variants are tried, so one or two could pass by luck; anything that passes goes to the DEMO book as a test, not to live.
Then the base and any BETTER variant of IBS are re-run on 2020-26 with the 15:40 New York price as the day's close (Dukascopy 1-minute, as the live job deals)."""
import glob, numpy as np, pandas as pd
out = []
def P(*a):
    s = " ".join(str(x) for x in a); print(s); out.append(s)
def rsi(c, n):
    d = c.diff(); u = d.clip(lower=0).ewm(alpha=1 / n, adjust=False).mean(); dn = (-d.clip(upper=0)).ewm(alpha=1 / n, adjust=False).mean(); return 100 - 100 / (1 + u / dn.replace(0, np.nan))
def raw(n):
    d = pd.read_csv(f"data_daily/{n}.csv", index_col=0); d.index = pd.to_datetime(d.index, utc=True).tz_convert(None).normalize(); d = d[~d.index.duplicated()].dropna(); return d[d.close > 0]
VIX = raw("VIX").close; SPX = raw("SPX").close
def prep(d):
    d = d.copy(); tr = np.maximum(d.high - d.low, np.maximum((d.high - d.close.shift()).abs(), (d.low - d.close.shift()).abs())); d["atr"] = tr.rolling(20).mean(); d["ma200"] = d.close.rolling(200).mean(); d["ma10"] = d.close.rolling(10).mean()
    d["r4"] = rsi(d.close, 4); d["ibs"] = ((d.close - d.low) / (d.high - d.low)).where(d.high > d.low, 0.5); d["chg"] = d.close.pct_change()
    v = VIX.reindex(d.index).ffill(); d["fear"] = v > v.rolling(10).mean(); s = SPX.reindex(d.index).ffill(); d["lag"] = (d.close / d.close.shift(5)) < (s / s.shift(5)); return d
def run(d, book, v):
    o, h, l, c, atr, r4 = (d[k].values for k in ("open", "high", "low", "close", "atr", "r4")); idx = d.index; n = len(d); T = []; busy = -1
    for i in range(210, n - 14):
        if i <= busy: continue
        r = d.iloc[i]
        if book == "IBS":
            if not r.ibs < (0.10 if v == "I1" else 0.20): continue
            if (v == "I2" and not r.chg <= -0.01) or (v == "I3" and not r.fear) or (v == "I4" and not r.lag) or (v == "I5" and not r.close < r.ma10) or (v == "I6" and not r.close > r.ma200) or (v == "I7" and not r.close < r.ma200): continue
            e = c[i]; stop = e - 5 * atr[i]; maxd = 8 if v == "I9" else 5; legs = [(e, 1.0)]; j = i + 1; held = 0; x = None
            while j < n:
                if o[j] <= stop: x = o[j]; break
                if l[j] <= stop: x = stop; break
                held += 1
                if (c[j] > e if v == "I8" else c[j] > h[j - 1]) or held >= maxd: x = c[j]; break
                if v == "I10" and held == 2 and c[j] < e and len(legs) == 1: legs.append((c[j], 1.0))
                j += 1
            t0 = idx[i]
        else:
            if not (r.close > r.ma200 and r.r4 < (25 if v == "R1" else 35)): continue
            if (v == "R2" and not r.fear) or (v == "R3" and not r.lag): continue
            e = o[i + 1]; stop = e - 3 * atr[i] if v != "R6" else -1; legs = [(e, 1.0)]; j = i + 1; held = 0; x = None; t0 = idx[i + 1]; out_th = 65 if v == "R4" else 55
            while j < n:
                if j > i + 1:
                    if r4[j - 1] > out_th or held >= 10: x = o[j]; break
                    if o[j] <= stop: x = o[j]; break
                    if v == "R5" and held == 4 and c[j - 1] < e and len(legs) == 1: legs.append((o[j], 1.0))
                if l[j] <= stop: x = stop; break
                held += 1; j += 1
        if x is None: break
        for k, (pe, w) in enumerate(legs):
            nights = (idx[j] - (t0 if k == 0 else idx[j] - pd.Timedelta(days=max((idx[j] - t0).days - (2 if book == "IBS" else 5), 1)))).days
            T.append((t0, 100 * (x / pe - 1) - 0.04 - 0.025 * max(nights, 0), k))
        busy = j if book == "IBS" else j - 1
    return pd.DataFrame(T, columns=["t", "net", "leg"])
def stats(T):
    T = T[T.t >= "2010-01-01"]; a, z = T[T.t < "2019-01-01"], T[T.t >= "2019-01-01"]; t = T.net.mean() / T.net.std() * np.sqrt(len(T)) if len(T) > 5 else np.nan
    return dict(n=len(T), net=T.net.mean(), t=t, na=len(a), a=a.net.mean(), ya=a.net.sum() / 9, nz=len(z), z=z.net.mean(), yz=z.net.sum() / 8, yr=T.net.sum() / 17, worst=T.net.groupby(T.t.dt.year).sum().min())
D = {m: prep(raw(m)[lambda x: x.index >= "2009-01-01"]) for m in ("RUT", "SPX", "NDX")}
NAMES = {"I0": "base", "I1": "bottom 10% of range", "I2": "down 1%+ on the day", "I3": "VIX above its 10-day", "I4": "lagged the S&P over 5 days", "I5": "below its 10-day average", "I6": "above its 200-day", "I7": "below its 200-day", "I8": "exit first close above entry", "I9": "hold to 8 days", "I10": "add at day 2 if under water",
         "R0": "base", "R1": "RSI(4) below 25", "R2": "VIX above its 10-day", "R3": "lagged the S&P over 5 days", "R4": "exit at RSI(4) above 65", "R5": "add after day 3 if under water", "R6": "no stop"}
better = []
for book, vs in (("IBS", [f"I{k}" for k in range(11)]), ("RSI4L", [f"R{k}" for k in range(7)])):
    P(f"\n===== RUSSELL 2000 {book} (net of cost; 'a year' = sum of net % a year on one unit) =====")
    P("variant                            n   net/trade   t   | 2010-18 n  net  a year | 2019-26 n  net  a year | all a year  worst year | S&P+Nasdaq net/trade (base) | verdict")
    base = None; gbase = None
    for v in vs:
        s = stats(run(D["RUT"], book, v)); g = pd.concat([run(D[m], book, v) for m in ("SPX", "NDX")]); g["t"] = pd.to_datetime(g.t); g = g[g.t >= "2010-01-01"].net.mean()   # plumbing: the lagged-the-S&P variants have no S&P trades (empty frame); guard then rests on the US Tech 100 alone
        if base is None: base, gbase = s, g
        ok = v[1:] != "0" and s["a"] > base["a"] and s["z"] > base["z"] and s["ya"] >= base["ya"] and s["yz"] >= base["yz"] and s["t"] >= 2.0; guard = g >= gbase - 1e-9
        verdict = "" if v[1:] == "0" else ("BETTER" + ("" if guard else " but fails the guard") if ok else "-")
        P(f"{v:4s}{NAMES[v]:30s} {s['n']:4d}  {s['net']:+.3f}  {s['t']:+5.1f} | {s['na']:4d} {s['a']:+.3f} {s['ya']:+5.1f} | {s['nz']:4d} {s['z']:+.3f} {s['yz']:+5.1f} | {s['yr']:+5.1f}  {s['worst']:+6.1f} | {g:+.3f} ({gbase:+.3f}) | {verdict}")
        if ok and guard: better.append((book, v))
P("\nBETTER and passing the guard: " + (", ".join(f"{b} {v} ({NAMES[v]})" for b, v in better) or "none"))
# ---- IBS at the 15:40 New York price, 2020-26
fs = sorted(glob.glob("data_dukas/USSC2000IDXUSD_*1m.csv.gz")); m = pd.concat([pd.read_csv(f, usecols=["ts", "open", "high", "low", "close"]) for f in fs]); m["ts"] = pd.to_datetime(m.ts); m = m.drop_duplicates("ts").set_index("ts").sort_index()
m.index = m.index.tz_localize("UTC").tz_convert("America/New_York"); hm = m.index.strftime("%H:%M"); m["day"] = m.index.normalize().tz_localize(None)
job = m[(hm >= "09:30") & (hm < "15:40")]; full = m[(hm >= "09:30") & (hm < "16:00")]
J = pd.DataFrame({"open": job.groupby("day").open.first(), "high": job.groupby("day").high.max(), "low": job.groupby("day").low.min(), "close": job.groupby("day").close.last(), "n": job.groupby("day").close.size()}); J = J[J.n >= 300].drop(columns="n")
Fd = pd.DataFrame({"open": full.groupby("day").open.first(), "high": full.groupby("day").high.max(), "low": full.groupby("day").low.min(), "close": full.groupby("day").close.last(), "n": full.groupby("day").close.size()}); Fd = Fd[Fd.n >= 300].drop(columns="n")
P(f"\n===== IBS on the Russell 2000 at real dealing time, {J.index[0].date()} to {J.index[-1].date()} (Dukascopy 1-minute; indicators from the same series) =====")
for lab, X in (("official close (16:00)", Fd), ("15:40 New York, as the live job deals", J)):
    d = prep(X)
    for v in ["I0"] + [v for b, v in better if b == "IBS"]:
        T = run(d, "IBS", v); T = T[T.t >= "2020-06-01"]; t = T.net.mean() / T.net.std() * np.sqrt(len(T)) if len(T) > 5 else np.nan
        P(f"  {lab:38s} {v:4s}{NAMES[v]:28s} n {len(T):4d}  net {T.net.mean():+.3f}%  t {t:+.1f}  a year {T.net.sum() / 6.5:+.1f}  by year {T.net.groupby(T.t.dt.year).sum().round(1).to_dict()}")
open("runs/research/russell_improve.txt", "w").write("\n".join(out) + "\n")
