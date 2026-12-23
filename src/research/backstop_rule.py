"""Doc 445 - "when something breaks, is it caught?" The backstop rule on a list fixed in advance. Follows doc 442. Rules fixed before the run.
CLASSIFICATION, decided from what was public BY THE CLOSE of the first trading day the market could react (not from what happened later):
 B (backstopped) = by that close an official body had announced that depositors or creditors would be made whole, a funded takeover, a rescue loan, or
   emergency liquidity aimed at the failure.   N (not) = bankruptcy, seizure with losses left open, a bail-in, or a refusal to rescue.   M = mixed, shown, not scored.
EVENTS (banks and financial plumbing; the classification is mine from memory of the public record - the checker is asked to audit every label):
 B 1984-05-17 Continental Illinois, all deposits guaranteed | N 1990-02-13 Drexel files | B 1991-01-07 Bank of New England seized, all deposits covered |
 N 1995-02-27 Barings fails, no rescue | B 1998-09-24 LTCM, Fed-organised rescue | B 2007-08-09 BNP freezes funds, ECB lends 95bn that day |
 B 2007-09-14 Northern Rock, Bank of England support | B 2008-03-17 Bear Stearns, Fed-funded sale | B 2008-07-14 IndyMac seized; Treasury backstop for Fannie/Freddie |
 B 2008-09-08 Fannie/Freddie taken over | N 2008-09-15 Lehman files | B 2008-09-17 AIG, 85bn Fed loan | M 2008-09-26 Washington Mutual seized and sold, bondholders wiped |
 M 2008-09-29 Wachovia sold with FDIC help; bail-out bill voted down | B 2008-10-14 US capital injections into banks | B 2008-11-24 Citigroup rescue |
 B 2009-01-16 Bank of America rescue | B 2010-05-10 euro-area 750bn rescue fund | N 2011-10-31 MF Global files | B 2012-06-11 Spain's 100bn bank rescue |
 N 2013-03-18 Cyprus deposit levy (bail-in) | B 2022-09-28 Bank of England buys gilts | N 2023-03-10 Silicon Valley Bank seized, uninsured deposits open |
 B 2023-03-13 all deposits guaranteed, Fed facility | B 2023-03-20 Credit Suisse, state-backed takeover | B 2023-05-01 First Republic seized and sold.
 CRYPTO (Bitcoin): N 2022-05-09 Terra | N 2022-06-13 Celsius freezes | B 2022-11-08 FTX: Binance announces a rescue (withdrawn next day) | N 2022-11-11 FTX files |
 N 2023-03-11 USD Coin breaks its peg | B 2023-03-13 deposits guaranteed (first full day after Sunday's announcement).
MEASURE S&P 500 (Bitcoin for crypto) on the day, then from that close over 5 and 20 trading days. Ordinary 5 / 20 days shown.
A RULE WORTH CARRYING = B events up over 20 days in at least 75% of cases AND N events down in at least 60%, with the gap between the averages above 5 points.
Honest limit: the events are few, I know how they ended, and most N events sit in 2008. The checker audits the labels."""
import numpy as np, pandas as pd
h = pd.read_csv("data_hist/SPX_yahoo.csv", index_col=0, parse_dates=True).Close.dropna(); d = pd.read_csv("data_daily/SPX.csv", index_col=0); d.index = pd.to_datetime(d.index, utc=True).tz_localize(None).normalize(); S = pd.concat([h[h.index < d.index[0]], d.close.astype(float)]).sort_index(); S = S[~S.index.duplicated()]
b = pd.read_csv("data_daily/BTC.csv", index_col=0); b.index = pd.to_datetime(b.index, utc=True).tz_localize(None).normalize(); BTC = b.close.astype(float).dropna()
EV = [("B", "1984-05-17", "Continental Illinois"), ("N", "1990-02-13", "Drexel"), ("B", "1991-01-07", "Bank of New England"), ("N", "1995-02-27", "Barings"), ("B", "1998-09-24", "LTCM"), ("B", "2007-08-09", "BNP / ECB"), ("B", "2007-09-14", "Northern Rock"),
      ("B", "2008-03-17", "Bear Stearns"), ("B", "2008-07-14", "IndyMac; Fannie/Freddie backstop"), ("B", "2008-09-08", "Fannie/Freddie taken over"), ("N", "2008-09-15", "Lehman"), ("B", "2008-09-17", "AIG loan"), ("M", "2008-09-26", "Washington Mutual"),
      ("M", "2008-09-29", "Wachovia; bill voted down"), ("B", "2008-10-14", "US capital injections"), ("B", "2008-11-24", "Citigroup"), ("B", "2009-01-16", "Bank of America"), ("B", "2010-05-10", "Euro rescue fund"), ("N", "2011-10-31", "MF Global"),
      ("B", "2012-06-11", "Spain bank rescue"), ("N", "2013-03-18", "Cyprus bail-in"), ("B", "2022-09-28", "Bank of England gilts"), ("N", "2023-03-10", "Silicon Valley Bank"), ("B", "2023-03-13", "Deposits guaranteed"), ("B", "2023-03-20", "Credit Suisse"), ("B", "2023-05-01", "First Republic")]
CR = [("N", "2022-05-09", "Terra"), ("N", "2022-06-13", "Celsius"), ("B", "2022-11-08", "FTX: Binance rescue announced"), ("N", "2022-11-11", "FTX files"), ("N", "2023-03-11", "USD Coin peg breaks"), ("B", "2023-03-13", "Deposits guaranteed")]
def mv(p, d0, k):
    i = p.index.searchsorted(pd.Timestamp(d0))
    if i + k >= len(p) or i == 0: return np.nan
    return round(100 * (p.iloc[i + k] / (p.iloc[i - 1] if k == 0 else p.iloc[i]) - 1), 1)
def run(p, L, nm):
    T = pd.DataFrame([dict(cls=c, day=d0, event=n, on_day=mv(p, d0, 0), d5=mv(p, d0, 5), d20=mv(p, d0, 20)) for c, d0, n in L]); print("==", nm); print(T.to_string(index=False))
    for c in ("B", "N"):
        x = T[T.cls == c]; print(f"  {c}: n {len(x)} | on day {x.on_day.mean():+.1f}% | 5 days avg {x.d5.mean():+.1f}% med {x.d5.median():+.1f}% up {int((x.d5>0).sum())}/{len(x)} | 20 days avg {x.d20.mean():+.1f}% med {x.d20.median():+.1f}% up {int((x.d20>0).sum())}/{len(x)}")
    x = T[T.cls == "B"]; y = x[~x.day.str.startswith("2008")]; print(f"  B without 2008: n {len(y)} 20 days avg {y.d20.mean():+.1f}% up {int((y.d20>0).sum())}/{len(y)} | B in 2008-09 only: n {len(x)-len(y)} avg {x[x.day.str.startswith('2008')].d20.mean():+.1f}%")
    return T
run(S, EV, "banks and plumbing (S&P 500)"); print("  ordinary S&P: 5 days", round(100 * (S.shift(-5) / S - 1)["1984":].mean(), 2), "20 days", round(100 * (S.shift(-20) / S - 1)["1984":].mean(), 2))
run(BTC, CR, "crypto (Bitcoin)")
