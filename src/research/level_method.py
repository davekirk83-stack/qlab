"""Doc 423 - Programme 1: a first mechanical version of the structure-and-levels method Nebraskangooner actually uses (doc 422), tested on history.
DK 22 Dec: "I would be careful discounting Nebraskan's work" / "He's far better than we are - at least for Crypto" / "Keep at the work".
This is NOT his method (his levels are drawn by eye across weekly and monthly charts, with volume and judgement); it is the simplest honest mechanical
reading of what his posts of 14 Nov-21 Dec show him doing, so that we learn which parts carry the weight. Rules fixed before the run.
DATA: daily bars. Crypto: Binance 10 coins (5-minute bars to daily, 2020-Nov 2026) and BTC long history (data_daily/BTC.csv). Stock indices: the 16 in
data_daily (2000-2026), to see whether it is all-purpose or crypto-specific.
DEFINITIONS (all known at the daily close):
 TREND   down if close < 11-day EMA and the EMA is lower than 5 days ago; up if the mirror; else flat.   (He cites the 11 EMA.)
 LEVELS  swing lows / highs: a day's low (high) that is the lowest (highest) of the 5 days either side, confirmed 5 days later, from the last 250 days.
         Support = nearest swing low below yesterday's close; resistance = nearest swing high above yesterday's close.
 EVENTS  LOSS     close below support for the first time (yesterday's close was above it).
         RECLAIM  close back above a level that was lost within the previous 10 days.
         BREAK    close above resistance for the first time.          FAILED  close back below a resistance broken within the previous 10 days.
         FLIP     in the 10 days after a LOSS, a day whose high reaches the lost level but which closes below it (broken support acting as resistance).
SCORE  move over the next 3, 5 and 10 days from the NEXT day's close (one-day delay), against all days in the same asset class; t across years; years
 the sign held; each event also split by TREND (with-trend v against-trend), because "don't fight strong trends" is the heart of his week.
 Signed so that positive = the move went the way the method expects (down after LOSS, FLIP, FAILED; up after RECLAIM, BREAK).
WORKING = with-trend version: expected-direction edge over all days, t across years above 3, right in two-thirds of years, and positive in 2024-26.
 5 events x 2 classes; t above 3 allows for that. Uncosted (prediction layer). Not final until rebuilt by the independent checker."""
import glob, numpy as np, pandas as pd
def events(d):
    c, h, l = d.close, d.high, d.low; n = len(d); ema = c.ewm(span=11, adjust=False).mean()
    tr = np.where((c < ema) & (ema < ema.shift(5)), -1, np.where((c > ema) & (ema > ema.shift(5)), 1, 0))
    lo5 = (l == l.rolling(11, center=True).min()); hi5 = (h == h.rolling(11, center=True).max())
    lows = [(i, l.iloc[i]) for i in np.where(lo5.fillna(False))[0]]; highs = [(i, h.iloc[i]) for i in np.where(hi5.fillna(False))[0]]
    E = {k: np.zeros(n, bool) for k in ("LOSS", "RECLAIM", "BREAK", "FAILED", "FLIP")}; lost = []; broke = []; cv = c.values; hv = h.values
    for i in range(260, n):
        pc = cv[i - 1]; sup = [v for j, v in lows if i - 250 <= j <= i - 6 and v < pc]; res = [v for j, v in highs if i - 250 <= j <= i - 6 and v > pc]
        lost = [(j, v) for j, v in lost if i - j <= 10]; broke = [(j, v) for j, v in broke if i - j <= 10]
        if any(cv[i] > v for j, v in lost): E["RECLAIM"][i] = True; lost = [(j, v) for j, v in lost if cv[i] <= v]
        elif any(hv[i] >= v and cv[i] < v for j, v in lost if j < i): E["FLIP"][i] = True
        if any(cv[i] < v for j, v in broke): E["FAILED"][i] = True; broke = [(j, v) for j, v in broke if cv[i] >= v]
        if sup and cv[i] < max(sup): E["LOSS"][i] = True; lost.append((i, max(sup)))
        if res and cv[i] > min(res): E["BREAK"][i] = True; broke.append((i, min(res)))
    X = pd.DataFrame(E, index=d.index); X["trend"] = tr
    for k in (3, 5, 10): X[f"r{k}"] = c.shift(-1 - k) / c.shift(-1) - 1
    X.iloc[:260, :5] = False; return X
def load_all():
    U = {"crypto": {}, "indices": {}}
    for f in sorted(glob.glob("data_binance/*USDT_5m.csv.gz")):
        x = pd.read_csv(f); x.index = pd.to_datetime(x.t, unit="ms"); d = x.resample("1D").agg({"o": "first", "h": "max", "l": "min", "c": "last"}).dropna(); d.columns = ["open", "high", "low", "close"]
        U["crypto"][f.split("/")[-1].replace("USDT_5m.csv.gz", "")] = d
    b = pd.read_csv("data_daily/BTC.csv", index_col=0, parse_dates=True).rename(columns=str.lower)[["open", "high", "low", "close"]].dropna(); b.index = b.index.tz_localize(None) if b.index.tz is not None else b.index
    U["crypto"]["BTC_long"] = b[b.index < U["crypto"]["BTC"].index[260]]      # the years before the Binance file's first scored day, so BTC days are not counted twice
    for n_ in "AEX ASX CAC DAX DJI FTSE HSI IBEX KOSPI N225 NDX RUT SMI SPX STOXX50 TSX".split():
        d = pd.read_csv(f"data_daily/{n_}.csv", index_col=0, parse_dates=True).rename(columns=str.lower)[["open", "high", "low", "close"]].dropna(); d.index = d.index.tz_localize(None) if d.index.tz is not None else d.index; U["indices"][n_] = d
    return U
if __name__ == "__main__":
    U = load_all(); res = []; SIGN = {"LOSS": -1, "FLIP": -1, "FAILED": -1, "RECLAIM": 1, "BREAK": 1}
    for cls, mk in U.items():
        Z = pd.concat([events(d).assign(mkt=n_) for n_, d in mk.items() if len(d) > 400]); Z.index.name = "date"; Z = Z.reset_index(); Z = Z[Z.date.groupby(Z.mkt).rank() > 260]
        for ev, sg in SIGN.items():
            for lab, m in (("all", Z[ev]), ("with trend", Z[ev] & (Z.trend == sg)), ("against trend", Z[ev] & (Z.trend == -sg))):
                for k in (3, 5, 10):
                    y = Z.dropna(subset=[f"r{k}"]); x = y[m.reindex(y.index)]
                    if len(x) < 40: res.append(dict(cls=cls, event=ev, cut=lab, h=k, n=len(x))); continue
                    ya = (sg * (x.groupby(x.date.dt.year)[f"r{k}"].mean() - y.groupby(y.date.dt.year)[f"r{k}"].mean())).dropna(); gap = sg * (x[f"r{k}"].mean() - y[f"r{k}"].mean())
                    t = ya.mean() / (ya.std() / len(ya) ** .5) if len(ya) > 2 else np.nan; rec = sg * (x[x.date.dt.year >= 2024][f"r{k}"].mean() - y[y.date.dt.year >= 2024][f"r{k}"].mean())
                    ok = bool(lab == "with trend" and t > 3 and (ya > 0).mean() >= 2 / 3 and rec > 0)
                    res.append(dict(cls=cls, event=ev, cut=lab, h=k, n=len(x), after=100 * x[f"r{k}"].mean(), alldays=100 * y[f"r{k}"].mean(), expected_edge=100 * gap, t=t, yrs=f"{int((ya>0).sum())}/{len(ya)}", edge_2024_26=100 * rec, hit=100 * ((sg * x[f"r{k}"]) > 0).mean(), working=ok))
    R = pd.DataFrame(res); pd.set_option("display.width", 220); pd.set_option("display.max_rows", 200); print(R[R.h == 5].round(2).to_string(index=False)); R.round(3).to_csv("runs/predict/level_method_scorecard.csv", index=False)
    print("WORKING:", R[R.working == True][["cls", "event", "h", "expected_edge", "t", "yrs"]].round(2).to_dict("records"))
