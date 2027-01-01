"""METHOD NOTE (checker 548, 1 Jan 2027): Dukascopy bars are stamped at their START and this script takes the CLOSE of the bar stamped hh:mm, i.e. the price at hh:mm + 1 minute.
A job set to hh:mm deals at the OPEN of that bar. So every time here is one minute later than its label; differences of a few bp between neighbouring minutes are not real
(the EU '08:00 +4.8bp' was this). The hour-scale conclusions (evening before and later in the day are worse) stand.
Doc 538 - MAP: at what minute should the dip books (RSI4, RSI4L) buy and sell? Work-list line 29 part 2 (checker 529: the open books deal at
09:35 New York / 08:05 London; re-priced at those minutes the replay loses 8-16% of its profit against the daily file's "open").
RECORD FIRST: doc 206 (at the close v next open: the same for RSI2), doc 416 (a day later is worse), doc 348 (15:40 v 15:55 at the close: noise).
No test of the minute of the day for the open books. Rules fixed before the run.
DATA: Dukascopy 1-minute mids, Jan 2020 - Nov 2026: US 500, US Tech 100, Wall Street, Germany 40, FTSE 100 (gold is left out: it trades round the
clock and its book is TPS). Daily signals from data_daily with the runner's rule: the S&P above its 200-day; the market's close above its own 200-day and
RSI(4) below 35 on the final close -> BUY the next session; SELL the session after RSI(4) closes above 55 or after 10 days (stops are not modelled: a
stop exits at its own level whatever the dealing minute). Two sets of days: ENTRY days and EXIT days. Also the replay's own accepted trades
(runs/research/gamma537/out/OFF.json ledger) as a second, smaller set.
MEASURE: the price at each clock time against the price at today's dealing minute (09:35 NY / 08:05 London), in bp, mean and t across DAYS (all
markets entering on one day count once). For a buy, lower is better; for a sell, higher. "Round trip gain at time T" = (sell days' mean at T) - (buy
days' mean at T). Times: previous close (deal the evening before, as the close books do at 15:40 / 16:10), pre-market, the open, and through the day.
PLACEBO: the same on all other days (the ordinary shape of the day), so an effect must be beyond it.
Also: a resting buy order below the dealing price (0.1%, 0.2%, 0.3% below the 09:35 / 08:05 price, good for the session; unfilled -> buy at the session's
late minute): the mean price paid against dealing at once.
LEAD worth a proper build: a time (or order) that improves the round trip by 5bp or more, t of 2 or more across days, the same sign in 2020-22 and
2023-26, and in the US and European markets separately. It is then built in the replay and sent to the independent checker before any live change."""
import numpy as np, pandas as pd, glob, json, io, warnings; warnings.filterwarnings("ignore")
M = {"US500": ("USA500IDXUSD", "SPX", "us"), "NQ": ("USATECHIDXUSD", "NDX", "us"), "WALLST": ("USA30IDXUSD", "DJI", "us"), "DAX": ("DEUIDXEUR", "DAX", "eu"), "FTSE": ("GBRIDXGBP", "FTSE", "eu")}
TZ = {"us": "America/New_York", "eu": "Europe/London"}; REF = {"us": "09:35", "eu": "08:05"}
TIMES = {"us": ["prev 15:40", "prev 16:00", "04:00", "08:00", "09:00", "09:30", "09:35", "09:45", "10:00", "10:30", "11:00", "12:00", "13:00", "14:00", "15:00", "15:40", "16:00"],
         "eu": ["prev 16:10", "prev 16:35", "07:05", "08:00", "08:05", "08:15", "08:30", "09:00", "10:00", "11:00", "12:00", "13:00", "14:30", "15:30", "16:10", "16:35"]}
def rsi(c, n):
    d = c.diff(); up = d.clip(lower=0).ewm(alpha=1 / n, adjust=False).mean(); dn = (-d.clip(upper=0)).ewm(alpha=1 / n, adjust=False).mean(); return 100 - 100 / (1 + up / dn.replace(0, np.nan))
def daily(f):
    d = pd.read_csv(f"data_daily/{f}.csv", index_col=0); d.index = pd.to_datetime(d.index, utc=True).tz_convert(None).normalize(); d = d[~d.index.duplicated(keep="last")][["open", "high", "low", "close"]].astype(float); d["ma200"] = d.close.rolling(200).mean(); d["r4"] = rsi(d.close, 4); return d
SP = daily("SPX"); bear = SP.close < SP.ma200
def signal_days(d):
    ent, ext = [], []; idx = d.index; i = 201; n = len(d)
    while i < n - 1:
        t = idx[i]; b = d.iloc[i - 1]; s = bear[bear.index < t]
        if t >= pd.Timestamp("2020-01-03") and not (len(s) and s.iloc[-1]) and b.close > b.ma200 and b.r4 < 35:
            ent.append(t); j = i
            while j + 1 < n and not (d.r4.iloc[j] > 55 or j - i >= 10): j += 1
            if j + 1 < n: ext.append(idx[j + 1])
            i = j + 2
        else: i += 1
    return ent, ext
R = []; LIM = []
led = pd.read_csv(io.StringIO(json.load(open("runs/research/gamma537/out/OFF.json"))["ledger"])); led = led[led.book.isin(["RSI4", "RSI4L"]) & (led.why != "RESET")]
for name, (sym, df, g) in M.items():
    parts = [pd.read_csv(f, usecols=["ts", "close", "low"]) for f in sorted(glob.glob(f"data_dukas/{sym}_*1m.csv.gz"))]; x = pd.concat(parts); x["ts"] = pd.to_datetime(x.ts); x = x.drop_duplicates("ts").set_index("ts").sort_index()
    x = x.tz_localize("UTC").tz_convert(TZ[g]); x.index = x.index.tz_localize(None); days = pd.DatetimeIndex(sorted(set(x.index.normalize())))
    def at(day, hhmm):
        w = day + pd.Timedelta(hours=int(hhmm[:2]), minutes=int(hhmm[3:])); i = x.index.searchsorted(w, side="right") - 1
        return float(x.close.iloc[i]) if i >= 0 and (w - x.index[i]).total_seconds() <= 600 else np.nan
    d = daily(df); ent, ext = signal_days(d); le = set(pd.to_datetime(led[led.market == name].entered)); lx = set(pd.to_datetime(led[(led.market == name) & ~led.why.str.startswith("IG stop")].closed))
    tdays = [t for t in d.index if pd.Timestamp("2020-01-03") <= t <= pd.Timestamp("2026-11-25")]
    for t in tdays:
        ref = at(t, REF[g])
        if not np.isfinite(ref): continue
        pi = d.index.get_loc(t) - 1; pv = d.index[pi]; kind = "entry" if t in ent else ("exit" if t in ext else "other"); row = dict(market=name, grp=g, day=t, kind=kind, led_entry=t in le, led_exit=t in lx)
        for tm in TIMES[g]:
            p = at(pv, tm[5:]) if tm.startswith("prev") else at(t, tm); row[tm] = (p / ref - 1) * 1e4 if np.isfinite(p) else np.nan
        R.append(row)
        if kind == "entry":      # resting buy order below the dealing price, session only
            a = t + pd.Timedelta(hours=int(REF[g][:2]), minutes=int(REF[g][3:])); late = "15:40" if g == "us" else "16:10"; b_ = t + pd.Timedelta(hours=int(late[:2]), minutes=int(late[3:])); seg = x.low[a:b_]; pl = at(t, late)
            for off in (.001, .002, .003):
                lim = ref * (1 - off); hit = bool(len(seg) and seg.min() <= lim); LIM.append(dict(market=name, grp=g, day=t, off=off, filled=hit, paid_bp=(lim / ref - 1) * 1e4 if hit else (pl / ref - 1) * 1e4))
    del x, parts
T = pd.DataFrame(R); T.to_csv("runs/research/maps/dip_entry_minute.csv", index=False); L = pd.DataFrame(LIM)
def ms(X, col):
    v = X.groupby("day")[col].mean().dropna(); return (v.mean(), v.mean() / (v.std() / len(v) ** .5) if len(v) > 3 else np.nan, len(v))
print(f"signal days 2020-Nov 2026: entries {int((T.kind=='entry').sum())} market-days on {T[T.kind=='entry'].day.nunique()} dates; exits {int((T.kind=='exit').sum())} on {T[T.kind=='exit'].day.nunique()} dates; replay ledger entries matched {int(T.led_entry.sum())}, exits {int(T.led_exit.sum())}")
for g in ("us", "eu"):
    X = T[T.grp == g]; print(f"\n== {g.upper()} markets: price at each time against the {REF[g]} dealing price, bp (mean, t across days). BUY days want negative; SELL days want positive")
    print(f"  {'time':12s} {'buy days':>16s} {'sell days':>16s} {'other days':>14s} | round trip gain (sell-buy), 2020-22 / 2023-26 | replay's own trades: buy, sell")
    for tm in TIMES[g]:
        if tm == REF[g]: print(f"  {tm:12s} {'(dealing minute now)':>16s}"); continue
        b, s_, o = ms(X[X.kind == "entry"], tm), ms(X[X.kind == "exit"], tm), ms(X[X.kind == "other"], tm); h = []
        for a_, z_ in (("2020", "2022"), ("2023", "2026")):
            Y = X[(X.day >= a_) & (X.day <= z_ + "-12-31")]; h.append(ms(Y[Y.kind == "exit"], tm)[0] - ms(Y[Y.kind == "entry"], tm)[0])
        lb, ls = ms(X[X.led_entry], tm), ms(X[X.led_exit], tm)
        print(f"  {tm:12s} {b[0]:+7.1f} (t {b[1]:+4.1f}) {s_[0]:+7.1f} (t {s_[1]:+4.1f}) {o[0]:+6.1f} (t {o[1]:+4.1f}) | {s_[0]-b[0]:+6.1f}  [{h[0]:+6.1f} / {h[1]:+6.1f}] | {lb[0]:+6.1f} (n {lb[2]}), {ls[0]:+6.1f} (n {ls[2]})")
    for off in (.001, .002, .003):
        Y = L[(L.grp == g) & (L.off == off)]; v = Y.groupby("day").paid_bp.mean(); print(f"  resting buy {off:.1%} under the dealing price: filled {Y.filled.mean():.0%}; price paid against dealing at once {v.mean():+.1f}bp (t {v.mean()/(v.std()/len(v)**.5):+.1f}); when not filled, bought late at {Y[~Y.filled].paid_bp.mean():+.1f}bp")
print("\nby market, round trip gain at the candidate times (bp): " )
for name in M:
    X = T[T.market == name]; g = X.grp.iloc[0]; c = ["prev 15:40", "09:30", "10:00", "11:00", "15:40"] if g == "us" else ["prev 16:10", "08:00", "09:00", "10:00", "16:10"]
    print(f"  {name:7s} n buy {int((X.kind=='entry').sum())} sell {int((X.kind=='exit').sum())}: " + " | ".join(f"{tm} {X[X.kind=='exit'][tm].mean()-X[X.kind=='entry'][tm].mean():+.1f}" for tm in c))
