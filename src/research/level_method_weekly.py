"""Doc 424 - Programme 1: second mechanical version of the structure-and-levels approach (follows doc 423). Rules fixed before the run.
WHAT CHANGES from the first copy, each taken from his own posts (doc 422/423): levels come from the WEEKLY chart and are few; events are judged on the
WEEKLY CLOSE ("all eyes on the weekly close"; "weekly still bearish below $49k"); VOLUME is the confirmation ("highest weekly volume in years";
"volume starting to come in"; "would like to see more volume").
DATA: daily bars made into weeks (crypto weeks end Sunday, index weeks Friday). Crypto: Binance 10 coins 2020-Nov 2026 with volume, plus BTC 2014-19
(data_daily/BTC.csv). Indices: the 16 in data_daily, 2000-2026 (volume not used: unreliable for indices).
DEFINITIONS (known at the weekly close):
 TREND    down if weekly close < 11-week EMA and the EMA is lower than 4 weeks ago; up if the mirror.
 LEVELS   weekly swing lows / highs: lowest low (highest high) of the 3 weeks either side, confirmed 3 weeks later, from the last 104 weeks.
          Support = nearest such low below last week's close; resistance = nearest such high above it.
 EVENTS   LOSS weekly close below support (first time) | RECLAIM weekly close back above a level lost in the previous 8 weeks
          BREAK weekly close above resistance (first time) | FAILED weekly close back below a resistance broken in the previous 8 weeks
 VOLUME   event week's volume above 1.5 x the average of the previous 20 weeks = "on volume" (crypto only).
SCORE  move over the next 1, 2 and 4 weeks, entered at the close of the first day AFTER the weekly close, against all weeks in the class; signed so
 positive = the expected way (down after LOSS and FAILED, up after RECLAIM and BREAK); t across years; years right; 2024-26 alone; split with / against
 trend and on / off volume.
WORKING = expected-direction edge with t across years above 3, right in two-thirds of years, positive in 2024-26. 4 events x cuts x 2 classes: t above 3.
Uncosted. Weekly events are few, so thin cells (under 40 events) are reported but cannot pass. Not final until independently rebuilt."""
import glob, numpy as np, pandas as pd
def weekly(d, rule):
    agg = {"open": "first", "high": "max", "low": "min", "close": "last"}
    if "vol" in d: agg["vol"] = "sum"
    return d.resample(rule).agg(agg).dropna(subset=["close"])
def events(d, rule):
    w = weekly(d, rule); c, h, l = w.close.values, w.high, w.low; n = len(w); ema = w.close.ewm(span=11, adjust=False).mean()
    tr = np.where((w.close < ema) & (ema < ema.shift(4)), -1, np.where((w.close > ema) & (ema > ema.shift(4)), 1, 0))
    lows = [(i, l.iloc[i]) for i in np.where((l == l.rolling(7, center=True).min()).fillna(False))[0]]; highs = [(i, h.iloc[i]) for i in np.where((h == h.rolling(7, center=True).max()).fillna(False))[0]]
    E = {k: np.zeros(n, bool) for k in ("LOSS", "RECLAIM", "BREAK", "FAILED")}; lost = []; broke = []
    for i in range(60, n):
        pc = c[i - 1]; sup = [v for j, v in lows if i - 104 <= j <= i - 4 and v < pc]; res = [v for j, v in highs if i - 104 <= j <= i - 4 and v > pc]
        lost = [(j, v) for j, v in lost if i - j <= 8]; broke = [(j, v) for j, v in broke if i - j <= 8]
        if any(c[i] > v for j, v in lost): E["RECLAIM"][i] = True; lost = [(j, v) for j, v in lost if c[i] <= v]
        if any(c[i] < v for j, v in broke): E["FAILED"][i] = True; broke = [(j, v) for j, v in broke if c[i] >= v]
        if sup and c[i] < max(sup): E["LOSS"][i] = True; lost.append((i, max(sup)))
        if res and c[i] > min(res): E["BREAK"][i] = True; broke.append((i, min(res)))
    X = pd.DataFrame(E, index=w.index); X["trend"] = tr; X["hivol"] = (w.vol > 1.5 * w.vol.shift(1).rolling(20).mean()).values if "vol" in w else False
    dc = d.close
    for k, days in ((1, 7), (2, 14), (4, 28)):
        a = dc.reindex(dc.index.union(X.index + pd.Timedelta(days=1))).ffill().reindex(X.index + pd.Timedelta(days=1)).values
        b = dc.reindex(dc.index.union(X.index + pd.Timedelta(days=1 + days))).ffill().reindex(X.index + pd.Timedelta(days=1 + days)).values
        last = dc.index[-1]; ok = (X.index + pd.Timedelta(days=1 + days)) <= last; X[f"r{k}"] = np.where(ok, b / a - 1, np.nan)
    return X.iloc[60:]
def load_all():
    U = {"crypto": {}, "indices": {}}
    for f in sorted(glob.glob("data_binance/*USDT_5m.csv.gz")):
        x = pd.read_csv(f); x.index = pd.to_datetime(x.t, unit="ms"); d = x.resample("1D").agg({"o": "first", "h": "max", "l": "min", "c": "last", "v": "sum"}).dropna(); d.columns = ["open", "high", "low", "close", "vol"]
        U["crypto"][f.split("/")[-1].replace("USDT_5m.csv.gz", "")] = d
    b = pd.read_csv("data_daily/BTC.csv", index_col=0, parse_dates=True).rename(columns=str.lower); b.index = b.index.tz_localize(None) if b.index.tz is not None else b.index
    b = b.rename(columns={"volume": "vol"})[[c_ for c_ in ("open", "high", "low", "close", "vol") if c_ in b.rename(columns={"volume": "vol"}).columns]].dropna(subset=["close"])
    U["crypto"]["BTC_long"] = b[b.index < "2021-06-01"]
    for n_ in "AEX ASX CAC DAX DJI FTSE HSI IBEX KOSPI N225 NDX RUT SMI SPX STOXX50 TSX".split():
        d = pd.read_csv(f"data_daily/{n_}.csv", index_col=0, parse_dates=True).rename(columns=str.lower)[["open", "high", "low", "close"]].dropna(); d.index = d.index.tz_localize(None) if d.index.tz is not None else d.index; U["indices"][n_] = d
    return U
if __name__ == "__main__":
    U = load_all(); res = []; SIGN = {"LOSS": -1, "FAILED": -1, "RECLAIM": 1, "BREAK": 1}
    for cls, mk in U.items():
        Z = pd.concat([events(d, "W-SUN" if cls == "crypto" else "W-FRI").assign(mkt=n_) for n_, d in mk.items() if len(d) > 700]); Z.index.name = "date"; Z = Z.reset_index()
        if "BTC_long" in mk: Z = Z[~((Z.mkt == "BTC") & (Z.date < "2021-06-01"))]
        for ev, sg in SIGN.items():
            cuts = [("all", Z[ev]), ("with trend", Z[ev] & (Z.trend == sg)), ("against trend", Z[ev] & (Z.trend == -sg))]
            if cls == "crypto": cuts += [("on volume", Z[ev] & Z.hivol), ("no volume", Z[ev] & ~Z.hivol), ("with trend on volume", Z[ev] & (Z.trend == sg) & Z.hivol)]
            for lab, m in cuts:
                for k in (1, 2, 4):
                    y = Z.dropna(subset=[f"r{k}"]); x = y[m.reindex(y.index)]
                    if len(x) < 15: res.append(dict(cls=cls, event=ev, cut=lab, wks=k, n=len(x))); continue
                    ya = (sg * (x.groupby(x.date.dt.year)[f"r{k}"].mean() - y.groupby(y.date.dt.year)[f"r{k}"].mean())).dropna(); gap = sg * (x[f"r{k}"].mean() - y[f"r{k}"].mean())
                    t = ya.mean() / (ya.std() / len(ya) ** .5) if len(ya) > 2 else np.nan; rec = sg * (x[x.date.dt.year >= 2024][f"r{k}"].mean() - y[y.date.dt.year >= 2024][f"r{k}"].mean())
                    ok = bool(len(x) >= 40 and t > 3 and (ya > 0).mean() >= 2 / 3 and rec > 0)
                    res.append(dict(cls=cls, event=ev, cut=lab, wks=k, n=len(x), after=100 * x[f"r{k}"].mean(), allweeks=100 * y[f"r{k}"].mean(), expected_edge=100 * gap, t=t, yrs=f"{int((ya>0).sum())}/{len(ya)}", edge_2024_26=100 * rec, hit=100 * ((sg * x[f"r{k}"]) > 0).mean(), working=ok))
    R = pd.DataFrame(res); pd.set_option("display.width", 220); pd.set_option("display.max_rows", 300); print(R[R.wks == 2].round(2).to_string(index=False)); R.round(3).to_csv("runs/predict/level_method_weekly_scorecard.csv", index=False)
    print("WORKING:", R[R.working == True][["cls", "event", "cut", "wks", "n", "expected_edge", "t", "yrs"]].round(2).to_dict("records"))
