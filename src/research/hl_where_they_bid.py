"""Doc 325 - WHERE and WHEN the leaderboard's bid-builders start a position (follows docs 322/324: their clip pattern carries no edge by itself).
Bid-builders = accounts whose adds are mostly at better prices and almost all resting orders (doc 322): 0x519c, 0x888e, 0xaeae, 0x47f5, 0x67fc, 0x880a, 0x94da, 0x7a6d.
For each of their positions in BTC, the Nasdaq perp (xyz:XYZ100) and the S&P perp (xyz:SP500), peak >= $20k: market state at the FIRST fill from hourly candles
(cached in data_hl/): move over the prior 1h/4h/24h in the trade's direction, place in the prior 24h and 5-day range, first fill vs the prior 24h extreme, hour, then outcome."""
import json, time, urllib.request, os, numpy as np, pandas as pd
def post(b):
    rq = urllib.request.Request("https://api.hyperliquid.xyz/info", data=json.dumps(b).encode(), headers={"Content-Type": "application/json"}); return json.load(urllib.request.urlopen(rq, timeout=40))
BB = ("0x519c", "0x888e", "0xaeae", "0x47f5", "0x67fc", "0x880a", "0x94da", "0x7a6d")
X0 = pd.read_csv("data_hl/episodes.csv.gz"); X0 = X0[X0.peak >= 20000]
coins = sorted(set(X0[X0.addr.str[:6].isin(BB)].coin) | {"BTC", "xyz:XYZ100", "xyz:SP500"}); C = {}; end = int(time.time() * 1000)
for coin in coins:                                                    # hourly candles, 120 days, cached per coin
    f = f"data_hl/candles_{coin.replace(':', '_')}_1h.csv.gz"
    if not os.path.exists(f):
        r = None
        for k in range(6):
            try: r = post({"type": "candleSnapshot", "req": {"coin": coin, "interval": "1h", "startTime": end - 120 * 86400 * 1000, "endTime": end}}); break
            except Exception as ex: time.sleep(4 + 4 * k)
        if not r: print("no candles", coin); continue
        c = pd.DataFrame(r); c = c.assign(t=pd.to_datetime(c.t, unit="ms", utc=True))[["t", "o", "h", "l", "c", "v"]].astype({k: float for k in "ohlcv"}).set_index("t"); c.to_csv(f); time.sleep(1.2)
    C[coin] = pd.read_csv(f, index_col=0, parse_dates=True)
print("coins with candles", len(C))
X = pd.read_csv("data_hl/episodes.csv.gz"); X = X[X.coin.isin(C) & (X.peak >= 20000)].copy(); X["bb"] = X.addr.str[:6].isin(BB); X["T0"] = pd.to_datetime(X.t0, unit="ms", utc=True)
rows = []
for e in X.itertuples():
    c = C[e.coin]; pre = c[c.index < e.T0.floor("h")]
    if len(pre) < 120: continue
    p = e.first_px; s = e.side; d1 = pre.tail(24); d5 = pre.tail(120)
    rows.append(dict(bb=e.bb, addr=e.addr[:6], coin=e.coin, side=int(s), T0=e.T0, hour=e.T0.hour, net=e.net, ret_bp=e.ret_bp, hold_h=e.hold_h, n_open=e.n_open,
        mv1h=s * (p / pre.c.iloc[-1] - 1) * 1e4, mv4h=s * (p / pre.c.iloc[-4] - 1) * 1e4, mv24h=s * (p / pre.c.iloc[-24] - 1) * 1e4,
        pos24=(p - d1.l.min()) / (d1.h.max() - d1.l.min()), pos5d=(p - d5.l.min()) / (d5.h.max() - d5.l.min()),
        vs_ext_bp=((p / d1.l.min() - 1) if s > 0 else (1 - p / d1.h.max())) * 1e4,           # long: first fill vs prior-24h low (negative = under the low); short: vs prior-24h high
        rng24_bp=(d1.h.max() / d1.l.min() - 1) * 1e4))
D = pd.DataFrame(rows); D.to_csv("data_hl/where_they_bid.csv", index=False); pd.set_option("display.width", 250)
def desc(g, lab):
    if not len(g): return
    print(f"{lab}: n {len(g)}  win {np.mean(g.net > 0) * 100:.0f}%  median result {g.ret_bp.median():+.0f}bp  | prior move in trade direction 1h {g.mv1h.median():+.0f}  4h {g.mv4h.median():+.0f}  24h {g.mv24h.median():+.0f} bp"
          f" | place in 24h range {g.pos24.median():.2f}  5d {g.pos5d.median():.2f} | first fill vs 24h extreme {g.vs_ext_bp.median():+.0f}bp (24h range {g.rng24_bp.median():.0f}bp) | at/through the extreme: {np.mean(g.vs_ext_bp <= 10) * 100:.0f}%")
for bb, nm in ((True, "BID-BUILDERS"), (False, "OTHER winners")):
    g = D[D.bb == bb]; print(f"\n=== {nm}"); desc(g[g.side > 0], "LONGS "); desc(g[g.side < 0], "SHORTS")
    for nm2, gg in (("index perps", g[g.coin.isin(["xyz:XYZ100", "xyz:SP500"])]), ("BTC", g[g.coin == "BTC"]), ("everything else", g[~g.coin.isin(["xyz:XYZ100", "xyz:SP500", "BTC"])])): desc(gg[gg.side > 0], f"  {nm2} longs"); desc(gg[gg.side < 0], f"  {nm2} shorts")
g = D[D.bb]; print("\nBid-builders, entry hour UTC:", g.hour.value_counts().sort_index().to_dict())
print("\nBid-builders by account:"); print(g.groupby(["addr", "side"]).agg(n=("net", "size"), win=("net", lambda x: (x > 0).mean() * 100), mv4h=("mv4h", "median"), mv24h=("mv24h", "median"), pos24=("pos24", "median"), pos5d=("pos5d", "median"), vs_ext=("vs_ext_bp", "median"), ret=("ret_bp", "median"), hold=("hold_h", "median")).round(1).to_string())
print("\nBid-builders LONGS: result by how far the market had fallen in 24h:")
gl = g[g.side > 0].copy(); gl["bucket"] = pd.cut(gl.mv24h, [-1e9, -600, -300, -150, -50, 50, 1e9], labels=["fell >6%", "fell 3-6%", "fell 1.5-3%", "fell 0.5-1.5%", "flat", "rose"]) if len(gl) else None
if len(gl): print(gl.groupby("bucket").agg(n=("net", "size"), win=("net", lambda x: (x > 0).mean() * 100), ret=("ret_bp", "median")).round(1).to_string())

gs = g[g.side < 0].copy()
if len(gs):
    gs["bucket"] = pd.cut(gs.mv24h, [-1e9, -50, 50, 150, 300, 600, 1e9], labels=["rose", "flat", "fell 0.5-1.5%", "fell 1.5-3%", "fell 3-6%", "fell >6%"])
    print("\nBid-builders SHORTS: result by the 24h move before entry (fell = already falling when they sold):"); print(gs.groupby("bucket").agg(n=("net", "size"), win=("net", lambda x: (x > 0).mean() * 100), ret=("ret_bp", "median")).round(1).to_string())
o = D[~D.bb & (D.side > 0)].copy(); o["bucket"] = pd.cut(o.mv24h, [-1e9, -600, -300, -150, -50, 50, 1e9], labels=["fell >6%", "fell 3-6%", "fell 1.5-3%", "fell 0.5-1.5%", "flat", "rose"])
print("\nOTHER winners' longs by the same buckets (control):"); print(o.groupby("bucket").agg(n=("net", "size"), win=("net", lambda x: (x > 0).mean() * 100), ret=("ret_bp", "median")).round(1).to_string())
