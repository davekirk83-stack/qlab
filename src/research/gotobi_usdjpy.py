"""Doc 344 - ORIGINAL IDEA 4 (different field: currency, forced company flow): the Tokyo fixing on "gotobi" days.
Where it comes from: Japanese companies settle accounts on days of the month divisible by five (5th, 10th, ... and month-end), called gotobi. Importers
must buy dollars, and banks fill them at the 09:55 Tokyo fixing. Published work (Ito & Yamada, "Puzzles in the Tokyo fixing") finds the dollar tends to
rise against the yen into the fixing and ease afterwards. Plain reason: the buyers are forced and price-insensitive, and the time is known in advance.
RULES (fixed before the run). Tokyo is UTC+9 all year. Gotobi = Tokyo calendar day 5, 10, 15, 20, 25 or the last day of the month; if that is a Saturday
or Sunday the flow moves to the Friday before (Japanese holidays ignored).
  A. INTO THE FIX: buy USD/JPY at 08:00 Tokyo (23:00 UTC the evening before), sell at 09:55 Tokyo (00:55 UTC). Cost 1.5 bp (early-Asia spread).
  B. AFTER THE FIX: sell USD/JPY at 09:55 Tokyo, buy back at 12:00 Tokyo (03:00 UTC). Cost 0.8 bp.
  Each reported for gotobi days and, as the comparison, all other weekdays.
Data: Dukascopy 1-minute USD/JPY (bid prices; a bid-only series slightly understates a long's entry cost, covered by the cost charged).
REPORT money first: trades, win rate, mean per trade in bp net, total, by year, first half / second half; then t. Gotobi must beat ordinary days in
both halves to count as an effect."""
import glob, numpy as np, pandas as pd
fs = sorted(glob.glob("data_dukas/USDJPY_*1m.csv.gz")) + sorted(glob.glob("data_dukas/USDJPY_1m.csv.gz"))
d = pd.concat([pd.read_csv(f, usecols=["ts", "open", "close"], parse_dates=["ts"]) for f in fs]).drop_duplicates("ts").set_index("ts").sort_index(); d.index = pd.to_datetime(d.index, utc=True)
px = d.close; print("data", px.index[0].date(), "to", px.index[-1].date(), len(px), "bars")
def at(t):
    i = px.index.searchsorted(t)
    return float(px.iloc[i]) if i < len(px) and (px.index[i] - t) <= pd.Timedelta(minutes=5) else np.nan
days = pd.date_range(px.index[0].normalize() + pd.Timedelta(days=1), px.index[-1].normalize(), freq="D")
G = set()
for x in days:
    last = (x + pd.offsets.MonthEnd(0)).day
    if x.day in (5, 10, 15, 20, 25) or x.day == last:
        y = x
        while y.dayofweek >= 5: y -= pd.Timedelta(days=1)
        G.add(y.date())
rows = []
for x in days:
    if x.dayofweek >= 5: continue
    p0, p1, p2 = at(x - pd.Timedelta(hours=1)), at(x + pd.Timedelta(minutes=55)), at(x + pd.Timedelta(hours=3))
    if np.isnan(p0) or np.isnan(p1) or np.isnan(p2): continue
    rows.append(dict(day=x, gotobi=x.date() in G, A=(p1 / p0 - 1) * 1e4 - 1.5, B=(p1 / p2 - 1) * 1e4 - 0.8, A_gross=(p1 / p0 - 1) * 1e4, B_gross=(p1 / p2 - 1) * 1e4))
R = pd.DataFrame(rows).set_index("day"); R.to_csv("runs/research/gotobi_usdjpy.csv"); half = R.index[len(R) // 2]
def rep(x, lab):
    y = x.groupby(x.index.year).sum().round(0).astype(int).to_dict(); a, b = x[:half], x[half:]
    print(f"  {lab}: n {len(x)} win {(x > 0).mean()*100:.0f}% mean {x.mean():+.2f} bp total {x.sum():+.0f} bp t {x.mean()/x.std()*np.sqrt(len(x)):.2f} | halves {a.mean():+.2f} / {b.mean():+.2f} | by year {y}")
for k, nm in (("A", "A. buy 08:00 -> sell 09:55 Tokyo"), ("B", "B. sell 09:55 -> buy back 12:00 Tokyo")):
    print(nm); rep(R[k][R.gotobi], "GOTOBI days, net"); rep(R[k][~R.gotobi], "other weekdays, net"); rep(R[k + "_gross"][R.gotobi], "gotobi, before costs"); rep(R[k + "_gross"][~R.gotobi], "other, before costs")
