"""Doc 484 - DK 27 Dec 17:48 (Barbados): "I've read somewhere that Aud/USD (possibly yen) sometimes is an indicator ahead of btc moves".
Hourly AUDUSD->BTC and USDJPY->BTC (next hour, weekdays 07-20 UTC) already done in doc 319: nothing. This tests the longer and bigger-move versions.
RULES FIXED BEFORE THE RUN. Data: data_dukas 1-min AUDUSD, USDJPY (AUDJPY = product); Binance BTCUSDT 5-min. 2020 - Nov 2026. Train 2020-23, test 2024-26.
Day = 22:00 UTC to 22:00 UTC (FX day). Leaders L: AUDUSD, AUDJPY, USDJPY. Trade = BTC in the direction of the leader's move (risk-on up = long), cost 10bp round trip.
A  day d leader return -> BTC next day; next 5 days.
B  big days only: |leader day return| > 1.5 x its prior 60-day sd -> BTC next 1 and 3 days.
C  4-hour blocks (weekdays): leader block return -> BTC next block.
D  Asia: leader 22:00-06:00 UTC -> BTC 06:00-14:00 UTC.
E  reverse, weekend: BTC Fri 22:00 -> Sun 22:00 -> leader Sun 22:00 -> Mon 22:00 (cost 2bp).
Shown for context: same-day correlation. PASS = net > 0 in train AND test, test t >= 2. Anything less = not a signal on this evidence (leads kept, not closed, unless it lost money in both)."""
import pandas as pd, numpy as np, glob
def fx(s):
    d = pd.concat([pd.read_csv(f, usecols=["ts", "close"]) for f in sorted(glob.glob(f"data_dukas/{s}_20*_1m.csv.gz")) if int(f.split("_")[-2]) >= 2019])
    d["ts"] = pd.to_datetime(d["ts"]); return d.set_index("ts")["close"].sort_index()
a = fx("AUDUSD"); j = fx("USDJPY"); aj = (a * j.reindex(a.index).ffill()).dropna()
b = pd.read_csv("data_binance/BTCUSDT_5m.csv.gz"); b.index = pd.to_datetime(b["t"], unit="ms"); b = b["c"]
H = {k: v.resample("1h").last() for k, v in {"AUDUSD": a, "AUDJPY": aj, "USDJPY": j, "BTC": b}.items()}
H = pd.DataFrame(H).loc["2020-01-01":"2026-11-27"]; H[["AUDUSD", "AUDJPY", "USDJPY"]] = H[["AUDUSD", "AUDJPY", "USDJPY"]].ffill(limit=60)
def at(hr, wd=None):
    x = H[H.index.hour == hr]; return x if wd is None else x[x.index.dayofweek.isin(wd)]
def rep(tag, sig, fwd, cost):
    df = pd.DataFrame({"s": sig, "f": fwd}).dropna(); df = df[df.s != 0]; pnl = np.sign(df.s) * df.f * 1e4 - cost
    out = []
    for nm, m in (("train", df.index < "2024"), ("test", df.index >= "2024")):
        p = pnl[m]; out.append(f"{nm} n{len(p)} net {p.mean():+.1f}bp t {p.mean() / p.std() * len(p) ** .5:+.2f} corr {df.s[m].corr(df.f[m]):+.3f}")
    print(f"{tag:38s} | " + " | ".join(out), flush=True)
D = at(21)  # value at 21:59 = the 22:00 mark
D = D[D.index.dayofweek < 5]; r = np.log(D).diff(); bt = np.log(D["BTC"])
print("days", len(D), "same-day corr with BTC:", {k: round(r[k].corr(r["BTC"]), 3) for k in ("AUDUSD", "AUDJPY", "USDJPY")}, " 2024+:", {k: round(r[k]["2024":].corr(r["BTC"]["2024":]), 3) for k in ("AUDUSD", "AUDJPY", "USDJPY")})
for L in ("AUDUSD", "AUDJPY", "USDJPY"):
    rep(f"A {L} day -> BTC next day", r[L], bt.shift(-1) - bt, 10); rep(f"A {L} day -> BTC next 5d", r[L], bt.shift(-5) - bt, 10)
    big = r[L].where(r[L].abs() > 1.5 * r[L].rolling(60).std().shift(1))
    rep(f"B {L} big day -> BTC next day", big, bt.shift(-1) - bt, 10); rep(f"B {L} big day -> BTC next 3d", big, bt.shift(-3) - bt, 10)
    B4 = H[(H.index.hour % 4 == 1)]; l4 = np.log(B4); x = l4[L].diff(); f = l4["BTC"].shift(-1) - l4["BTC"]; wk = (B4.index.dayofweek < 5) & ~((B4.index.dayofweek == 4) & (B4.index.hour >= 21))
    rep(f"C {L} 4h -> BTC next 4h", x[wk], f[wk], 10)
    h5 = np.log(at(5)); h13 = np.log(at(13)); h21 = np.log(at(21)); asia = pd.Series(h5[L].values - h21[L].reindex(h5.index - pd.Timedelta(hours=8)).values, index=h5.index.normalize())
    fw = pd.Series(h13["BTC"].values, index=h13.index.normalize()) - pd.Series(h5["BTC"].values, index=h5.index.normalize())
    rep(f"D {L} Asia -> BTC 06-14 UTC", asia[asia.index.dayofweek < 5], fw, 10)
    fri = np.log(at(21, [4])); sun = np.log(at(21, [6])); mon = np.log(at(21, [0]))
    wkend = pd.Series(sun["BTC"].values, index=sun.index.normalize() + pd.Timedelta(days=1)) - pd.Series(fri["BTC"].values, index=fri.index.normalize() + pd.Timedelta(days=3))
    fxm = pd.Series(mon[L].values, index=mon.index.normalize()) - pd.Series(sun[L].values, index=sun.index.normalize() + pd.Timedelta(days=1))
    rep(f"E BTC weekend -> {L} Monday", wkend, fxm, 2)
