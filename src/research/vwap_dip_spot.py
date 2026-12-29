"""Doc 523 - crypto: buy a dip under the day's VWAP on a day already up, out at VWAP - built for SPOT with resting orders (work-list line 3; lead of doc 283).
Doc 283 tested it with market orders: +0.27% a trade on 8 altcoins at futures costs, about +0.11 to +0.18% at Revolut X costs. Never built for spot.
WHO IS ON THE OTHER SIDE: on a day already up, a quick dip under the day's average price is mostly profit-taking and stopped-out late longs; the
resting bid is paid for supplying it. The risk is being filled on the first bar of a real reversal.
RULES (15-minute bars from Binance 5-minute data, UTC day, ten coins, 2021-2026):
  each bar close, if no position: UP = last close at least GAIN above the day's open (bar index >= 8, i.e. after 02:00 UTC). If UP, rest a buy for the
  next bar at  VWAP x (1 - DEPTH x A)  where A = average 15-minute high-low range of the last 96 bars as a share of price. Filled only if the next bar
  trades THROUGH it (low < bid); a bar that opens below the bid fills at its open.
  exit: resting sell at the running VWAP (filled if a later bar's high > it, at that level); else STOP if a bar closes more than STOPK x A x sqrt(96)
  (about STOPK daily ranges... expressed in bar-ranges) below entry -> sell next open at market; else sell at the last bar of the UTC day at market.
  costs (Revolut X): resting orders 0%; market exits 0.09% + 0.05% slip.
MAP then BUILD on 2021-2023 only: GAIN in 1%, 2%; DEPTH in 1.0, 1.5, 2.5; stop none / 3 bar-ranges x4 (=12A). The best by t on 2021-23 with at least 300
trades is frozen. JUDGED once on 2024-2026. Control: the same bids on days that are NOT up (gain below 0) - is it the up-day that matters?
PASS MARKS on 2024-26: positive after costs, monthly t >= 2, at least 7 of 10 coins positive, and above the not-up control. Then the independent check."""
import sys, json, numpy as np, pandas as pd, warnings; warnings.filterwarnings("ignore")
COINS = ("BTC", "ETH", "SOL", "XRP", "BNB", "DOGE", "ADA", "LINK", "AVAX", "LTC"); TAK = 0.0014
def load(c):
    b = pd.read_csv(f"data_binance/{c}USDT_5m.csv.gz"); b.index = pd.to_datetime(b.t, unit="ms", utc=True)
    return b.resample("15min").agg({"o": "first", "h": "max", "l": "min", "c": "last", "v": "sum"}).dropna().loc["2021":]
def sim(d, gain, depth, stopk, notup=False):
    O, H, L, C, V = (d[k].values for k in "ohlcv"); n = len(C); day = d.index.normalize().values; bi = (d.index.hour * 4 + d.index.minute // 15).values
    tp = (H + L + C) / 3; pv = pd.Series(tp * V).groupby(day).cumsum().values; vv = pd.Series(V).groupby(day).cumsum().values; vw = np.where(vv > 0, pv / np.where(vv > 0, vv, 1), C)
    dop = pd.Series(O).groupby(day).transform("first").values; A = (pd.Series((H - L) / C).rolling(96).mean()).values; out = []; i = 100
    while i < n - 2:
        ok = bi[i] >= 8 and bi[i] < 92 and A[i] == A[i] and ((C[i] / dop[i] - 1 <= 0) if notup else (C[i] / dop[i] - 1 >= gain))
        if not ok or day[i + 1] != day[i]: i += 1; continue
        bid = vw[i] * (1 - depth * A[i]); j = i + 1
        if bid >= C[i] or not (L[j] < bid): i += 1; continue
        e = min(bid, O[j]); x = None; k = j
        while True:
            last = k + 1 >= n or day[k + 1] != day[j]
            if k > j and H[k] > vw[k - 1] and vw[k - 1] > 0: x = max(vw[k - 1], O[k]) if O[k] > vw[k - 1] else vw[k - 1]; r = x / e - 1; why = "vwap"; break
            if stopk and C[k] < e * (1 - stopk * A[i]) and not last: x = O[k + 1]; r = x / e - 1 - TAK; why = "stop"; k += 1; break
            if last: x = C[k]; r = x / e - 1 - TAK; why = "day end"; break
            k += 1
        out.append((d.index[j], r * 100, why, bi[j], (C[i] / dop[i] - 1) * 100, k - j)); i = k + 1
    return pd.DataFrame(out, columns=["t", "r", "why", "bar", "dayup", "bars"])
def stats(T):
    if len(T) < 30: return f"{len(T):5d} (few)"
    m = T.set_index("t").r.resample("ME").sum(); t = m.mean() / m.std() * len(m) ** .5 if m.std() > 0 else 0
    return f"{len(T):5d} | {T.r.mean():+.3f}% each | won {(T.r > 0).mean():3.0%} | total {T.r.sum():+7.0f}% | monthly t {t:+.1f}"
if __name__ == "__main__":
    mode = sys.argv[1]; D = {c: load(c) for c in COINS}; print("data loaded", flush=True)
    def allc(gain, depth, stopk, a, b, notup=False): return pd.concat([sim(D[c][a:b], gain, depth, stopk, notup).assign(coin=c) for c in COINS], ignore_index=True)
    if mode == "build":
        print("BUILD 2021-2023 (ten coins pooled; one position per coin at a time)"); best = None
        for gain in (0.01, 0.02):
            for depth in (1.0, 1.5, 2.5):
                for stopk in (0, 12):
                    T = allc(gain, depth, stopk, "2021", "2023"); m = T.set_index("t").r.resample("ME").sum(); t = m.mean() / m.std() * len(m) ** .5; print(f"  day up {gain:.0%}, depth {depth}, stop {'none' if not stopk else '12 bar-ranges'}: {stats(T)} | exits " + ", ".join(f"{k} {v}" for k, v in T.why.value_counts().items()) + f" | coins up {(T.groupby('coin').r.sum() > 0).sum()}/10", flush=True)
                    if len(T) >= 300 and (best is None or t > best[0]): best = (t, gain, depth, stopk)
        json.dump(dict(gain=best[1], depth=best[2], stopk=best[3]), open("runs/research/maps/vwap_dip_frozen.json", "w")); print("FROZEN:", best[1:]); T = allc(best[1], best[2], best[3], "2021", "2023"); C0 = allc(best[1], best[2], best[3], "2021", "2023", notup=True)
        print("  frozen, by exit: " + " | ".join(f"{k}: {len(g)} at {g.r.mean():+.2f}%" for k, g in T.groupby("why"))); print(f"  control (same bids on days NOT up): {stats(C0)}")
        print("  by hour block (UTC): " + " | ".join(f"{a:02d}-{a + 6:02d}h {g.r.mean():+.3f}% ({len(g)})" for a, g in T.groupby((T.bar // 24) * 6))); print("  by how far the day was up: " + " | ".join(f"{k}: {g.r.mean():+.3f}% ({len(g)})" for k, g in T.groupby(pd.cut(T.dayup, [0, 2, 4, 8, 999]), observed=True)))
        print("  by coin: " + " | ".join(f"{c} {g.r.mean():+.3f}% ({len(g)})" for c, g in T.groupby("coin", sort=False))); print("  by year: " + " | ".join(f"{y} {g.r.sum():+.0f}%" for y, g in T.groupby(T.t.dt.year)))
    else:
        F = json.load(open("runs/research/maps/vwap_dip_frozen.json")); T = allc(F["gain"], F["depth"], F["stopk"], "2024", "2026"); C0 = allc(F["gain"], F["depth"], F["stopk"], "2024", "2026", notup=True); T.to_csv("runs/research/maps/vwap_dip_judged.csv", index=False)
        print(f"JUDGED 2024-2026, frozen {F}\n  book:    {stats(T)}\n  control: {stats(C0)}"); pc = T.groupby("coin", sort=False).r.agg(["size", "mean", "sum"]); print("  by coin: " + " | ".join(f"{c} {r['mean']:+.3f}% ({int(r['size'])})" for c, r in pc.iterrows())); print("  by year: " + " | ".join(f"{y} {g.r.sum():+.0f}% ({len(g)})" for y, g in T.groupby(T.t.dt.year))); print("  by exit: " + " | ".join(f"{k}: {len(g)} at {g.r.mean():+.2f}%" for k, g in T.groupby("why")))
        m = T.set_index("t").r.resample("ME").sum(); t = m.mean() / m.std() * len(m) ** .5; ok = T.r.mean() > 0 and t >= 2 and (pc["sum"] > 0).sum() >= 7 and T.r.mean() > C0.r.mean(); print(f"  MARKS: positive {T.r.mean() > 0}; monthly t {t:+.1f} (need 2); coins positive {(pc['sum'] > 0).sum()}/10 (need 7); above control {T.r.mean() > C0.r.mean()}\n  PASS: {ok}")
        x = T.sort_values("r"); print("  examples (worst two, best two, two typical):"); [print(f"    {r_.coin} {r_.t:%d %b %Y %H:%M} day up {r_.dayup:+.1f}% -> {r_.r:+.2f}% ({r_.why}, {r_.bars * 15} min)") for r_ in list(x.head(2).itertuples()) + list(x.tail(2).itertuples()) + list(x.iloc[len(x) // 2: len(x) // 2 + 2].itertuples())]
