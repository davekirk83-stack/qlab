"""Doc 442 - three more "if this happens, do that at once" candidates (DK 22 Dec 2026 18:16 "Do all of it"). Event lists fixed before looking at prices.
A  A MAJOR BANK FAILS OR IS RESCUED (first trading day the market could react):
   1998-09-24 LTCM rescue | 2007-08-09 BNP freezes funds | 2007-09-14 run on Northern Rock | 2008-03-17 Bear Stearns sold (weekend) | 2008-07-14 IndyMac
   fails (weekend); Fannie/Freddie backstop | 2008-09-15 Lehman files | 2008-09-29 Wachovia sold, bail-out bill voted down | 2011-10-31 MF Global |
   2023-03-10 Silicon Valley Bank seized | 2023-03-13 Signature closed, deposits guaranteed (weekend) | 2023-03-20 Credit Suisse taken over (weekend) |
   2023-05-01 First Republic seized.
B  AN EMERGENCY (UNSCHEDULED) FED RATE CUT: 1998-10-15 | 2001-01-03 | 2001-04-18 | 2001-09-17 | 2007-08-17 (discount rate) | 2008-01-22 | 2008-10-08
   (co-ordinated) | 2020-03-03 | 2020-03-16 (Sunday cut to zero).
C  A LARGE CRYPTO EXCHANGE, LENDER OR STABLECOIN FAILS OR IS HACKED: 2016-08-02 Bitfinex hack | 2018-01-26 Coincheck hack | 2019-05-08 Binance hack |
   2022-05-09 Terra dollar loses its peg | 2022-06-13 Celsius freezes withdrawals | 2022-11-08 FTX run, Binance "rescue" | 2023-03-11 USD Coin loses its
   peg (Silicon Valley Bank) | 2025-02-21 Bybit hack.  (Mt Gox, February 2014, is before our Bitcoin file starts.)
DATA daily: S&P 500, US 10-year and 2-year yields (FRED), gold fund GLD (2004-), Brent spot; Bitcoin and Ether (data_daily).
MEASURE the move on the day, then from that day's close over 1, 5, 20 and 60 trading days (calendar days for crypto); yields as changes in bp.
A read to decide which contingencies earn a rule; no pass mark. Small lists: every row is shown."""
import numpy as np, pandas as pd
def fred(n): d = pd.read_csv(f"data_risk/{n}.csv"); d.columns = ["date", "v"]; d["date"] = pd.to_datetime(d.date); return pd.to_numeric(d.set_index("date").v, errors="coerce").dropna()
def dly(n): d = pd.read_csv(f"data_daily/{n}.csv", index_col=0); d.index = pd.to_datetime(d.index, utc=True).tz_localize(None).normalize(); return d[~d.index.duplicated()].close.astype(float).dropna()
S, Y10, Y2, B, BTC, ETH = dly("SPX"), fred("DGS10"), fred("DGS2"), fred("DCOILBRENTEU"), dly("BTC"), dly("ETH"); B = B[B > 0]; G = pd.read_csv("data_commod/ETF_GLD.csv", index_col=0, parse_dates=True)["Adj Close"].dropna()
def mv(p, d, k, bp=False):
    i = p.index.searchsorted(pd.Timestamp(d))
    if i >= len(p) or i + k >= len(p) or i == 0 or (p.index[i] - pd.Timestamp(d)).days > 5: return np.nan
    a = p.iloc[i - 1] if k == 0 else p.iloc[i]; b = p.iloc[i + k]; return round(100 * (b - a)) if bp else round(100 * (b / a - 1), 1)
def table(title, EV, cols, ks=((0, "day"), (1, "1d"), (5, "5d"), (20, "20d"), (60, "60d"))):
    rows = [dict(event=n, day=d, **{f"{nm} {lab}": mv(p, d, k, bp) for nm, p, bp in cols for k, lab in ks}) for n, d in EV]; T = pd.DataFrame(rows); pd.set_option("display.width", 260); pd.set_option("display.max_columns", 40); print("==", title)
    for nm, p, bp in cols:
        c = [f"{nm} {lab}" for _, lab in ks]; print(T[["event", "day"] + c].to_string(index=False)); print("   " + " | ".join(f"{x.split()[-1]} avg {T[x].mean():+.1f} med {T[x].median():+.1f} {'down' if True else ''} {int((T[x]<0).sum())}/{T[x].notna().sum()}" for x in c) + ("  (bp)" if bp else "  (%)"))
    return T
A = [("LTCM rescue", "1998-09-24"), ("BNP freezes funds", "2007-08-09"), ("Northern Rock run", "2007-09-14"), ("Bear Stearns sold", "2008-03-17"), ("IndyMac; Fannie/Freddie", "2008-07-14"), ("Lehman", "2008-09-15"), ("Wachovia; bail-out voted down", "2008-09-29"), ("MF Global", "2011-10-31"), ("Silicon Valley Bank", "2023-03-10"), ("Signature; deposits guaranteed", "2023-03-13"), ("Credit Suisse", "2023-03-20"), ("First Republic", "2023-05-01")]
Bc = [("1998-10-15", "1998-10-15"), ("2001-01-03", "2001-01-03"), ("2001-04-18", "2001-04-18"), ("2001-09-17", "2001-09-17"), ("2007-08-17 discount", "2007-08-17"), ("2008-01-22", "2008-01-22"), ("2008-10-08 co-ordinated", "2008-10-08"), ("2020-03-03", "2020-03-03"), ("2020-03-16 to zero", "2020-03-16")]
C = [("Bitfinex hack", "2016-08-02"), ("Coincheck hack", "2018-01-26"), ("Binance hack", "2019-05-08"), ("Terra peg breaks", "2022-05-09"), ("Celsius freezes", "2022-06-13"), ("FTX run", "2022-11-08"), ("USD Coin peg (SVB)", "2023-03-11"), ("Bybit hack", "2025-02-21")]
table("A bank failures", A, [("S&P", S, False), ("2yr_bp", Y2, True), ("10yr_bp", Y10, True), ("gold", G, False)])
table("B emergency Fed cuts", Bc, [("S&P", S, False), ("2yr_bp", Y2, True), ("gold", G, False)])
table("C crypto failures", C, [("BTC", BTC, False), ("ETH", ETH, False)])
print("ordinary: S&P 5d", round(100 * (S.shift(-5) / S - 1)["1998":].mean(), 2), "20d", round(100 * (S.shift(-20) / S - 1)["1998":].mean(), 2), "60d", round(100 * (S.shift(-60) / S - 1)["1998":].mean(), 2), "| BTC 5d", round(100 * (BTC.shift(-5) / BTC - 1)["2016":].mean(), 2), "20d", round(100 * (BTC.shift(-20) / BTC - 1)["2016":].mean(), 2), "60d", round(100 * (BTC.shift(-60) / BTC - 1)["2016":].mean(), 2))
