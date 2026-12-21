"""Doc 407 - a system for predicting moves on any commodity, stock or crypto: first build and its honest scorecard.
DK 21 Dec 16:51 (Barbados): "I want to create a system for predicting moves on any commodity or stock or crypto".
WHAT THE EARLIER STUDIES TAUGHT (docs 282, 401-406): (1) one market at a time there are too few independent months to tell a real indicator from a lucky
one; (2) classes behave differently - stocks bounce after fear, Bitcoin runs when overbought; (3) what worked in one decade can reverse in the next, so
the system must keep re-learning from recent years (DK: "the last 20 years, or even 5"); (4) an optimiser picking a handful of rules overfits, plain
weighted votes do better. So the system is built this way:
 - ONE READING ENGINE for any market with daily open/high/low/close: the same 20 scale-free measurements for everything (momentum over 1 week to 1 year,
   distance from the 20/50/200-day averages, RSI 2 and 14, Bollinger position, place in the year's range, fall from the year's high, volatility now against
   the year, where the day closed in its range, and the general market: S&P 500 trend, 3-month S&P move, VIX).
 - LEARNS BY CLASS, NOT BY MARKET: all US shares together, all stock indices together, all commodities together, all coins together - hundreds of markets
   give the statistical weight one market lacks. A market it has never seen gets a prediction from its class.
 - KEEPS RE-LEARNING: at each new year it is re-fitted on the trailing window only (5 years, and separately 20 years) and then predicts the year ahead,
   which it has not seen. Every figure below is from those unseen years.
 - PREDICTS the move over the next 5 and 20 trading days in units of the market's own volatility, so "a big move" means the same for cocoa and for Apple.
 - Model: ridge regression (every measurement weighted, none thrown away). No hand-picked rules.
DATA: 498 US shares 2005- (today's index members: flatters the level of share returns, not the ranking of predictions); 16 stock indices 2000-; 30
commodity futures 2000- (continuous front contracts, NOT roll-adjusted: a roll can add a false jump; commodity results are provisional until that is
fixed); 10 coins (Bitcoin 2014-, Ether 2017-, eight Binance coins 2020-).
SCORECARD on unseen years, per class, horizon and window: IC = correlation of prediction with what happened (date-clustered t); the market's move after
the system's most bullish fifth and most bearish fifth of calls, with how often it rose; whether calls beat "it will go up" (the base rate); IC year by
year; and the last five years alone.
USEFUL = on unseen years the bullish fifth beats the bearish fifth with a date-clustered t above 3 AND in at least two-thirds of the years. This is a
first build: the scorecard decides which classes and horizons it can be trusted on, and where it cannot it says so."""
import glob, numpy as np, pandas as pd
from sklearn.linear_model import Ridge
def feats(d, ctx):
    c, h, l = d.close, d.high, d.low; lr = np.log(c).diff(); v = lr.rolling(20).std(); X = pd.DataFrame(index=d.index)
    for n in (5, 20, 60, 120, 250): X[f"mom{n}"] = (np.log(c) - np.log(c.shift(n))) / (v * np.sqrt(n))
    for n in (20, 50, 200): X[f"dma{n}"] = np.log(c / c.rolling(n).mean()) / (v * np.sqrt(n))
    def rsi(n):
        x = c.diff(); u = x.clip(lower=0).ewm(alpha=1 / n, adjust=False).mean(); dn = (-x.clip(upper=0)).ewm(alpha=1 / n, adjust=False).mean(); return (100 - 100 / (1 + u / dn.replace(0, np.nan)) - 50) / 50
    X["rsi2"] = rsi(2); X["rsi14"] = rsi(14); X["bbz"] = (c - c.rolling(20).mean()) / c.rolling(20).std(ddof=0).replace(0, np.nan)
    hi, lo = c.rolling(250).max(), c.rolling(250).min(); X["rangepos"] = (c - lo) / (hi - lo).replace(0, np.nan) - 0.5; X["dd"] = np.log(c / hi) / (v * np.sqrt(250))
    X["volratio"] = np.log(v / lr.rolling(250).std()); X["ibs"] = ((c - l) / (h - l).replace(0, np.nan) - 0.5).fillna(0.0)
    X["d1"] = lr / v; cx = ctx.reindex(d.index.union(ctx.index)).ffill().reindex(d.index).shift(1)
    for k in cx: X[k] = cx[k]
    Y = pd.DataFrame({f"y{hh}": ((np.log(c.shift(-hh)) - np.log(c)) / (v * np.sqrt(hh))).clip(-5, 5) for hh in (5, 20)}, index=d.index); R = pd.DataFrame({f"r{hh}": c.shift(-hh) / c - 1 for hh in (5, 20)}, index=d.index)
    return pd.concat([X.clip(-6, 6), Y, R], axis=1)
def idx(f):
    d = pd.read_csv(f, index_col=0); d.index = pd.to_datetime(d.index, utc=True).tz_localize(None).normalize(); return d[~d.index.duplicated()].dropna(subset=["close"]).astype(float)
def universe():
    spx = idx("data_daily/SPX.csv").close; vix = idx("data_daily/VIX.csv").close; lv = np.log(spx).diff().rolling(20).std()
    ctx = pd.DataFrame({"m_trend": np.log(spx / spx.rolling(200).mean()) / (lv * np.sqrt(200)), "m_mom60": (np.log(spx) - np.log(spx.shift(60))) / (lv * np.sqrt(60)), "m_vix": np.log(vix.reindex(spx.index).ffill() / 20)}).clip(-6, 6)
    U = {"indices": {}, "shares": {}, "commodities": {}, "crypto": {}}
    for n in ["AEX", "ASX", "CAC", "DAX", "DJI", "FTSE", "HSI", "IBEX", "KOSPI", "N225", "NDX", "RUT", "SMI", "SPX", "STOXX50", "TSX"]: U["indices"][n] = idx(f"data_daily/{n}.csv")
    for f in sorted(glob.glob("data_stocks/*.csv.gz")):
        if ".L." in f: continue
        d = pd.read_csv(f); d.columns = [k.lower() for k in d.columns]; d.index = pd.to_datetime(d["date"]); d = d[["open", "high", "low", "close"]].dropna()
        if len(d) > 600 and (d.close > 0).all(): U["shares"][f.split("/")[-1].replace(".csv.gz", "")] = d
    for f in sorted(glob.glob("data_commod/*.csv")):
        n = f.split("/")[-1].replace(".csv", "")
        if n.startswith("ETF_"): continue
        d = pd.read_csv(f, index_col=0, parse_dates=True).rename(columns=str.lower)[["open", "high", "low", "close"]].apply(pd.to_numeric, errors="coerce").dropna(); d = d[(d.close > 0) & (d.index >= "2000-01-01")]
        if len(d) > 600: U["commodities"][n] = d
    U["crypto"]["BTC"] = idx("data_daily/BTC.csv"); U["crypto"]["ETH"] = idx("data_daily/ETH.csv")
    for f in sorted(glob.glob("data_binance/*USDT_5m.csv.gz")):
        n = f.split("/")[-1].replace("USDT_5m.csv.gz", "")
        if n in ("BTC", "ETH"): continue
        x = pd.read_csv(f); x.index = pd.to_datetime(x.t, unit="ms"); U["crypto"][n] = x.resample("1D").agg({"o": "first", "h": "max", "l": "min", "c": "last"}).dropna().rename(columns={"o": "open", "h": "high", "l": "low", "c": "close"})
    return U, ctx
def clustered(x, dates):
    m = pd.Series(x.values, index=pd.to_datetime(dates.values)).groupby(pd.Grouper(freq="ME")).mean().dropna(); return m.mean() / m.std() * np.sqrt(len(m)) if len(m) > 3 and m.std() > 0 else 0.0
if __name__ == "__main__":
    U, ctx = universe(); out = []; preds = []
    for cls, mk in U.items():
        P = pd.concat([feats(d, ctx).assign(mkt=n) for n, d in mk.items()]).reset_index(names="date"); fcols = [k for k in P.columns if k not in ("date", "mkt", "y5", "y20", "r5", "r20")]
        P = P.dropna(subset=fcols); y0 = int(P.date.dt.year.min()); print(f"\n================ {cls.upper()}: {len(mk)} markets, {len(P):,} market-days, {P.date.min().date()} to {P.date.max().date()} ================", flush=True)
        for hh in (5, 20):
            for win in (5, 20):
                rows = []
                for yr in range(y0 + 3, int(P.date.dt.year.max()) + 1):
                    te = P[P.date.dt.year == yr]; lo = pd.Timestamp(f"{yr-win}-01-01"); hi_ = pd.Timestamp(f"{yr}-01-01") - pd.Timedelta(days=int(hh * 1.6) + 2)
                    tr = P[(P.date >= lo) & (P.date < hi_)].dropna(subset=[f"y{hh}"]); tr = tr.iloc[::(3 if cls == "shares" else 1)]
                    if len(tr) < 1500 or not len(te): continue
                    mu, sd = tr[fcols].mean(), tr[fcols].std().replace(0, 1); m = Ridge(alpha=len(tr) * 0.05).fit((tr[fcols] - mu) / sd, tr[f"y{hh}"]); rows.append(te[["date", "mkt", f"y{hh}", f"r{hh}"]].assign(pred=m.predict((te[fcols] - mu) / sd)))
                if not rows: continue
                Z = pd.concat(rows).dropna(subset=[f"y{hh}"]); Z["yr"] = Z.date.dt.year; y, r = Z[f"y{hh}"], Z[f"r{hh}"]
                ic = np.corrcoef(Z.pred, y)[0, 1]; icy = Z.groupby("yr").apply(lambda g: np.corrcoef(g.pred, g[f"y{hh}"])[0, 1] if len(g) > 50 else np.nan).dropna()
                q = Z.groupby("yr").pred.transform(lambda s: pd.qcut(s.rank(method="first"), 5, labels=False)); top, bot = Z[q == 4], Z[q == 0]
                dm = Z.assign(k=q).groupby(["date", "k"])[f"r{hh}"].mean().unstack(); sp = (dm[4] - dm[0]).dropna(); tsp = clustered(sp, pd.Series(sp.index)); spy = sp.groupby(sp.index.year).mean()
                acc = ((Z.pred - Z.groupby("yr").pred.transform("median") > 0) == (r > 0)).mean(); last5 = Z[Z.yr >= Z.yr.max() - 4]; q5 = q[last5.index]
                useful = tsp > 3 and (spy > 0).mean() >= 2 / 3
                print(f" next {hh:2d} days, {win:2d}-year memory | unseen {int(Z.yr.min())}-{int(Z.yr.max())}, {len(Z):,} calls | IC {ic:+.3f} (years positive {int((icy>0).sum())}/{len(icy)}) | most bullish fifth: {100*top[f'r{hh}'].mean():+.2f}% (up {100*(top[f'r{hh}']>0).mean():.0f}%) | most bearish fifth: {100*bot[f'r{hh}'].mean():+.2f}% (up {100*(bot[f'r{hh}']>0).mean():.0f}%) | all calls: {100*r.mean():+.2f}% (up {100*(r>0).mean():.0f}%) | spread t {tsp:+.1f}, years right {int((spy>0).sum())}/{len(spy)} | last 5 yrs: bullish {100*last5[q5==4][f'r{hh}'].mean():+.2f}% v bearish {100*last5[q5==0][f'r{hh}'].mean():+.2f}% | USEFUL: {useful}", flush=True)
                out.append(dict(cls=cls, horizon=hh, memory=win, ic=ic, bull=top[f"r{hh}"].mean(), bear=bot[f"r{hh}"].mean(), base=r.mean(), t=tsp, years=f"{int((spy>0).sum())}/{len(spy)}", useful=useful))
                if win == 5: preds.append(Z.assign(cls=cls, horizon=hh)[["cls", "horizon", "date", "mkt", "pred", f"r{hh}"]].rename(columns={f"r{hh}": "r"}))
                if hh == 20 and win == 5:
                    mu, sd = tr[fcols].mean(), tr[fcols].std().replace(0, 1); w = pd.Series(m.coef_, index=fcols).sort_values(); print("      what the latest fit leans on (most bearish to most bullish weight): " + ", ".join(f"{k} {v:+.3f}" for k, v in pd.concat([w.head(4), w.tail(4)]).items()))
    pd.DataFrame(out).to_csv("runs/research/predict_system_scorecard.csv", index=False); pd.concat(preds).to_csv("runs/research/predict_system_calls.csv.gz", index=False)
