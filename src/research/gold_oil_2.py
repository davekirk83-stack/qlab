"""Doc 433 - gold and oil, second battery: short holds, time of day, calendar, events, carry. DK 22 Dec 13:29: "Needs much more study".
Rules fixed before the run. Funds GLD (2004-) and USO (2006-), also the Brent fund BNO (2010-), daily open/high/low/close, to 21 Dec 2026.
COST 5bp a round trip (IG gold spread about 1bp, oil about 3-4bp; 5bp covers both). One-night trades pay no meaningful financing. PERIODS 2006-12 / 2013-19 / 2020-26.
S1 NIGHT v DAY       close-to-open (the night, incl. Asia and London) v open-to-close (New York day), each market. (QuantifiedStrategies gold overnight.)
S2 DAY OF WEEK       close-to-close by weekday; oil on Wednesday (US inventory report 10:30 New York) open-to-close and the day after.
S3 DIPS              RSI(2) below 10 -> buy the close, sell the first close above the 5-day average or after 5 days (Connors). And RSI(4) below 25 / exit above 55.
S4 AFTER A BIG DAY   day's move beyond +-2 of its own 60-day standard deviations: next day and next 5 days (continuation or reversal).
S5 EVENTS            gold on Fed decision days (close before -> close of the day) and the day after; gold on US inflation-report days and the day after.
S6 TURN OF THE MONTH last trading day's close to the third trading day's close of the new month.
S7 OIL CARRY         proxy for the futures curve: the fund's 60-day return minus the front future's 60-day return (positive = near contracts dearer,
                     "backwardation", the fund earns the roll). Long oil only when positive (Fuertes-Miffre-Rallis; Erb-Harvey), else flat.
S8 GOLD AS A DOLLAR TRADE  gold the day after the dollar rose / fell (EUR/USD, data_daily), and the day after the S&P 500 fell more than 1%.
S9 EACH OTHER        gold the day after oil moved beyond +-2 sd; oil the day after gold moved beyond +-2 sd.
LEAD = net of cost positive in all three periods AND t across years above 2. A lead goes to the checker. First run only."""
import numpy as np, pandas as pd
def load(f):
    d = pd.read_csv(f"data_commod/{f}.csv", index_col=0, parse_dates=True).rename(columns=str.lower); a = d["adj close"] / d["close"]; d = pd.DataFrame({"o": d.open * a, "h": d.high * a, "l": d.low * a, "c": d["adj close"]}).dropna(); d = d[(d.c > 0) & (d.index < "2026-12-22")]; return d
M = {"gold": load("ETF_GLD"), "oil (WTI fund)": load("ETF_USO"), "oil (Brent fund)": load("ETF_BNO")}; per = lambda y: "2006-12" if y <= 2012 else "2013-19" if y <= 2019 else "2020-26"; C = 0.0005
def rsi(c, n):
    x = c.diff(); up = x.clip(lower=0).ewm(alpha=1 / n, adjust=False).mean(); dn = (-x.clip(upper=0)).ewm(alpha=1 / n, adjust=False).mean(); return 100 - 100 / (1 + up / dn.replace(0, np.nan))
def line(lab, r, cost=C, base=None):
    r = r.dropna(); r = r[r.index >= "2006-05-01"] - cost
    if len(r) < 20: return print(f"  {lab:58s} n {len(r)}")
    ya = r.groupby(r.index.year).mean(); t = ya.mean() / (ya.std() / len(ya) ** .5); pp = " ".join(f"{k} {1e4*v:+.0f}" for k, v in r.groupby(r.index.year.map(per)).mean().items()); ok = (r.groupby(r.index.year.map(per)).mean() > 0).all() and t > 2
    print(f"  {lab:58s} n {len(r):5d} net {1e4*r.mean():+6.1f}bp win {100*(r>0).mean():3.0f}% t {t:+5.2f} yrs+ {(ya>0).sum()}/{len(ya)} | {pp}" + (f" | ordinary {1e4*base:+.1f}bp" if base is not None else "") + ("  <== LEAD" if ok else ""))
def trades(d, ent, ex, maxd):
    c = d.c.values; e = ent.fillna(False).values; x = ex.fillna(False).values; out = {}; i = 0; n = len(c)
    while i < n - 1:
        if e[i]:
            j = i + 1
            while j < n - 1 and not x[j] and j - i < maxd: j += 1
            out[d.index[i]] = c[j] / c[i] - 1; i = j
        else: i += 1
    return pd.Series(out, dtype=float)
fomc = pd.to_datetime([l.split()[0] for l in open("runs/fomc_dates.txt") if l.strip() and not l.startswith("#") and "(U)" not in l]); cpi = pd.to_datetime(open("data_cpi_dates.txt").read().split())
eur = pd.read_csv("data_daily/EURUSD.csv", index_col=0); eur.index = pd.to_datetime(eur.index, utc=True).tz_localize(None).normalize(); usd = -eur.close.pct_change(); spx = pd.read_csv("data_daily/SPX.csv", index_col=0); spx.index = pd.to_datetime(spx.index, utc=True).tz_localize(None).normalize(); spr = spx.close.pct_change()
for nm, d in M.items():
    print("==", nm); r = d.c.pct_change(); night = d.o / d.c.shift(1) - 1; day = d.c / d.o - 1; nxt = r.shift(-1); z = r / r.rolling(60).std().shift(1); f5 = d.c.shift(-5) / d.c - 1; base1 = r[r.index >= "2006-05-01"].mean(); base5 = f5[f5.index >= "2006-05-01"].mean()
    print(" S1"); line("night (close to open), every night", night); line("day (open to close), every day", day)
    print(" S2"); [line(f"{'Mon Tue Wed Thu Fri'.split()[k]} close to close", r[r.index.dayofweek == k]) for k in range(5)]
    if "oil" in nm: line("Wednesday open to close (inventory day)", day[day.index.dayofweek == 2]); line("Thursday close to close after a Wednesday rise", r[(r.index.dayofweek == 3) & (r.shift(1) > 0)]); line("Thursday close to close after a Wednesday fall", r[(r.index.dayofweek == 3) & (r.shift(1) < 0)])
    print(" S3"); line("RSI(2)<10, out above 5-day average or 5 days", trades(d, rsi(d.c, 2) < 10, d.c > d.c.rolling(5).mean(), 5)); line("RSI(4)<25, out RSI(4)>55 or 10 days", trades(d, rsi(d.c, 4) < 25, rsi(d.c, 4) > 55, 10))
    line("RSI(2)<10 only above the 200-day", trades(d, (rsi(d.c, 2) < 10) & (d.c > d.c.rolling(200).mean()), d.c > d.c.rolling(5).mean(), 5))
    print(" S4"); line("day after a fall beyond -2 sd", nxt[z < -2], base=base1); line("day after a rise beyond +2 sd", nxt[z > 2], base=base1); line("5 days after a fall beyond -2 sd", f5[z < -2], base=base5); line("5 days after a rise beyond +2 sd", f5[z > 2], base=base5)
    if nm == "gold":
        print(" S5"); line("Fed decision day", r[r.index.isin(fomc)], base=base1); line("day after Fed decision", r[r.index.isin(fomc + pd.offsets.BDay(1))], base=base1); line("day before Fed decision", r[r.index.isin(fomc - pd.offsets.BDay(1))], base=base1)
        line("inflation-report day (2016-)", r[r.index.isin(cpi)], base=base1); line("day after inflation report", r[r.index.isin(cpi + pd.offsets.BDay(1))], base=base1)
        print(" S8"); u = usd.reindex(d.index); line("day after the dollar rose", nxt[u > 0], base=base1); line("day after the dollar fell", nxt[u < 0], base=base1); line("day after the dollar rose more than 0.5%", nxt[u > 0.005], base=base1); line("day after the dollar fell more than 0.5%", nxt[u < -0.005], base=base1)
        s = spr.reindex(d.index); line("day after the S&P fell more than 1%", nxt[s < -0.01], base=base1); line("night after the S&P fell more than 1%", night.shift(-1)[s < -0.01]); line("5 days after the S&P fell more than 2%", f5[s < -0.02], base=base5)
    print(" S6"); me = pd.Series(d.index.to_period("M"), index=d.index); last = me != me.shift(-1); tom = (d.c.shift(-3) / d.c - 1)[last]; line("turn of month (last close to 3rd close)", tom, base=3 * base1)
M2 = M["oil (WTI fund)"]; fut = pd.read_csv("data_commod/WTI.csv", index_col=0, parse_dates=True)["Close"]; fut = fut[fut > 0].reindex(M2.index).ffill(); carry = (M2.c / M2.c.shift(60) - 1) - (fut / fut.shift(60) - 1); r = M2.c.pct_change()
print("== S7 oil carry (WTI fund)"); line("oil next day when the curve pays (carry proxy > 0)", r.shift(-1)[carry > 0], cost=0); line("oil next day when the curve costs (carry proxy < 0)", r.shift(-1)[carry < 0], cost=0); print(f"  share of days the curve paid: {100*(carry>0).mean():.0f}%; now {'pays' if carry.iloc[-1] > 0 else 'costs'} ({100*carry.iloc[-1]:+.1f}% over 60 days)")
pos = (carry > 0).astype(float); rr = pos.shift(1) * r - pos.diff().abs().shift(1).fillna(0) * C / 2; rr = rr[rr.index >= "2006-09-01"]; ya = rr.groupby(rr.index.year).sum(); cum = rr.cumsum()
print(f"  long oil only when the curve pays: {100*ya.mean():+.1f}%/yr t {ya.mean()/(ya.std()/len(ya)**.5):+.2f} yrs+ {(ya>0).sum()}/{len(ya)} worst fall {100*(cum-cum.cummax()).min():+.0f}% | " + " ".join(f"{k} {100*v:+.1f}%/yr" for k, v in rr.groupby(rr.index.year.map(per)).apply(lambda x: x.sum() / x.index.year.nunique()).items()))
print("== S9 each other"); g, o = M["gold"].c.pct_change(), M["oil (WTI fund)"].c.pct_change(); zg = g / g.rolling(60).std().shift(1); zo = o / o.rolling(60).std().shift(1); ix = g.index.intersection(o.index)
line("gold the day after oil fell beyond -2 sd", g.shift(-1).reindex(ix)[zo.reindex(ix) < -2]); line("gold the day after oil rose beyond +2 sd", g.shift(-1).reindex(ix)[zo.reindex(ix) > 2]); line("oil the day after gold fell beyond -2 sd", o.shift(-1).reindex(ix)[zg.reindex(ix) < -2]); line("oil the day after gold rose beyond +2 sd", o.shift(-1).reindex(ix)[zg.reindex(ix) > 2])
