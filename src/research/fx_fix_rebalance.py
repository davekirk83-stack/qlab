"""Doc 353 — MONTH-END FX HEDGE REBALANCING INTO THE LONDON 4PM FIX (new idea, 5 Dec 2026). RULES AND PASS MARKS FIXED BEFORE THE RUN.

WHO IS FORCED TO TRADE: global equity investors hold foreign shares and hedge the currency (Melvin & Prins 2015, "Equity hedging and exchange rates at the
London 4 p.m. fix"). After a month in which US shares beat the local market, their US holding is bigger than the hedge: they must SELL USD forward at month
end to restore the hedge ratio, and the bulk of it is executed at the WM/Reuters 4pm London fix on the last business day. If US shares lagged, they BUY USD.
(The earlier month-end test, doc 299, was equity pension rebalancing in SPY/QQQ; this is currency hedging in FX. Different asset, different people.)

RULES (all settings written here; nothing tuned):
- Pairs and the local equity index that proxies the investors on the other side: EURUSD-STOXX50, GBPUSD-FTSE, USDJPY-N225, AUDUSD-ASX.
- Signal day D = last weekday (Mon-Fri) of each calendar month. S = (SPX month-to-date return) - (local index month-to-date return), both measured from the last
  close of the previous month to the last close dated BEFORE D (so nothing from D is used). No threshold: the sign of S decides.
- S > 0 (US outperformed): USD is sold. Long EURUSD/GBPUSD/AUDUSD, short USDJPY. S < 0: the reverse.
- PRIMARY window W1: enter at the open of the 15:00 London 1-minute bar, exit at the open of the 16:00 London bar (the fix). SECONDARY W2: enter 12:00 London,
  exit 16:00 (diagnostic only; the verdict uses W1). London time handles BST/GMT. Both bars must exist exactly, and at least 80% of the minutes between them
  must be present, else the trade is skipped (data-gap rule). Bid-only candles: one full spread is charged per round trip.
- Costs per round trip (assumed IG-like, NOT checked against live quotes today): EURUSD 0.9bp, GBPUSD 1.1bp, USDJPY 0.7bp, AUDUSD 1.8bp. Intraday: no funding.
- PLACEBO: the same signed rule on the 10 weekdays before D (D-10..D-1, same month, same S formula using closes before that day, same 15:00-16:00 window).
  If the effect is the fix, D beats the placebo days; if it is just the sign of S predicting any hour, placebo days earn the same.
- SPLIT: train 2020-01..2022-12 (shown, not used for any choice - nothing is chosen); TEST 2023-01..Nov 2026 is the verdict. Variants tried: W1, W2 (2).

PASS MARKS (question 1 = did it make money; question 2 = is it proven; kept apart):
 M1 MONEY (decides the book goes to demo/paper): on TEST, W1, average over the 4 pairs per month-end of net bp > 0, AND > 0 in both test halves (2023-24 and
    2025-26), AND positive in at least 3 of the 4 pairs.
 M2 SPECIFIC TO THE FIX: month-end (D) mean gross bp of W1 greater than the placebo-day mean gross bp.
 M3 PROOF (reported only; never a reason to close): monthly t >= 2.0 on TEST (n about 47 months).
 Verdict: M1 and M2 -> DEMO/PAPER TRACKING. M1 without M2 -> in testing as 'sign of S predicts the afternoon hour' (not the fix). M1 fails (loses money on TEST) ->
 closed. Then the independent checker rebuilds it, and the event/calendar check (CPI, FOMC, payrolls, months) is run on the trade list."""
import sys, os, glob, math
import numpy as np, pandas as pd
os.chdir(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
PAIRS = {"EURUSD": ("STOXX50", +1, 0.9), "GBPUSD": ("FTSE", +1, 1.1), "USDJPY": ("N225", -1, 0.7), "AUDUSD": ("ASX", +1, 1.8)}  # idx, sign when USD sold, cost bp

def load_fx(p):
    fs = sorted(glob.glob(f"data_dukas/{p}_20*_1m.csv.gz")) + sorted(glob.glob(f"data_dukas/{p}_1m.csv.gz")) + sorted(glob.glob(f"data_dukas/{p}_fill_1m.csv.gz"))
    x = pd.concat([pd.read_csv(f, usecols=["ts", "open", "close"]) for f in fs]); x["ts"] = pd.to_datetime(x.ts, utc=True)
    x = x.drop_duplicates("ts").set_index("ts").sort_index(); x = x[x.index >= "2020-01-01"]
    L = x.index.tz_convert("Europe/London"); x["ldate"] = L.date; x["lmin"] = L.hour * 60 + L.minute
    return x

def load_idx(s):
    x = pd.read_csv(f"data_daily/{s}.csv", index_col=0); x.index = pd.to_datetime(x.index, utc=True)
    if s == "ASX": x.index = x.index + pd.Timedelta(hours=12)       # 23:00 UTC stamp = next Sydney day
    c = x.close.copy(); c.index = c.index.tz_localize(None).normalize(); c = c[~c.index.duplicated(keep="last")]; return c

def mtd(c, D):
    """month-to-date return to the last close dated before D, from the last close of the previous month; None if unavailable."""
    D = pd.Timestamp(D); m0 = D.replace(day=1)
    prev = c[c.index < m0]; cur = c[(c.index >= m0) & (c.index < D)]
    if len(prev) == 0 or len(cur) == 0 or (m0 - prev.index[-1]).days > 7: return None
    return cur.iloc[-1] / prev.iloc[-1] - 1

def run():
    spx = load_idx("SPX"); rows = []
    for p, (ix, sgn, cost) in PAIRS.items():
        fx = load_fx(p); loc = load_idx(ix)
        g = fx.groupby("ldate"); days = set(g.groups.keys())
        wd = pd.bdate_range("2020-01-01", "2026-11-30"); ser = pd.Series(wd, index=wd); last = ser.groupby([wd.year, wd.month]).max()
        for D in last.values:
            D = pd.Timestamp(D); pos = list(wd).index(D)
            for off in range(0, 11):                       # off 0 = month-end day; 1..10 = placebo days before it
                d = wd[pos - off]
                if d.month != D.month: continue
                a, b = mtd(spx, d), mtd(loc, d)
                if a is None or b is None: continue
                S = a - b; day = x = fx[fx.ldate == d.date()] if d.date() in days else None
                if day is None: continue
                for w, e0 in (("W1", 15 * 60), ("W2", 12 * 60)):
                    if e0 not in day.lmin.values or 16 * 60 not in day.lmin.values: continue
                    n_in = ((day.lmin >= e0) & (day.lmin < 960)).sum()
                    if n_in < 0.8 * (960 - e0): continue
                    p0 = day.open[day.lmin == e0].iloc[0]; p1 = day.open[day.lmin == 960].iloc[0]
                    side = np.sign(S) * sgn; gross = side * math.log(p1 / p0) * 1e4
                    rows.append(dict(pair=p, day=d, month_end=(off == 0), off=off, win=w, S=S, side=side, gross_bp=gross, net_bp=gross - cost, cost=cost))
    return pd.DataFrame(rows)

def tstat(m): return m.mean() / m.std() * math.sqrt(len(m)) if len(m) > 2 and m.std() > 0 else float("nan")

if __name__ == "__main__":
    R = run(); os.makedirs("runs/research", exist_ok=True); R.to_csv("runs/research/fx_fix_trades_all.csv", index=False)
    R["day"] = pd.to_datetime(R.day); R["ym"] = R.day.dt.strftime("%Y-%m")
    for per, lo, hi in (("TRAIN 2020-22", "2020-01-01", "2022-12-31"), ("TEST 2023-26", "2023-01-01", "2026-12-31"), ("test half A 2023-24", "2023-01-01", "2024-12-31"), ("test half B 2025-26", "2025-01-01", "2026-12-31")):
        for w in ("W1", "W2"):
            S_ = R[(R.win == w) & (R.day >= lo) & (R.day <= hi)]; me = S_[S_.month_end]; pl = S_[~S_.month_end]
            mo = me.groupby("ym").net_bp.mean()
            print(f"{per:20s} {w}: month-end n {len(me):3d} ({mo.size} months) net {me.net_bp.mean():+6.2f}bp gross {me.gross_bp.mean():+6.2f} hit {(me.net_bp > 0).mean():.2f} monthly t {tstat(mo):+.2f} | placebo n {len(pl):4d} gross {pl.gross_bp.mean():+6.2f} net {pl.net_bp.mean():+6.2f}"
                  f" | per pair net: " + " ".join(f"{p}:{me[me.pair == p].net_bp.mean():+.1f}" for p in PAIRS))
    T = R[(R.win == "W1") & (R.day >= "2023-01-01") & R.month_end]
    T = T.assign(t0=T.day + pd.Timedelta(hours=15), t1=T.day + pd.Timedelta(hours=16), bp=T.net_bp)
    T[["pair", "t0", "t1", "bp", "S", "side"]].to_csv("runs/research/fx_fix_trades_test_W1.csv", index=False)
