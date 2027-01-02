"""Paper ledgers (no orders) for four ideas that made money, were ordered to paper or "paper watch" and never got a ledger (re-audit part 3, doc 566c, register 029-032).
Forward only: entries from 1 Jan 2027. Each ledger is rebuilt in full on every run from public data, so a missed run loses nothing.
 1. runs/one_pct_week_paper : "One Percent A Week" (doc 330/336; weekly US Tech 100 dip buy; +10.9bp a trade 2016-26, 9 of 11 years). Yahoo NQ=F 5-minute bars, cash hours.
 2. runs/btc_flush_paper    : bitcoin flush-reclaim, daily (doc 272; after a 20% fall from the 20-day high, buy the first close above the previous day's high; 2R and 3R targets;
                              +0.14R / +0.18R a trade 2014-26, last 3 years +0.33R / +0.44R; about 7 a year). data_daily/BTC.csv.
 3. runs/yen_flush_paper    : yen carry-unwind flush (doc 451; dollar-yen down 3.1% or more in 5 days -> buy US Tech 100 at the next open for 5 sessions; +0.64% a trade net, 56 events 2000-26).
 4. runs/low_funding_paper  : low-funding long, BTC and ETH, 24 hours (docs 392/393; mean of the last 3 funding payments in the lowest tenth of the past year -> long from 00:00 UTC;
                              +18.75bp a trade net 2024-26). Binance funding files are published monthly, so this ledger fills in up to a month late."""
import os, io, sys, ast, json, time, zipfile, urllib.request, numpy as np, pandas as pd
START = pd.Timestamp(os.environ.get("REAUDIT_START", "2027-01-01"))
def save(name, rows, cols):
    os.makedirs(f"runs/{name}", exist_ok=True); L = pd.DataFrame(rows, columns=cols); L.to_csv(f"runs/{name}/ledger.csv", index=False); print(f"{name}: {len(L)} rows"); return L
def daily(n):
    x = pd.read_csv(f"data_daily/{n}.csv", index_col=0); x.index = pd.to_datetime(x.index, utc=True).tz_localize(None).normalize(); return x[~x.index.duplicated(keep="last")].astype(float)

def one_pct_week():
    import yfinance as yf
    q = yf.download("NQ=F", period="60d", interval="5m", auto_adjust=False, progress=False)
    if hasattr(q.columns, "levels"): q.columns = q.columns.get_level_values(0)
    q.index = q.index.tz_convert("America/New_York"); mm = q.index.hour * 60 + q.index.minute; q = q[(mm >= 570) & (mm < 960)]; q["day"] = q.index.date; q["wk"] = q.index.strftime("%G-%V"); T = []
    for wk, g in q.groupby("wk", sort=True):
        O, H, L, C = g.Open.values, g.High.values, g.Low.values, g.Close.values; D = g.day.values; n = len(g)
        if pd.Timestamp(D[0]) < START or pd.Timestamp(D[0]).weekday() != 0: continue   # whole weeks that start on a Monday
        lim = O[0] * (1 - 0.01 / 3); e = None; be = False; res = None; i = 0
        for i in range(1, n):
            newday = D[i] != D[i - 1]
            if e is None:
                if L[i] <= lim: e = min(lim, O[i]) if newday else lim; d0 = D[i]; i0 = i; be = L[i] <= e * (1 - 0.005 / 3)
                continue
            tp = e * (1 + 0.01 / 3)
            if D[i] != d0 and newday and O[i] >= tp and not be: res = O[i]; break
            if be and H[i] >= e: res = max(e, O[i]) if newday and O[i] >= e else e; break
            if D[i] != d0 and H[i] >= tp: res = tp; break
            if L[i] <= e * (1 - 0.005 / 3): be = True
        if e is None: continue
        done = res is not None or pd.Timestamp(D[-1]).weekday() == 4
        if res is None: res = C[-1]; i = n - 1
        nights = (pd.Timestamp(D[i]) - pd.Timestamp(d0)).days
        T.append((wk, str(g.index[i0]), round(e, 2), str(g.index[i]), round(res, 2), round((res / e - 1) * 1e4 - 1.5 - 1.9 * nights, 1), "closed" if done else "open"))
    save("one_pct_week_paper", T, ["week", "entry_time", "entry", "exit_time", "exit", "net_bp", "status"])

def btc_flush():
    src = open("src/research/flush_reclaim.py").read(); fn = [n for n in ast.parse(src).body if isinstance(n, ast.FunctionDef) and n.name == "run"][0]
    ns = {"pd": pd, "np": np}; exec(compile(ast.Module([fn], []), "run", "exec"), ns); d = daily("BTC")[["open", "high", "low", "close"]]; rows = []
    for tgt in (2.0, 3.0):
        t = ns["run"](d, 0.20, 20, tgt, 20); t = t[t.t >= START]
        rows += [(str(a.date()), tgt, round(r, 2), round(p * 100, 2)) for a, r, p in zip(t.t, t.R, t.pct)]
    save("btc_flush_paper", rows, ["reclaim_day", "target_R", "net_R", "net_pct"])

def yen_flush():
    u = daily("USDJPY").close; n = daily("NDX"); ch = u / u.shift(5) - 1; ev = []; last = -99
    for k, (D, c) in enumerate(ch.items()):
        if c <= -0.031 and k - last > 10: ev.append((D, c)); last = k
    rows = []
    for D, c in ev:
        if D < START: continue
        f = n[n.index > D]
        if len(f) == 0: rows.append((str(D.date()), round(c * 100, 2), "", "", "", "", "waiting for the open")); continue
        e = f.open.iloc[0]; j = min(4, len(f) - 1); x = f.close.iloc[j]; nights = (f.index[j] - f.index[0]).days
        rows.append((str(D.date()), round(c * 100, 2), str(f.index[0].date()), round(e, 1), str(f.index[j].date()), round((x / e - 1) * 100 - 0.05 - 0.019 * nights, 2), "closed" if len(f) >= 5 else "open"))
    save("yen_flush_paper", rows, ["trigger_day", "usdjpy_5d_pct", "entry_day", "entry", "marked_day", "net_pct", "status"])

def get(u):
    for a in range(4):
        try: return urllib.request.urlopen(u, timeout=40).read()
        except Exception as e:
            if "404" in str(e): return None
            time.sleep(2 + a)
def low_funding():
    rows = []; months = pd.period_range(end=pd.Timestamp.now("UTC").tz_localize(None).to_period("M"), periods=38, freq="M").strftime("%Y-%m")
    for s in ("BTCUSDT", "ETHUSDT"):
        F = []
        for m in months:
            b = get(f"https://data.binance.vision/data/futures/um/monthly/fundingRate/{s}/{s}-fundingRate-{m}.zip")
            if b is None: continue
            z = zipfile.ZipFile(io.BytesIO(b)); df = pd.read_csv(z.open(z.namelist()[0]), header=None); df = df[pd.to_numeric(df.iloc[:, 0], errors="coerce").notna()].iloc[:, [0, 2]].astype(float); df.columns = ["t", "f"]; F.append(df)
        if not F: continue
        f = pd.concat(F); f["t"] = pd.to_datetime(f.t.astype("int64") // 1000 * 1000, unit="ms").dt.round("1min"); f = f.set_index("t").f.sort_index(); f = f[(f.index.hour % 8 == 0) & (f.index.minute == 0)]; f = f[~f.index.duplicated()].asfreq("8h")
        m3 = f.rolling(3).mean(); p3 = m3.rolling(1095, min_periods=360).apply(lambda w: (w[:-1] < w[-1]).mean(), raw=True)
        k = json.loads(get(f"https://data-api.binance.vision/api/v3/klines?symbol={s}&interval=1d&limit=1000")); c = pd.Series({pd.to_datetime(r[0], unit="ms"): float(r[1]) for r in k})   # daily OPEN = price at 00:00 UTC
        for T in f.index[(f.index.hour == 0) & (f.index >= START)]:
            q = p3.get(T - pd.Timedelta(hours=8), np.nan); p0, p1 = c.get(T, np.nan), c.get(T + pd.Timedelta(hours=24), np.nan); fl = f.loc[T:T + pd.Timedelta(hours=16)]
            if np.isfinite(q) and q <= 0.1 and np.isfinite(p0) and np.isfinite(p1) and len(fl) == 3 and fl.notna().all():
                rows.append((s[:3], str(T), round(q, 3), p0, p1, round((p1 / p0 - 1) * 1e4 - fl.sum() * 1e4 - 10, 1)))
    save("low_funding_paper", sorted(rows, key=lambda r: r[1]), ["coin", "entry_utc", "funding_rank", "entry", "exit", "net_bp"])

for fn in (one_pct_week, btc_flush, yen_flush, low_funding):
    try: fn()
    except Exception as e: print(fn.__name__, "failed:", repr(e)[:200])
