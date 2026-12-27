"""Doc 483 - CPI-break PAPER ledger (no orders anywhere; data only). DK 27 Dec 2026 asked about trading rate-announcement whipsaws (docs 481, 482):
fishing both sides loses, but on US CPI releases the first move tends to carry for the next hour or so.
RULE (fixed; BREAK 0.5 of src/research/event_whipsaw.py): at 08:30 New York on a CPI release, P0 = last price before the release; S = median of
(high - low)/P0 over the first 30 minutes after the previous 8 CPI releases. Orders to buy at P0 + 0.5 S and sell at P0 - 0.5 S, live 60 minutes; stop back at P0;
target 1.5 S beyond entry; anything open closed 90 minutes after the release. Fills against us as in the test (stop-type fills 0.1 S worse; in the bar an order
fills a stop can trigger but a target cannot; afterwards stop before target). Cost 0.20% a round trip on Bitcoin and Ether.
Test 2020-Nov 2026 (5-minute bars): +0.24% of price an event on the two coins, t 1.6, both halves positive; the same orders on ordinary days -0.23%. Not proven.
This ledger uses 1-minute bars from Binance's public data API. Release dates: runs/event_blackouts.json (BLS schedule). JUDGED at 12 releases:
PASS = net positive in total and on at least 7 of 12. Writes runs/cpi_break/ledger.csv and latest.md."""
import json, os, time, urllib.request, datetime as dt, numpy as np, pandas as pd
NOW = pd.Timestamp(dt.datetime.now(dt.timezone.utc)); START = pd.Timestamp("2027-01-01")
def kl(sym, t0, t1):
    rows = []; s = int(t0.timestamp() * 1000); z = int(t1.timestamp() * 1000)
    while s < z:
        r = json.load(urllib.request.urlopen(urllib.request.Request(f"https://data-api.binance.vision/api/v3/klines?symbol={sym}USDT&interval=1m&startTime={s}&endTime={z}&limit=1000", headers={"User-Agent": "qlab"}), timeout=30))
        if not r: break
        rows += r; s = r[-1][0] + 60000; time.sleep(0.15)
    x = pd.DataFrame(rows).iloc[:, :5]; x.columns = ["t", "open", "high", "low", "close"]; x.index = pd.to_datetime(x.t, unit="ms", utc=True); return x.drop(columns="t").astype(float)
def sim(w, t0, P0, S, a=0.5, cost=0.20):
    hi, lo, cl = w.high.values, w.low.values, w.close.values; ts = (w.index - t0).total_seconds().values / 60; tot = 0.0; legs = []
    for side in (1, -1):
        lvl = P0 * (1 + side * a * S); pos = 0; stop = P0; tgt = lvl * (1 + side * 1.5 * S); e = lvl * (1 + side * 0.1 * S); r = None
        for i in range(len(w)):
            if pos == 0:
                if ts[i] >= 60: break
                if (hi[i] >= lvl if side > 0 else lo[i] <= lvl):
                    pos = side
                    if (cl[i] <= stop if side > 0 else cl[i] >= stop): r = side * (stop * (1 - side * 0.1 * S) / e - 1) * 100 - cost; break
                continue
            if (lo[i] <= stop if side > 0 else hi[i] >= stop): r = side * (stop * (1 - side * 0.1 * S) / e - 1) * 100 - cost; break
            if (hi[i] >= tgt if side > 0 else lo[i] <= tgt): r = side * (tgt / e - 1) * 100 - cost; break
        if pos != 0 and r is None: r = pos * (cl[-1] / e - 1) * 100 - cost
        if r is not None: tot += r; legs.append(("buy" if side > 0 else "sell", round(r, 3)))
    return tot, legs
dates = sorted(pd.Timestamp(d) for d in json.load(open("runs/event_blackouts.json"))["cpi"]); T0 = lambda d: pd.Timestamp(f"{d.date()} 08:30", tz="America/New_York").tz_convert("UTC")
done = [d for d in dates if T0(d) + pd.Timedelta(minutes=95) < NOW]; p = "runs/cpi_break/ledger.csv"; L = pd.read_csv(p) if os.path.exists(p) else pd.DataFrame(columns=["release", "coin", "P0", "S_pct", "net_pct", "legs", "counted"])
RNG = {}
def rng(sym, d):
    if (sym, d) not in RNG:
        w = kl(sym, T0(d) - pd.Timedelta(minutes=5), T0(d) + pd.Timedelta(minutes=30)); pre = w[w.index < T0(d)]; a = w[w.index >= T0(d)]; RNG[(sym, d)] = (a.high.max() - a.low.min()) / pre.close.iloc[-1]
    return RNG[(sym, d)]
for d in [d for d in done if d >= pd.Timestamp("2026-12-01")]:
    for sym in ("BTC", "ETH"):
        if ((L.release == str(d.date())) & (L.coin == sym)).any(): continue
        prev = [x for x in done if x < d][-8:]
        try:
            S = float(np.median([rng(sym, x) for x in prev])); w = kl(sym, T0(d) - pd.Timedelta(minutes=5), T0(d) + pd.Timedelta(minutes=90)); P0 = float(w[w.index < T0(d)].close.iloc[-1]); r, legs = sim(w[w.index >= T0(d)], T0(d), P0, S)
            L.loc[len(L)] = [str(d.date()), sym, round(P0, 2), round(100 * S, 3), round(r, 3), " ".join(f"{a}:{b:+.2f}" for a, b in legs) or "no fill", bool(d >= START)]
        except Exception as e: print("failed", d.date(), sym, str(e)[:80])
L.to_csv(p, index=False); C = L[L.counted.astype(str) == "True"]; ev = C.groupby("release").net_pct.mean()
nxt = [d for d in dates if T0(d) > NOW]
o = [f"# CPI-break paper ledger, {NOW.strftime('%Y-%m-%d %H:%M')} UTC", "", "Paper only. On each US inflation release: buy a break above, sell a break below, stop back at the pre-release price, out within 90 minutes. Bitcoin and Ether. Counted from January 2027; judged at 12 releases.", "",
     f"Next release: {nxt[0].date() if nxt else 'none listed'} 08:30 New York.", "", f"Counted releases: {len(ev)} of 12; net {ev.sum():+.2f}% of price (average of the two coins); releases up {int((ev > 0).sum())}." if len(ev) else "No counted release yet.", "",
     "| Release | Coin | Pre-release price | Usual range S | Net % | Fills | Counted |", "|---|---|---|---|---|---|---|"]
o += [f"| {r.release} | {r.coin} | {r.P0:,.0f} | {r.S_pct:.2f}% | {r.net_pct:+.2f} | {r.legs} | {'yes' if str(r.counted) == 'True' else 'no (before the start)'} |" for r in L.itertuples()]
open("runs/cpi_break/latest.md", "w").write("\n".join(o) + "\n"); print("\n".join(o))
