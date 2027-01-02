"""Paper ledger (no orders; Binance public bars): two setups from the AOI MntDude65 rebuild that made money on BTC after 4bp in both halves (doc 563, register 021).
 Line A: 15-minute bars, 4-hour candles, reversal model (a 4h candle sweeps the prior high/low and closes back inside; the next closes inside it), only WITH the
         50-candle trend; entry at that close, stop the sweep extreme, target the far end of the swept candle, time stop 16 hours. Test: +5.0bp a trade (t 1.5).
 Line B: 1-hour bars, daily candles, sweep of the prior day's high/low closed back inside, only with the trend. Test: +15.7bp a trade (t 1.1).
Weak evidence; on paper to be judged at 100 (A) and 40 (B) trades. 4bp charged. Forward record from 2 Jan 2027."""
import os, sys, json, time, urllib.request, io, contextlib, pandas as pd, numpy as np
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); os.chdir(ROOT); sys.path.insert(0, "runs/research/aoi_mntdude"); sys.argv = ["x", "none"]
import gen
START = pd.Timestamp("2027-01-02", tz="UTC"); OUT = "runs/aoi_btc_paper"; os.makedirs(OUT, exist_ok=True)
def bars(iv, ms, back):
    out = []; st = int((START - pd.Timedelta(days=back)).timestamp() * 1000)
    while True:
        r = None
        for a in range(4):
            try: r = json.load(urllib.request.urlopen(f"https://data-api.binance.vision/api/v3/klines?symbol=BTCUSDT&interval={iv}&startTime={st}&limit=1000", timeout=30)); break
            except Exception: time.sleep(2 + a)
        if not r: break
        out += r; st = r[-1][0] + ms
        if len(r) < 1000: break
    d = pd.DataFrame(out).iloc[:, :5]; d.columns = ["t", "open", "high", "low", "close"]; d.index = pd.to_datetime(d.t, unit="ms", utc=True); d = d[["open", "high", "low", "close"]].astype(float)
    return d[d.index + pd.Timedelta(milliseconds=ms) <= pd.Timestamp.now(tz="UTC")]
rows = []
for lab, iv, ms, back, g, hf, model in (("A 15m/4h reversal with trend", "15m", 900000, 30, 16, "4h", "M2 reversal"), ("B 1h/1D sweep with trend", "1h", 3600000, 120, 24, "1D", "M1 sweep")):
    try:
        d = bars(iv, ms, back)
        with contextlib.redirect_stdout(io.StringIO()): D = gen.run(d, g, lab, lambda t, p: 4.0, hid=pd.factorize(d.index.floor(hf))[0])
        D = D[(D.model == model) & (D.tr == D.side) & (D.t >= START)]
        for _, r in D.iterrows(): rows.append(dict(line=lab, entry=str(r.t), side=int(r.side), net_bp=round(float(r.net), 2)))
    except Exception as e: print("skipped", lab, str(e)[:80])
L = pd.DataFrame(rows, columns=["line", "entry", "side", "net_bp"]); L.to_csv(f"{OUT}/ledger.csv", index=False); print(L.tail(10).to_string(index=False) if len(L) else "no trades yet")
