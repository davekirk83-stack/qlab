"""Doc 490 part 2 - Trader_XO's scanner rule as relayed by @ceo_ish (DK sent the thread 28 Dec 07:53 Barbados, no text): '60-90 day Bollinger compression + 1.5x
relative volume + a 30-day high break'. RULES FIXED BEFORE THE RUN. First look.
Signal at a daily close: (1) Bollinger band width (20-day, 2 sd, / mean) is in the lowest 10% of its last 90 days on at least one of the previous 5 days;
(2) today's volume >= 1.5x its 20-day average; (3) today's close is above the highest close of the previous 30 days.
Parts shown alone too (break only; break + volume; break + compression) so we see which part carries it.
Forward return from the NEXT day's close over 5, 10, 20 days, against all days of the same market (excess), one signal per market per 10 days.
Markets: 30 Binance coins (daily, 2018-26, halves to 2022 / 2023-26) and US stocks in data_stocks (2010-26, halves to 2018 / 2019-26; survivors only - noted).
t clustered by month (mean of monthly means). PASS: excess > 0 at 10 and 20 days in both halves, clustered t >= 2 in the later half, and the full rule beats 'break only'."""
import pandas as pd, numpy as np, glob, os
def load_coin(f):
    d = pd.read_csv(f, parse_dates=["t"]).set_index("t"); return d.close, d.volume
def load_stock(f):
    d = pd.read_csv(f, index_col=0); d.index = pd.to_datetime(d.index, utc=True, errors="coerce").tz_localize(None); d = d[~d.index.duplicated()].sort_index()
    c = d["Close"] if "Close" in d else d["close"]; v = d["Volume"] if "Volume" in d else d["volume"]; return c.loc["2010":], v.loc["2010":]
def sig(c, v):
    m, s = c.rolling(20).mean(), c.rolling(20).std(); w = 4 * s / m; comp = (w <= w.rolling(90).quantile(0.10)).rolling(5).max().shift(1) > 0
    vol = v >= 1.5 * v.rolling(20).mean().shift(1); brk = c > c.rolling(30).max().shift(1)
    return {"break only": brk, "break + volume": brk & vol, "break + compression": brk & comp, "FULL (all three)": brk & vol & comp}
def study(files, loader, split, lab):
    rows = []
    for f in files:
        try: c, v = loader(f)
        except Exception: continue
        if len(c) < 400: continue
        fw = {h: c.shift(-1 - h) / c.shift(-1) - 1 for h in (5, 10, 20)}; base = {h: fw[h].mean() for h in fw}
        for nm, s in sig(c, v).items():
            idx = np.flatnonzero(s.fillna(False).values); last = -99
            for i in idx:
                if i - last < 10: continue
                last = i; rows.append((nm, c.index[i], *[fw[h].iloc[i] - base[h] for h in (5, 10, 20)]))
    T = pd.DataFrame(rows, columns=["rule", "t", "e5", "e10", "e20"]).dropna(); print(f"{lab}: {len(files)} markets")
    for nm, g in T.groupby("rule", sort=False):
        out = f"  {nm:20s}"
        for hn, hh in (("early", g[g.t < split]), ("late", g[g.t >= split])):
            out += f" | {hn} n{len(hh):5d}"
            for e in ("e5", "e10", "e20"):
                mm = hh.groupby(hh.t.dt.to_period("M"))[e].mean(); out += f" {e[1:]}d {hh[e].mean() * 100:+.2f}% (t {mm.mean() / mm.std() * len(mm) ** .5:+.1f})"
        print(out, flush=True)
study(sorted(glob.glob("data_binance/daily/*_1d.csv.gz")), load_coin, "2023", "CRYPTO (30 coins)")
st = [f for f in sorted(glob.glob("data_stocks/*.csv.gz")) if ".L." not in os.path.basename(f)]
study(st, load_stock, "2019", "US STOCKS (survivors)")
