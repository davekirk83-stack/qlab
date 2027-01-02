"""Daily books on the IG DEMO account (doc 204); since doc 210 also the LIVE core (RSI4, TPS, TOM, SANTA) behind DK's own switch.

The books that passed the standard test (docs 200-203), with the SAME rules as their backtests (src/fifty_ideas.py, fifty_ideas_2.py,
market_search_6.py, ladder_daily_tps.py). One or two per family, so they don't all buy the same dip:
  RSI4        (doc 207, replaced RSI2 #51: same family, corr 0.72, more trades) close > 200-day, RSI(4) < 25 -> buy; sell when RSI(4) > 55;
              max 10 days; stop 3 ATR. At the next open: n1262, +0.275 ATR, t 5.28, 19/26 years
  TPS         close > 200-day, RSI(2) < 25 two closes running -> ladder in on lower closes (rungs 1:2:3:4); out when RSI(2) > 70,
              30 days, or a close 15% below the average price
  TOM        last business day of every month -> buy at the close, hold 3 days, stop 5 ATR (doc 208; replaces TOQ, which it contains)
  SANTA #37   first trading day of 22-24 Dec -> buy at the close, hold 7 days, stop 5 ATR
  HALLO       month-end before Nov..Apr -> buy at the close, hold 21 days, stop 8 ATR (Halloween / sell in May)
  USCL #47    US 500 closed in the top 10% of its range and up 1% -> buy Germany 40 and FTSE 100 at the European open, sell at the close; stop 2 ATR

Jobs (one GitHub Actions run each, .github/workflows/ig-daily.yml). Since doc 206: RSI2 and TPS decide on the FINAL close and trade at the next open
(eu_open for Germany 40 / FTSE 100, us_open 09:35 New York for the US indices and gold); the calendar books stay at the close:
  eu_open   08:05 London   USCL entries
  eu_close  16:10 London   Germany 40 + FTSE 100: exits, then entries; USCL exits
  us_close  15:40 New York US 500, US Tech 100, Wall Street, gold: exits, then entries
"At the close" = about 20 minutes before the cash close, using IG's live price as today's close (the backtest used the official close;
the difference is part of what the demo measures). History comes from Yahoo daily bars; today's bar is Yahoo's previous close scaled by
IG's own change on the day, so IG's price level never mixes with Yahoo's.

Sizing: each trade risks 1% of the £500 sub-book at its stop (min IG stake 0.01/pt); TPS: the whole ladder loses 2% at the 15% kill.
Total open notional capped at 5x the sub-book. Ledger: runs/ig_daily/trades.csv; state: runs/ig_daily/state.json.
"""
import os, sys, json, math, datetime as dt, traceback
import numpy as np, pandas as pd

MODE = os.environ.get("IG_MODE", "demo").strip().lower()
# LIVE (doc 210, DK 10 Nov 07:27 "start making me reliable small gains on IG however small"): the daily CORE books only, on DK's £500 IG
# spread-bet book, under CAP-021 (amended 4 Nov) limits: <= 2% risk per trade (a trade IG's minimum stake would push over 2% is SKIPPED,
# never oversized), 5x exposure, -4% day stop, -15% floor. Needs IG_MODE=live AND the confirmation string, and DK's own repo switch
# IG_DAILY_LIVE_ENABLED (workflow ig-daily-live.yml). Claude never sets that switch or dispatches the live workflow.
LIVE_CONFIRM = "CAP021-AMENDED-2026-11-10-IG-DAILY-CORE-500"
if MODE not in ("demo", "live"): sys.exit(f"IG_MODE must be demo or live, not {MODE!r}")
if MODE == "live" and os.environ.get("IG_DAILY_LIVE_CONFIRMED", "") != LIVE_CONFIRM: sys.exit("live refused: IG_DAILY_LIVE_CONFIRMED does not match")
LIVE = MODE == "live"
OUT = os.environ.get("IG_OUT", "runs/ig_daily_live" if LIVE else "runs/ig_daily"); os.makedirs(OUT, exist_ok=True)
STATE = f"{OUT}/state.json"; LEDGER = f"{OUT}/trades.csv"
START_EQ = float(os.environ.get("IG_DAILY_START_EQ", "500"))
RISK = 0.01; TPS_RISK = 0.02; EXPO = 5.0
DAY_STOP, FLOOR = 0.96, 0.85
if LIVE:   # doc 212: live money rules come from config/live_pot.json (one place, fractions of the pot, shared with the intraday runner)
    import live_limits as L
    START_EQ, RISK, TPS_RISK, EXPO = L.POT, L.RISK, L.RISK, L.EXPO

MKT = {   # name: (yahoo ticker, IG spread-bet epic, group)
    "US500":  ("^GSPC", "IX.D.SPTRD.DAILY.IP", "us"),
    "NQ":     ("^NDX", "IX.D.NASDAQ.CASH.IP", "us"),
    "WALLST": ("^DJI", "IX.D.DOW.DAILY.IP", "us"),
    "GOLD":   ("GC=F", "CS.D.USCGC.TODAY.IP", "us"),
    "DAX":    ("^GDAXI", "IX.D.DAX.DAILY.IP", "eu"),
    "FTSE":   ("^FTSE", "IX.D.FTSE.DAILY.IP", "eu"),
}
LOCAL = {"US500": "SPX", "NQ": "NDX", "WALLST": "DJI", "GOLD": "GOLD", "DAX": "DAX", "FTSE": "FTSE"}   # data_daily/ names (offline check)
RUT_ON = MODE != "live" and os.environ.get("IG_RUSSELL") == "1"   # doc 477 (26 Dec): DEMO ONLY - the US Russell 2000 for the IBS and RSI4L books, with the deeper entries that tested better there
if RUT_ON: MKT["RUT"] = ("^RUT", "IX.D.RUSSELL.DAILY.IP", "us"); LOCAL["RUT"] = "RUT"   # epic confirmed on the demo login 26 Dec (runs/ig_scan/find_2026-12-26_2134.json): spread 1.0, minimum 0.04 a point
CAC_ON = MODE != "live" and os.environ.get("IG_FRANCE") == "1"   # doc 479 (27 Dec): DEMO ONLY - France 40 on the RSI4 book (the deep dip in an uptrend; checker 479: weak demo candidate, Germany 40 and France 40)
if CAC_ON: MKT["CAC"] = ("^FCHI", "IX.D.CAC.DAILY.IP", "eu"); LOCAL["CAC"] = "CAC"   # epic confirmed on the demo login 27 Dec (runs/ig_scan/find_2026-12-27_0331.json): minimum 0.04 a point
IBS_TH = lambda name: 0.10 if name == "RUT" else 0.15 if name == "US500" else 0.20   # Russell: bottom 10% of the day's range (russell_improve.py I1: +0.30% a trade v +0.16%, both halves). US 500: 0.15 from checker 550 (1 Jan 2027; 0.10 was proposed and not approved): fewer US 500 entries leave the one-US-index slot to the larger US Tech 100 trade - runner replay 2010-26 at a 395 pot about +3 pounds a year, worst fall unchanged. US Tech 100 stays 0.20.
IDX = ["US500", "NQ", "WALLST", "DAX", "FTSE"]
US_IDX = {"US500", "NQ", "WALLST"}   # move almost in step: one of them at a time (doc 254)
BOOKS = {"RSI4": IDX + ["GOLD"], "RSI4L": IDX + ["GOLD"],
         "RSI4D": ["NQ", "US500"],   # RSI4D = the RSI4 dip trade when the close is BELOW the 200-day (doc 414, 21 Dec: S&P+Nasdaq 2000-26 +34bp a trade with this runner's next-open fills and stop, +8/+152/+1bp by period, loses in crashes; thin - demo measurement only): DEMO ONLY - not in config/live_pot.json
         "TPS": IDX + ["GOLD"], "TOM": IDX + ["GOLD"], "SANTA": IDX, "HALLO": IDX,
         "TPSS": IDX,   # TPSS = TPS SHORT ladder, only while the US 500 is below its 200-day (doc 221, DK 11:21: demo only)
         "BRF": IDX,    # BRF = bear-rally fade short (doc 221 G1; register 034, checker 569, 2 Jan 2027): DEMO ONLY - only while the US 500 is below its 200-day
         "LBS": IDX,    # LBS = dormant long-bear breakdown short (doc 222, DK 11:33: demo only) — wakes only in an established long bear
         "INS": ["US500"],   # INS = insurance short at each new ALL-TIME closing high of the US 500 (doc 223, DK 11:42: demo, 0.5% risk)
         "ONF": ["NQ"],   # ONF = overnight hold after a fear day (doc 284; QQQ was the strongest): DEMO ONLY
         "IBS": ["NQ", "US500"],   # IBS < 0.2 (doc 306, published; checker 3 Dec: no look-ahead, NQ t 3.9, hold-out 2016-26 t 4.9): LIVE from 4 Dec (doc 346, config/live_pot.json) and on demo
         "BBD": IDX,   # BBD = equity-index Bollinger dip book (doc 295: 10 indices +3.5%/yr on ~17% exposure, 10/10 markets up, checker passed 30 Nov): DEMO ONLY
         "TT": ["NQ", "US500"] + ([] if LIVE else ["WALLST", "DAX", "FTSE"]),    # DEMO ONLY extra markets (doc 411/416, 22 Dec): Turnaround Tuesday on these three only while the index is below its own 200-day (all 16 indices 2000-26: +25bp a trade below, +0bp above). TT = Turnaround Tuesday alone (docs 306, 337: the distinct part of the Connors stack; NQ 2016-26 +5.0%/yr, DD -8.7%): on demo; LIVE on US 500 only at minimum stake from 10 Dec (doc 369/371, config book_markets)
         "CON": ["NQ", "US500"],   # CON = Connors stack, one position while any of five published dip sleeves is on (docs 313, 337): on demo; LIVE on US 500 only at minimum stake from 10 Dec (doc 369/371)
         "S3": IDX}   # S3 = RSI(2) pullback in DK v2's context (docs 279-281, DK 27 Nov "creation mode"): DEMO ONLY until the promotion rule is met
if RUT_ON: BOOKS["IBS"] = BOOKS["IBS"] + ["RUT"]; BOOKS["RSI4L"] = BOOKS["RSI4L"] + ["RUT"]
if CAC_ON: BOOKS["RSI4"] = BOOKS["RSI4"] + ["CAC"]
if LIVE: BOOKS = {k: v for k, v in BOOKS.items() if k in L.engines("daily")}   # live books listed in config/live_pot.json (DK-approved)

def utcnow(): return dt.datetime.now(dt.timezone.utc)
LOG = []
def log(*a):
    s = utcnow().strftime("%H:%M:%S ") + " ".join(str(x) for x in a); print(s, flush=True); LOG.append(s)

# ------------------------------------------------------------------ indicators (identical to the backtests)
def rsi(c, n=2):
    d = c.diff(); up = d.clip(lower=0).ewm(alpha=1 / n, adjust=False).mean(); dn = (-d.clip(upper=0)).ewm(alpha=1 / n, adjust=False).mean()
    return 100 - 100 / (1 + up / dn.replace(0, np.nan))
def add_ind(d):
    tr = np.maximum(d.high - d.low, np.maximum((d.high - d.close.shift()).abs(), (d.low - d.close.shift()).abs()))
    d["atr"] = tr.rolling(20).mean(); d["ma200"] = d.close.rolling(200).mean(); d["ma5"] = d.close.rolling(5).mean(); d["r2"] = rsi(d.close, 2); d["r4"] = rsi(d.close, 4)
    return d

def entries(d, name, mkt=None):
    """Entry flags for every bar (used live on the last bar, and offline to check against the backtests)."""
    t = d.index; up = d.close > d.ma200
    bme = pd.Series(t == (t + pd.offsets.BMonthEnd(0)), index=t); bqe = pd.Series(t == (t + pd.offsets.BQuarterEnd(0)), index=t)
    # doc 249 (DK 20 Nov: "instruct the relevant books to sit out any days in which there is a likelihood of losing money"): the TOM entry
    # sits out when the Monday after Thanksgiving falls in its first two days held (2000-26: those trades -0.41 ATR, 2013-26 -0.38;
    # walk-forward out of sample total +198 -> +214 ATR, max drawdown 74 -> 64.5).
    def _tg_mon(y):
        d0 = pd.Timestamp(y, 11, 1); return d0 + pd.Timedelta(days=(3 - d0.dayofweek) % 7 + 21 + 4)
    _tgm = set(_tg_mon(y) for y in range(t[0].year, t[-1].year + 2))
    _nx = pd.Series(t, index=t); _n1, _n2 = _nx.shift(-1), _nx.shift(-2)
    _n1 = _n1.fillna(pd.Series(t + pd.offsets.BDay(1), index=t)); _n2 = _n2.fillna(pd.Series(t + pd.offsets.BDay(2), index=t))
    bme = bme & ~(_n1.isin(_tgm) | _n2.isin(_tgm))
    s = pd.Series((t.month == 12) & (t.day >= 22) & (t.day <= 24) & (t.dayofweek < 5), index=t); santa = s & ~s.shift(1, fill_value=False)
    nxt = (t + pd.offsets.BDay(1)).month
    # 15 Nov (DK: make the best books trade; src/sweep_daily_freq.py, sweep_tps_freq.py): thresholds from env, defaults = tested originals.
    # IG_DAILY_LOOSE=1 -> RSI4 < 35 (47 -> 84 trades/yr on 8 markets, win 70%, same £/yr) and TPS on ONE close RSI(2) < 30 (68 -> 120/yr, win 84%).
    th4 = float(os.environ.get("IG_RSI4_TH", "25"))   # DK 15 Nov 08:19: run BOTH — RSI4 (< 25) and RSI4L (< 35) side by side (10y: £87/yr vs £35)
    tht = float(os.environ.get("IG_TPS_TH", "30" if os.environ.get("IG_DAILY_LOOSE") == "1" else "25"))
    two = os.environ.get("IG_TPS_CLOSES", "1" if os.environ.get("IG_DAILY_LOOSE") == "1" else "2") == "2"
    return {"RSI4": up & (d.r4 < th4), "RSI4D": (d.close < d.ma200) & (d.r4 < 25), "RSI4L": up & (d.r4 < (25.0 if mkt == "RUT" else float(os.environ.get("IG_RSI4L_TH", "35")))),   # Russell (mkt, demo only): RSI(4) below 25 (russell_improve.py R1; checker 478: name here is the BOOK, the market comes in as mkt)
            "TPS": up & (d.r2 < tht) & ((d.r2.shift(1) < tht) if two else True),
            "TOM": bme, "SANTA": santa,
            "HALLO": bme & pd.Series(np.isin(nxt, [11, 12, 1, 2, 3, 4]), index=t)}[name]
STOP_ATR = {"RSI4": 3, "RSI4D": 3, "RSI4L": 3, "TOM": 5, "SANTA": 5, "HALLO": 8, "USCL": 2}
MAXD = {"BRF": 10, "BBD": 60, "TT": 1, "CON": 30, "ONF": 1, "IBS": 5, "S3": 10, "RSI4": 10, "RSI4D": 10, "RSI4L": 10, "TPS": 30, "TOM": 3, "SANTA": 7, "HALLO": 21, "TPSS": 30, "LBS": 60, "INS": 60}

# ------------------------------------------------------------------ data
def yahoo(tk):
    import yfinance as yf
    d = yf.download(tk, period="3y", interval="1d", auto_adjust=False, progress=False)
    if isinstance(d.columns, pd.MultiIndex): d.columns = d.columns.get_level_values(0)
    d = d.rename(columns=str.lower)[["open", "high", "low", "close"]].dropna(); d.index = pd.to_datetime(d.index).tz_localize(None).normalize()
    return d[~d.index.duplicated(keep="last")].astype(float)
_IGH = {"ig": None}
def patch_stale(name, h):
    """17 Nov 2026: on 16 Nov Yahoo's history ended at Thu 12 Nov, so the dip books judged Monday on a 4-day-old close. If Yahoo is
    missing finished trading days, add them from IG's own daily bars (scaled to Yahoo's level on the last shared day)."""
    ig = _IGH["ig"]
    day = pd.Timestamp(utcnow().date()); hh = h[h.index < day]
    if not len(hh) or ig is None or hh.index[-1] >= (day - pd.offsets.BDay(1)).normalize(): return h
    try:
        rows = []
        from ig_hist import fetch_prices
        for x in fetch_prices(ig.ig, MKT[name][1], "D", 10):
            m = lambda k: (x[k]["bid"] + x[k]["ask"]) / 2 if x[k]["bid"] is not None else np.nan
            rows.append(dict(ts=pd.Timestamp(x["snapshotTime"].replace("/", "-")).normalize(), open=m("openPrice"), high=m("highPrice"), low=m("lowPrice"), close=m("closePrice")))
        g = pd.DataFrame(rows).dropna().set_index("ts").sort_index(); g = g[~g.index.duplicated(keep="last")]
        common = g.index.intersection(hh.index)
        if not len(common): log(f"{name}: Yahoo ends {hh.index[-1].date()} and IG daily bars don't overlap — using Yahoo as is"); return h
        k = hh.close.loc[common[-1]] / g.close.loc[common[-1]]
        add = g[(g.index > hh.index[-1]) & (g.index < day)] * k
        if len(add): log(f"{name}: Yahoo ended {hh.index[-1].date()} — added {len(add)} day(s) from IG ({', '.join(str(x.date()) for x in add.index)})")
        return pd.concat([hh, add, h[h.index >= day]]).sort_index()
    except Exception as e:
        log(f"{name}: IG daily bars unavailable ({e}) — Yahoo ends {hh.index[-1].date()}"); return h
def local(name):
    d = pd.read_csv(f"data_daily/{LOCAL[name]}.csv", index_col=0); d.index = pd.to_datetime(d.index, utc=True).tz_convert(None).normalize()
    return d[~d.index.duplicated(keep="last")][["open", "high", "low", "close"]].astype(float)

def today_bar(hist, snap, day):
    """Yahoo history to yesterday + today's bar from IG's change on the day (scaled to Yahoo's level)."""
    h = hist[hist.index < day]
    bid, off = float(snap["bid"]), float(snap["offer"]); mid = (bid + off) / 2; prev_ig = mid - float(snap["netChange"])
    k = h.close.iloc[-1] / prev_ig
    row = pd.DataFrame({"open": np.nan, "high": max(float(snap["high"]), mid) * k, "low": min(float(snap["low"]), mid) * k, "close": mid * k}, index=[day])
    return add_ind(pd.concat([h, row])), k, mid

# ------------------------------------------------------------------ IG
class IG:
    def __init__(self, dry):
        from trading_ig import IGService
        u, p, key = (os.environ[x].strip() for x in ("IG_USERNAME", "IG_PASSWORD", "IG_API_KEY"))
        self.ig = IGService(u, p, key, acc_type="live" if LIVE else "demo", return_dataframe=False); __import__("ig_net").guard(self.ig.session); self.dry = dry   # doc 356: time limit on every IG call
        # 29 Dec (readiness check): the 08:05 eu_open died at login on IG's firewall (HTTP 403 "request denied for security purposes"), as on
        # 25 Dec - one refused login cost the whole slot. Logging in sends no order, so retry it: 4 tries, 20/40/60 s apart.
        import time
        for i in range(4):
            try: self.ig.create_session(); break
            except Exception as e:
                if i == 3: raise
                log(f"IG login failed ({type(e).__name__}: {str(e)[:60]}) - retry {i + 1} of 3 in {20 * (i + 1)} s"); time.sleep(20 * (i + 1))
        sb = [a for a in self.ig.fetch_accounts()["accounts"] if a["accountType"] == "SPREADBET"]
        if not sb: raise RuntimeError("no SPREADBET account")
        try: self.ig.switch_account(sb[0]["accountId"], True)
        except Exception as e:
            if "same" not in str(e).lower(): log("switch_account:", e)
        self.m = {}
    def market(self, epic):
        if epic not in self.m: self.m[epic] = self.ig.fetch_market_by_epic(epic)
        return self.m[epic]
    def snap(self, epic): self.m.pop(epic, None); return self.market(epic)["snapshot"]
    def min_size(self, epic): return float(self.market(epic)["dealingRules"]["minDealSize"]["value"])
    def account_notional(self):
        """£ exposure of EVERY open position on the account (both live books), size x level."""
        if self.dry: return 0.0
        return float(sum(float(x["position"]["size"]) * float(x["position"]["level"]) for x in self.ig.fetch_open_positions()["positions"]))
    def account_equity(self):
        """Spread-bet account balance + open P&L (used only as a change from a baseline; never logged on live)."""
        a = [a for a in self.ig.fetch_accounts()["accounts"] if a["accountType"] == "SPREADBET"][0]["balance"]
        return float(a["balance"]) + float(a.get("profitLoss") or 0.0)
    def open_ids(self):
        return {p["position"]["dealId"] for p in self.ig.fetch_open_positions()["positions"]}
    def buy(self, epic, size, stop_dist=None, stop_level=None, direction="BUY", limit_dist=None):
        if self.dry: return {"dealStatus": "DRY", "dealId": f"dry-{epic}-{utcnow():%H%M%S}", "level": None}
        mk = self.market(epic); cc = [c["code"] for c in mk["instrument"]["currencies"]]
        return self.ig.create_open_position(currency_code="GBP" if "GBP" in cc else cc[0], direction=direction, epic=epic, expiry=mk["instrument"]["expiry"],
                                            force_open=True, guaranteed_stop=False, level=None, limit_distance=limit_dist, limit_level=None, order_type="MARKET",
                                            quote_id=None, size=size, stop_distance=stop_dist, stop_level=stop_level, trailing_stop=False, trailing_stop_increment=None)
    def closed_level(self, p):
        """Exit level of a position IG closed itself (stop or limit), from the transaction history (matched on the opening level)."""
        try:
            now = utcnow(); tx = self.ig.fetch_transaction_history(trans_type="ALL", from_date=(now - dt.timedelta(days=40)).strftime("%Y-%m-%dT%H:%M:%S"),
                                                                    to_date=now.strftime("%Y-%m-%dT%H:%M:%S"), page_size=200)
            rows = tx.get("transactions", tx) if isinstance(tx, dict) else tx
            for t in rows:
                if str(t.get("transactionType", "")).upper() != "DEAL": continue
                try: ol, cl = float(t.get("openLevel")), float(t.get("closeLevel"))
                except Exception: continue
                if abs(ol - p["entry_ig"]) <= 1e-6 * max(1.0, abs(ol)) + 0.05:
                    return cl, ("IG stop" if p.get("side", 1) * (cl - ol) < 0 else "IG limit") + f" (IG P&L {t.get('profitAndLoss')})"
        except Exception as e: log("transactions:", e)
        return None, None
    def move_stop(self, deal_id, stop_level, limit_level=None):
        """Amend an open position's stop (e.g. to breakeven), keeping its limit."""
        if self.dry or str(deal_id).startswith("dry-"): return {"dealStatus": "DRY"}
        return self.ig.update_open_position(limit_level=limit_level, stop_level=stop_level, deal_id=deal_id)
    def sell(self, deal_id, size, direction="SELL"):
        if self.dry or str(deal_id).startswith("dry-"): return {"dealStatus": "DRY", "level": None, "profit": None}
        return self.ig.close_open_position(deal_id=deal_id, direction=direction, epic=None, expiry=None, level=None, order_type="MARKET", quote_id=None, size=size)

# ------------------------------------------------------------------ book
def load_state():
    s = json.load(open(STATE)) if os.path.exists(STATE) else {}
    s.setdefault("eq", START_EQ); s.setdefault("start", utcnow().strftime("%Y-%m-%d")); s.setdefault("pos", []); return s
def save_state(s): json.dump(s, open(STATE, "w"), indent=1, default=str)
def ledger(row):
    new = not os.path.exists(LEDGER)
    with open(LEDGER, "a") as f:
        if new: f.write("closed,book,market,entered,entry,exit,size,pnl_gbp,days,why\n")
        f.write(",".join(str(row[k]) for k in ("closed", "book", "market", "entered", "entry", "exit", "size", "pnl_gbp", "days", "why")) + "\n")
def notional(s): return sum(p.get("want", p["size"]) * p["entry_ig"] for p in s["pos"] if p.get("entry_ig"))
def size_eq(s):
    """Equity the stakes are sized from: live = the shared pot now (all books' P&L compounded) x this book's share; demo = the sub-book."""
    return s.get("pot_now", START_EQ) * L.share("daily") if LIVE else s["eq"]
def fit(s, stop_pts, atr_ig, mn, name=None):
    """Live (doc 213): (size, want, stop_pts) for a 2%-risk trade. If IG's minimum stake makes the normal stop risk more than 2%, fall back to a
    2 ATR stop (tested: same edge — RSI4 +0.288 vs +0.290, TOM +0.180 vs +0.175 ATR) and take the minimum stake if its risk is within
    max_risk_at_min_stake (config/live_pot.json; = 2% unless DK sets an exception). None = skip."""
    sz, w = size_for(size_eq(s), RISK, stop_pts, mn)
    if not LIVE or sz <= w * 1.0001: return sz, w, stop_pts
    exc = L.C.get("min_stake_exception", {}); on = size_eq(s) < float(exc.get("until_pot", 1e18))   # exceptions end automatically at that pot size
    cap = float(exc.get(name, L.C.get("max_risk_at_min_stake", RISK)) if on else L.C.get("max_risk_at_min_stake", RISK)); st2 = round(min(stop_pts, 2.0 * atr_ig), 1)
    if mn * st2 <= cap * size_eq(s): log(f"fit: minimum {mn}/pt with a 2 ATR stop ({st2} pts) risks £{mn * st2:.2f} ({mn * st2 / size_eq(s):.1%})"); return mn, mn, st2
    log(f"fit: minimum {mn}/pt risks £{mn * st2:.2f} even at 2 ATR (> {cap:.0%}) — skip"); return None
def min_only(book, f_, mn):
    """doc 371 (checker 369 defect 1): live books listed in config book_min_stake_only never place more than IG's minimum stake,
    however calm the market (fit() alone would size CON up to 0.03/pt and TT to 0.10/pt at a £373 pot)."""
    if f_ and LIVE and book in L.C.get("book_min_stake_only", []): return mn, mn, f_[2]
    return f_
def size_for(eq, risk_frac, stop_pts, mn):
    """(stake actually placed, stake the rules intend). IG's minimum is often bigger than 1% of £500 allows, so the demo places the
    minimum and the sub-book counts the result at the INTENDED size (pnl x intended/placed) - the demo measures fills, not luck of size."""
    want = risk_frac * eq / stop_pts; return max(mn, math.floor(want * 100) / 100), want

def close_pos(ig, s, p, mid, why, day):
    side = p.get("side", 1); r = ig.sell(p["deal_id"], p["size"], direction="SELL" if side == 1 else "BUY"); lvl = r.get("level") or mid
    pnl = r.get("profit"); pnl = float(pnl) if pnl not in (None, "") else side * (float(lvl) - p["entry_ig"]) * p["size"]
    pnl = pnl * p.get("want", p["size"]) / p["size"]; s["eq"] += pnl; s["pos"].remove(p)
    if p["book"] == "TPS": s.setdefault("tps", {}); s["tps"]["realised"] = s["tps"].get("realised", 0.0) + pnl
    ledger({"closed": day, "book": p["book"] + ("+" if p.get("is_add") else ""),   # checker 473 fix D: add legs are marked RSI4L+ / IBS+ in the ledger (demo only: is_add is never set on live)
             "market": p["market"], "entered": p["entered"], "entry": p["entry_ig"], "exit": round(float(lvl), 2),
            "size": p["size"], "pnl_gbp": round(pnl, 2), "days": p.get("days", 0), "why": why})
    log(f"CLOSE {p['book']} {p['market']} {why}: {p['size']}/pt {p['entry_ig']} -> {float(lvl):.1f} = £{pnl:+.2f} (book £{s['eq']:.2f})")
    save_state(s)   # doc 371 (checker 369 defect 7): state on disk after every order, not only at the end of the job

def reconcile(ig, s, day):
    """Positions IG closed at their stop since the last run."""
    if ig.dry: return
    live = ig.open_ids()
    for p in [p for p in s["pos"] if p["deal_id"] not in live]:
        lvl, how = ig.closed_level(p); side = p.get("side", 1)
        if lvl is None: lvl, how = p["stop_ig"], "IG stop (level estimated; check IG history)"
        pnl = side * (lvl - p["entry_ig"]) * p.get("want", p["size"]); s["eq"] += pnl; s["pos"].remove(p)
        if p["book"] == "TPS": s.setdefault("tps", {}); s["tps"]["realised"] = s["tps"].get("realised", 0.0) + pnl
        ledger({"closed": day, "book": p["book"] + ("+" if p.get("is_add") else ""), "market": p["market"], "entered": p["entered"], "entry": p["entry_ig"], "exit": round(lvl, 2),
                "size": p["size"], "pnl_gbp": round(pnl, 2), "days": p.get("days", 0), "why": how})
        log(f"CLOSED by IG ({how}): {p['book']} {p['market']} £{pnl:+.2f}")


_GEX = None
def gex_negative():
    """doc 260: S&P dealer gamma from runs/gex (our daily recorder, else SqueezeMetrics history). True if the latest reading
    (no older than 5 days) is negative. In negative gamma S&P daily moves were 2.4x bigger (1.53% vs 0.64%, 2011-26) and the
    RSI(4) dip long made +0.18%/trade (worst -13.1%) against +0.52% (worst -7.2%) in positive gamma."""
    global _GEX
    if _GEX is not None: return _GEX
    _GEX = False
    try:
        import pandas as _pd
        root = os.environ.get("QLAB_ROOT", os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
        # doc 549 (1 Jan 2027, S8; amended by checker 549): SqueezeMetrics first - it is the series the rule was tested on (doc 260, doc 537) and the recorder now refreshes it on every run.
        # Our own reading from Yahoo's option chain is on a different scale and has read negative on 9 of 13 matched days against SqueezeMetrics' 4, so it is the fallback only.
        # In its own try: a missing, empty or malformed SqueezeMetrics file, a blank or non-numeric last reading, or a reading over 5 days old all fall through to the own recorder exactly as before.
        try:
            fs = os.path.join(root, "runs", "gex", "squeezemetrics_dix.csv")
            if os.path.exists(fs):
                q = _pd.read_csv(fs, usecols=["date", "gex"]); now = _pd.Timestamp.utcnow().tz_localize(None)
                q["date"] = _pd.to_datetime(q["date"], errors="coerce"); q["gex"] = _pd.to_numeric(q["gex"], errors="coerce")
                q = q[q["date"].notna() & (q["date"] <= now)].sort_values("date", kind="stable")   # rows with no date or a date in the future are ignored; the latest date decides even if the file is out of order
                if len(q) and (now - q["date"].iloc[-1]).days <= 5 and math.isfinite(float(q["gex"].iloc[-1])):
                    _GEX = float(q["gex"].iloc[-1]) < 0; log(f"dealer gamma: SqueezeMetrics {q['date'].iloc[-1].date()} {float(q['gex'].iloc[-1]) / 1e9:+.2f}bn -> {'negative' if _GEX else 'positive'}"); return _GEX
        except Exception as e: log("gex read (SqueezeMetrics unreadable - using our own recorder):", e)
        f = os.path.join(root, "runs", "gex", "gex_daily.csv")
        if os.path.exists(f):
            g = _pd.read_csv(f); g = g[(g.sym == "_SPX") & (g.net_gex_bn.abs() >= 1.0)]   # skip junk near-zero readings (checker 537: the pre-open recorder run returns -0.02 to -0.15bn on some days, between real readings of 5-130bn; 0.01 let them through and they read as "negative")
            if len(g) and (_pd.Timestamp.utcnow().tz_localize(None) - _pd.Timestamp(g.date.iloc[-1])).days <= 5: _GEX = float(g.net_gex_bn.iloc[-1]) < 0; return _GEX
        g = _pd.read_csv(os.path.join(root, "runs", "gex", "squeezemetrics_dix.csv"))
        if (_pd.Timestamp.utcnow().tz_localize(None) - _pd.Timestamp(g.date.iloc[-1])).days <= 5: _GEX = float(g.gex.iloc[-1]) < 0
    except Exception as e: log("gex read:", e)
    return _GEX
DIP_BOOKS = ("RSI4", "RSI4L", "TPS", "RSI4D")

def open_pos(ig, s, book, name, epic, size, mid, k, stop_pts=None, stop_level=None, extra=None, want=None, risk=None, side=1, limit_pts=None):
    want = size if want is None else want; gneg = False
    if book in DIP_BOOKS and name in IDX and gex_negative():   # doc 260: dealers short gamma -> dip books at half risk
        gneg = True
        want = want * 0.5; risk = risk * 0.5 if risk is not None else None
        if not LIVE: size = max(ig.min_size(epic), math.floor(want * 100) / 100)   # checker 414: half size must not fall below IG's minimum (IG rejects the order)
        log(f"{book} {name}: S&P dealer gamma negative - half size ({want:.4f}/pt)")
    if LIVE:
        if not s.get("entries_ok", True): log(f"SKIP {book} {name}: {s.get('stop_why')}"); return None
        pz, why_p = L.paused(book)   # doc 257: drift pause on this book's own live record
        if pz: log(f"SKIP {book} {name}: {why_p}"); return None
        bm = L.C.get("book_markets", {}).get(book)                      # doc 369 (10 Dec): a live book may be limited to named markets (CON and TT: US 500 only at this pot)
        if bm is not None and name not in bm: log(f"SKIP {book} {name}: live {book} trades only {', '.join(bm)}"); return None
        lim = float(L.C.get("book_loss_limits_gbp", {}).get(book, 0) or 0)   # doc 369: a book switches itself off once its own closed live losses reach its limit (checked before every entry)
        if lim > 0:
            try: lost = float(pd.read_csv(LEDGER).query("book == @book").pnl_gbp.sum()) if os.path.exists(LEDGER) else 0.0
            except Exception: lost = 0.0
            if lost <= -lim: log(f"{book} LOSS LIMIT: live result £{lost:+.2f} is at or beyond -£{lim:.0f} - no new {book} entries until DK restarts it"); return None
        if book == "TPS" and s.get("tps", {}).get("stopped"): log(f"SKIP TPS {name}: TPS stopped at its £ limit (DK restarts it)"); return None
        tps_min = book == "TPS" and L.tier(s.get("pot_now", START_EQ)).get("tps_min_stake", False)
        if size > want * 1.0001 and not tps_min: log(f"SKIP {book} {name}: S&P dealer gamma is negative - index dip entry skipped (deliberate: doc 537, checker 537)" if gneg else f"SKIP {book} {name}: IG minimum {size}/pt is more than {RISK:.0%} risk ({want:.4f}/pt)"); return None
        want = size   # live: the stake placed is the stake counted
    # 22 Nov (doc 254): live 17-19 Nov TPS held US 500 AND Wall Street together = the same bet twice; Wall Street at minimum stake lost
    # £16-19 a trade, 15x the US 500 legs. Rules: one US index market at a time across all books; no Wall Street for TPS under a £1,000 pot.
    if name in US_IDX and book not in ("CON", "TT", "BBD", "RSI4D", "ONF", "BRF"):   # CON (demo measurement book) neither blocks nor is blocked by the one-US-index rule; ONF (demo only, one night, doc 545) likewise; BRF (demo only, checker 569) likewise - it was tested on every index independently and must not take the US slot from IBS
        other = sorted({q["market"] for q in s["pos"] if q["market"] in US_IDX and q["market"] != name and q["book"] not in ("CON", "TT", "BBD", "RSI4D", "ONF", "BRF")})
        if other: log(f"SKIP {book} {name}: already holding {', '.join(other)} (one US index at a time)"); return None
    if book == "TPS" and name == "WALLST" and (s.get("pot_now", START_EQ) if LIVE else s["eq"]) < 1000:
        log(f"SKIP TPS WALLST: minimum stake too big for a pot under £1,000"); return None
    held = ig.account_notional() if LIVE else notional(s)   # live: every book on the account shares one cap on the pot
    if held + want * mid > EXPO * (s.get("pot_now", START_EQ) if LIVE else s["eq"]): log(f"SKIP {book} {name}: exposure cap {EXPO:g}x (whole account)"); return None
    if name in IDX and risk is not None:
        held = sum(q.get("risk", 0.0) for q in s["pos"] if q["market"] in IDX)
        if held + risk > IDX_RISK_CAP * size_eq(s): log(f"SKIP {book} {name}: equity-index risk would be £{held + risk:.2f} > {IDX_RISK_CAP:.0%} of the book"); return None
    kw = {} if side == 1 else {"direction": "SELL"}
    if limit_pts: kw["limit_dist"] = limit_pts
    r = ig.buy(epic, size, stop_dist=stop_pts, stop_level=stop_level, **kw)
    if r.get("dealStatus") not in ("ACCEPTED", "DRY"): log(f"REJECTED {book} {name}: {r.get('reason')}"); return None
    lvl = float(r["level"]) if r.get("level") else mid
    p = {"book": book, "market": name, "deal_id": r["dealId"], "size": size, "entry_ig": lvl, "entered": utcnow().strftime("%Y-%m-%d"), "days": 0,
         "stop_ig": stop_level if stop_level else lvl - side * stop_pts, "k": k, "want": want, "risk": risk or 0.0, "side": side}
    if limit_pts: p["limit_ig"] = lvl + side * limit_pts   # take-profit: above a long's entry, BELOW a short's
    if extra: p.update(extra)
    s["pos"].append(p); log(f"OPEN {'SHORT ' if side == -1 else ''}{book} {name} {size}/pt (counted at {want:.4f}/pt) at {lvl:.1f} stop {p['stop_ig']:.1f}"); save_state(s); return p

def tps_check(ig, s, hist_fn=None):
    """Live (doc 214, DK 10 Nov 08:22): TPS book stop. Realised + open TPS P&L <= -tps_stop (£100 while the pot is under £1,000) ->
    close every TPS position and take no new ladders until DK restarts TPS (set state tps.stopped = false)."""
    t = s.setdefault("tps", {}); today = utcnow().strftime("%Y-%m-%d"); mine = {p["deal_id"]: p for p in s["pos"] if p["book"] == "TPS"}
    bid = {x["position"]["dealId"]: float(x["market"]["bid"]) for x in ig.ig.fetch_open_positions()["positions"] if x["position"]["dealId"] in mine}
    t["open"] = round(sum((bid[d] - p["entry_ig"]) * p["size"] for d, p in mine.items() if d in bid), 2)
    tot = t.get("realised", 0.0) + t["open"]
    if t.get("day") != today: t["day"], t["day_start"] = today, tot
    if t.get("stopped") and L.C.get("risk_tiers", {}).get("tps_auto_restart", False) and hist_fn is not None:
        h = hist_fn("US500"); h = h[h.index < pd.Timestamp(utcnow().date())]
        if len(h) > 200 and h.close.iloc[-1] > h.close.rolling(200).mean().iloc[-1]:
            t["stopped"], t["base"] = False, tot; log(f"TPS RESTART: US 500 back above its 200-day average — fresh £ limit from TPS £{tot:+.2f}")
    tot = tot - t.get("base", 0.0)   # the stop counts from the last (re)start
    lim = L.tps_stop(s.get("pot_now", START_EQ)); log(f"TPS book £{tot:+.2f} (realised {t.get('realised', 0.0):+.2f}, open {t['open']:+.2f}); stop at -£{lim:.0f}{' — STOPPED' if t.get('stopped') else ''}")
    if not t.get("stopped") and tot <= -lim:
        t["stopped"] = True; log(f"TPS STOP: £{tot:.2f} <= -£{lim:.0f} — closing every TPS position; no new ladders until DK restarts TPS")
        for d, p in mine.items():
            try: close_pos(ig, s, p, bid.get(d, p["entry_ig"]), "TPS book stop", utcnow().date())
            except Exception: log("TPS stop close failed:", traceback.format_exc())

# ------------------------------------------------------------------ jobs
ADD_RULE = (not LIVE) and os.environ.get("IG_ADD_RULE") == "1"   # docs 467a/473 (26 Dec): DEMO ONLY registered test - one more unit on an RSI4L trade still under water after day 3, and on an IBS trade under water at the close of day 2. Never on live.
OPEN_BOOKS = ("RSI4", "RSI4L", "TPS", "RSI4D")            # price-based signals: decided on the FINAL daily close, traded at the next open (doc 206 review)
CLOSE_BOOKS = ("TOM", "SANTA", "HALLO")  # date-based signals (known in advance): traded about 20 min before the close
TPS_RUNGS = int(L.C.get("tps_rungs", 4)) if LIVE else 4   # doc 216: 3 rungs keeps ~77% of the profit, halves the worst loss
IDX_RISK_CAP = L.IDX_CAP if LIVE else 0.06   # total risk on the five equity indices at once (they move together: ~2-3 independent bets)

def s3_flags(d):
    """S3 (docs 279-281): RSI(2) < 10 in DK v2's context (uptrend: close above the 50- and 200-day, OR deep flush: close <= 85% of the
    20-day high), close in the bottom quarter of the day's range (IBS < 0.25), and not a > 3-sigma shock day. Buy the close; sell the
    first close above the 5-day mean, 10-day limit; stop 3 daily sigmas under the entry (indices: doc 279 risk table, +0.41%/trade with it,
    worst -14%). Backtest on the 7 indices 2000-26 (IBS + no-shock): +0.73%/trade, PF 2.18; strongest when the S&P is below its 200-day."""
    c = d.close; sig = c.pct_change().rolling(14).std().shift(1); m50 = c.rolling(50).mean(); m200 = c.rolling(200, min_periods=150).mean()
    up = (c > m50) & (c > m200); deep = c <= d.high.rolling(20).max() * 0.85; ibs = (c - d.low) / (d.high - d.low).replace(0, np.nan)
    shock = c.pct_change() <= -3 * sig
    return (d.r2 < 10) & (up | deep) & (ibs < 0.25) & ~shock, sig, up, deep, ibs

def s3_close(ig, s, name, epic, d, k, mid, day):
    b = d.iloc[-1]; ent, sig, up, deep, ibs = s3_flags(d)
    for p in [p for p in s["pos"] if p["market"] == name and p["book"] == "S3"]:
        p["days"] = int((d.index > pd.Timestamp(p["entered"])).sum())
        if b.close > b.ma5: close_pos(ig, s, p, mid, "close > 5-day mean", day.date())
        elif p["days"] >= MAXD["S3"]: close_pos(ig, s, p, mid, f"{p['days']} days", day.date())
    log(f"S3 {name}: RSI2 {b.r2:.1f} IBS {ibs.iloc[-1]:.2f} {'uptrend' if up.iloc[-1] else ('deep flush' if deep.iloc[-1] else 'no context')} sigma {sig.iloc[-1]:.4f} -> {'ENTRY' if bool(ent.iloc[-1]) else 'no entry'}")
    if not bool(ent.iloc[-1]) or any(q["book"] == "S3" and q["market"] == name for q in s["pos"]): return
    stop_pts = round(3 * float(sig.iloc[-1]) * mid, 1); atr_ig = b.atr / k
    f_ = fit(s, stop_pts, atr_ig, ig.min_size(epic), name)
    if f_: sz, w, stp = f_; open_pos(ig, s, "S3", name, epic, sz, mid, k, stop_pts=stp, want=w, risk=w * stp, extra={"tier": "A" if not up.iloc[-1] else "B"})

def ibs_close(ig, s, name, epic, d, k, mid, day):
    """IBS book (doc 306; published by QuantifiedStrategies / Pagonidis): buy the close when the day closes in the bottom 20% of its range
    (IBS < 0.2); sell at the first close above the previous day's high, or after 5 days. Disaster stop 5 ATR. Backtest 2000-26 at IG costs:
    US Tech 100 +0.40%/trade (t 3.9; hold-out 2016-26 t 4.9), US500 +0.23% (t 3.1). Compounded at 1x: NQ 11.9%/yr, worst DD -64% (2000-02),
    -22% from 2003."""
    b = d.iloc[-1]; ibs = (b.close - b.low) / (b.high - b.low) if b.high > b.low else 0.5
    _adds = []
    for p in [p for p in s["pos"] if p["market"] == name and p["book"] == "IBS"]:
        p["days"] = int((d.index > pd.Timestamp(p["entered"])).sum())
        if b.close > d.high.iloc[-2]: close_pos(ig, s, p, mid, "close above the prior day's high", day.date())
        elif p["days"] >= MAXD["IBS"]: close_pos(ig, s, p, mid, f"{p['days']} days", day.date())
        elif b.close > d.close.iloc[-2] and not p.get("half"):
            # doc 322 (DK's staggered selling; checker 4 Dec: Sharpe NQ 1.16 -> 1.30, US500 0.81 -> 0.98, drawdown a quarter smaller):
            # sell HALF at the first up close, the rest at the usual exit. If the stake is too small to halve at IG's minimum, sell it all.
            mn = ig.min_size(epic) if not ig.dry else 0.01; half = round(p["size"] / 2, 2)
            if half >= mn and round(p["size"] - half, 2) >= mn:
                side = p.get("side", 1); r = ig.sell(p["deal_id"], half, direction="SELL" if side == 1 else "BUY"); lvl = r.get("level") or mid
                pnl = r.get("profit"); pnl = float(pnl) if pnl not in (None, "") else side * (float(lvl) - p["entry_ig"]) * half
                pnl = pnl * p.get("want", p["size"]) / p["size"]; s["eq"] += pnl
                p["want"] = p.get("want", p["size"]) * (p["size"] - half) / p["size"]; p["size"] = round(p["size"] - half, 2); p["half"] = True
                ledger({"closed": day.date(), "book": "IBS", "market": name, "entered": p["entered"], "entry": p["entry_ig"], "exit": round(float(lvl), 2),
                        "size": half, "pnl_gbp": round(pnl, 2), "days": p["days"], "why": "half out at the first up close"})
                log(f"HALF OUT IBS {name} first up close: {half}/pt {p['entry_ig']} -> {float(lvl):.1f} = £{pnl:+.2f}; {p['size']}/pt left (book £{s['eq']:.2f})")
            # 4 Dec (doc 346): a stake too small to halve is HELD for the usual exit. Selling it all at the first up close (the earlier code) is a different,
            # weaker rule: US 500 2020-26 +0.15% a trade against +0.25% (src/research/ibs_live_form.py).
        if ADD_RULE and name != "RUT" and p in s["pos"] and p["days"] == 2 and not p.get("is_add") and not p.get("add_done") and mid < p["entry_ig"]: _adds.append(p)
    for p in _adds:   # the add: the stake still held, same stop, same entry date so it leaves with the position; never halved
        p["add_done"] = True   # checker 473 fix A: flag BEFORE the order - open_pos writes the state file, so a rerun of this job cannot add twice
        q = open_pos(ig, s, "IBS", name, epic, p["size"], mid, k, stop_level=p["stop_ig"], want=p.get("want", p["size"]), risk=(p.get("want", p["size"]) * max(mid - p["stop_ig"], 0.0) if name in IDX else None), extra={"entered": p["entered"], "is_add": True, "half": True})
        if q: log(f"ADD IBS {name}: day 2, {mid:.1f} below entry {p['entry_ig']:.1f} - one more {p['size']}/pt (demo test, doc 473)")
        else: p.pop("add_done", None)
    log(f"IBS {name}: IBS {ibs:.2f} -> {'ENTRY' if ibs < IBS_TH(name) else 'no entry'}")
    if ibs >= IBS_TH(name) or any(q["book"] == "IBS" and q["market"] == name for q in s["pos"]): return
    atr_ig = b.atr / k
    if LIVE:
        mn = ig.min_size(epic); stp5 = round(5 * atr_ig, 1); cap = float(L.C.get("max_risk_at_min_stake", RISK)); ex = L.C.get("ibs_exception", {})
        lim = float(ex.get("book_loss_limit_gbp", 0) or 0)
        if lim > 0:                                                  # DK 4 Dec 17:55 (doc 348): IBS switches itself off once its own live losses reach the limit
            try: lost = float(pd.read_csv(LEDGER).query("book == 'IBS'").pnl_gbp.sum()) if os.path.exists(LEDGER) else 0.0
            except Exception: lost = 0.0
            if lost <= -lim: log(f"IBS LOSS LIMIT: IBS live result £{lost:+.2f} is at or beyond -£{lim:.0f} - no new IBS entries until DK restarts it (doc 348)"); return
        if mn * stp5 > cap * size_eq(s):
            # doc 346: live IBS trades only with its tested 5 ATR stop (no 2 ATR fallback: about half the profit in the test). Where one minimum lot
            # with that stop is over the normal risk limit it is taken only on the markets DK has allowed (config ibs_exception), up to its own cap.
            if name in ex.get("markets", []) and mn * stp5 <= float(ex.get("max_risk_frac", 0)) * size_eq(s):
                log(f"IBS {name}: minimum {mn}/pt with the 5 ATR stop ({stp5:.0f} pts) risks £{mn * stp5:.2f} ({mn * stp5 / size_eq(s):.1%}) - allowed by the IBS exception (DK 4 Dec)")
                open_pos(ig, s, "IBS", name, epic, mn, mid, k, stop_pts=stp5, want=mn, risk=None, extra={"exception": True, "risk_gbp": round(mn * stp5, 2)}); return
            log(f"SKIP IBS {name}: IG minimum {mn}/pt with the 5 ATR stop ({stp5:.0f} pts) risks £{mn * stp5:.2f} > {cap:.0%} of £{size_eq(s):.0f}" + (f" and over the exception cap {float(ex.get('max_risk_frac', 0)):.0%}" if name in ex.get("markets", []) else "")); return
    f_ = fit(s, round(5 * atr_ig, 1), atr_ig, ig.min_size(epic), name)
    if f_: sz, w, stp = f_; open_pos(ig, s, "IBS", name, epic, sz, mid, k, stop_pts=stp, want=w, risk=w * stp)

def con_sleeves(d, mdd=False):
    """Which of the five published sleeves are in a trade AFTER the last bar's close (doc 306 rules, unchanged; same logic as
    src/research/published_daily_index.py trades(): enter at a signal close, exit at the first later close meeting the sleeve's exit, no entry on an exit day)."""
    c, h, l = d.close, d.high, d.low; ma200 = c.rolling(200).mean(); ma5 = c.rolling(5).mean(); r2 = rsi(c, 2); up = c > ma200
    cr = r2 + r2.shift(1); hi7 = c.rolling(7).max()
    lhll = (h < h.shift(1)) & (h.shift(1) < h.shift(2)) & (h.shift(2) < h.shift(3)) & (l < l.shift(1)) & (l.shift(1) < l.shift(2)) & (l.shift(2) < l.shift(3))
    r3 = (r2 < r2.shift(1)) & (r2.shift(1) < r2.shift(2)) & (r2.shift(2) < 60) & (r2 < 10)
    mon = (pd.Series(c.index.dayofweek, index=c.index) == 0) & (c < c.shift(1))
    S = {"Double 7s": (up & (c == c.rolling(7).min()), c >= hi7), "Cumulative RSI2": (up & (cr < 35), r2 > 65),
         "3-Day High/Low": (up & (c < ma5) & lhll, c > ma5), "R3": (up & r3, r2 > 70), "Turnaround Tuesday": (mon, pd.Series(True, index=c.index))}
    if mdd:   # register 032 / checker 568 (2 Jan 2027), DEMO ONLY, US Tech 100 only: Multiple Days Down with no 200-day rule as a sixth vote (4 of the last 5 closes down and under the 5-day mean; out above the 5-day mean)
        S["Multiple Days Down"] = (((c < c.shift(1)).astype(int).rolling(5).sum() >= 4) & (c < ma5), c > ma5)
    on = []
    for nm, (e, x) in S.items():
        E = e.fillna(False).values; X = x.fillna(False).values; inn = False
        for i in range(max(0, len(E) - 400), len(E)):
            if inn:
                if X[i]: inn = False
            elif E[i]: inn = True
        if inn: on.append(nm)
    return on

def con_close(ig, s, name, epic, d, k, mid, day):
    """Connors stack, tradeable form (doc 337): hold ONE position while at least one of the five published dip sleeves is in a trade; flat
    otherwise. Tested at 1x, close to close, IG costs: US Tech 100 +8.9%/yr 2000-15 (worst DD -23%), +9.1%/yr 2016-26 (-15.6%, 9 of 11 years up);
    US500 +5.8% / +7.2% (-21.5% / -15.5%). In the market about a third of the time. Disaster stop 5 ATR (not in the test). DEMO ONLY."""
    on = con_sleeves(d, mdd=(not LIVE and name == "NQ" and os.environ.get("IG_CON_MDD", "") == "1")); held = [p for p in s["pos"] if p["market"] == name and p["book"] == "CON"]
    log(f"CON {name}: sleeves on: {', '.join(on) if on else 'none'}")
    for p in held:
        p["days"] = int((d.index > pd.Timestamp(p["entered"])).sum())
        if not on: close_pos(ig, s, p, mid, "no sleeve in a trade", day.date())
    if not on or held: return
    atr_ig = d.atr.iloc[-1] / k; f_ = fit(s, round(5 * atr_ig, 1), atr_ig, ig.min_size(epic), name)
    f_ = min_only("CON", f_, ig.min_size(epic))
    # After IG stops CON out, the next close re-opens it while any sleeve is still on, with a fresh stop: this is the tested rule (checker 369 s.3).
    if f_: sz, w, stp = f_; open_pos(ig, s, "CON", name, epic, sz, mid, k, stop_pts=stp, want=w, extra={"sleeves": "+".join(on)}, risk=w * stp if LIVE else None)

def tt_close(ig, s, name, epic, d, k, mid, day):
    """Turnaround Tuesday (QuantifiedStrategies; doc 306: US Tech 100 +5.3%/yr, t 3.2, US500 +4.3%, 2000-26 at IG costs): Monday closes below
    Friday's close -> buy Monday's close, sell the next close. One night. Disaster stop 3 daily sigmas (not in the test). DEMO ONLY."""
    for p in [p for p in s["pos"] if p["market"] == name and p["book"] == "TT"]:
        p["days"] = int((d.index > pd.Timestamp(p["entered"])).sum())
        if p["days"] >= 1: close_pos(ig, s, p, mid, "next close", day.date())
    sig = bool(d.index[-1].dayofweek == 0 and d.close.iloc[-1] < d.close.iloc[-2]); log(f"TT {name}: {'down Monday -> ENTRY' if sig else 'no entry'}")
    if not sig or any(q["book"] == "TT" and q["market"] == name for q in s["pos"]): return
    if name in ("WALLST", "DAX", "FTSE") and not bool(d.close.iloc[-1] < d.close.rolling(200).mean().iloc[-1]): log(f"TT {name}: above its 200-day - weak-market version only on this market (doc 411), no entry"); return
    # LIVE AND DEMO from 22 Dec 2026 (doc 428; DK 22 Dec 12:32 Barbados "1 and 2 yes I'm happy with your suggestions"): take the trade only after a bad week
    # (last completed Mon-Fri week closed down more than 2%) or a hard Monday (down more than 1%). The other down Mondays made nothing: S&P 500
    # 1953-99 -0.08% a trade (851), US 500 2000-26 +0.01% (393); kept trades +0.48% (192). Checker 428: stands.
    wk = d.close.iloc[:-1].resample("W-FRI").last().dropna(); bw = bool(len(wk) > 1 and wk.iloc[-1] / wk.iloc[-2] - 1 < -0.02); hard = bool(d.close.iloc[-1] / d.close.iloc[-2] - 1 < -0.01)
    if not (bw or hard): log(f"TT {name}: quiet Monday (no bad week, down less than 1%) - skipped (doc 428)"); return
    log(f"TT {name}: kept - {'bad week' if bw else ''}{' and ' if bw and hard else ''}{'hard Monday' if hard else ''}")
    sd = float(d.close.pct_change().rolling(14).std().iloc[-1]); atr_ig = d.atr.iloc[-1] / k
    f_ = fit(s, round(3 * sd * mid, 1), atr_ig, ig.min_size(epic), name)
    f_ = min_only("TT", f_, ig.min_size(epic))
    if not LIVE:   # DEMO ONLY (doc 426): the Monday after a week that closed down more than 2% -> double size. S&P 500 + Nasdaq 2000-26: +0.80% a trade after such a week v +0.07% otherwise (checker 426). Live sizing unchanged; DK's decision.
        log(f"TT {name}: bad-week flag {'ON -> double size (demo test, doc 426)' if bw else 'off'}")
        if f_ and bw: f_ = (round(f_[0] * 2, 2), f_[1] * 2, f_[2])
    if f_: sz, w, stp = f_; open_pos(ig, s, "TT", name, epic, sz, mid, k, stop_pts=stp, want=w, risk=w * stp if LIVE else None, **({} if LIVE else {"extra": {"badweek": bw}}))

def onf_one_night(day):
    """ONF (demo only, doc 545): True if the New York Stock Exchange trades on the calendar day after `day`, so the hold is ONE night (doc 284's evidence is
    per single night; the overnight engine has the same rule). NYSE full-day holidays by rule; a one-off closure (e.g. a day of mourning) is not known here."""
    from pandas.tseries.holiday import AbstractHolidayCalendar, Holiday, nearest_workday, sunday_to_monday, USMartinLutherKingJr, USPresidentsDay, GoodFriday, USMemorialDay, USLaborDay, USThanksgivingDay
    class _NYSE(AbstractHolidayCalendar):
        rules = [Holiday("NewYear", month=1, day=1, observance=sunday_to_monday), USMartinLutherKingJr, USPresidentsDay, GoodFriday, USMemorialDay,
                 Holiday("Juneteenth", month=6, day=19, start_date="2022-06-19", observance=nearest_workday), Holiday("July4", month=7, day=4, observance=nearest_workday),
                 USLaborDay, USThanksgivingDay, Holiday("Christmas", month=12, day=25, observance=nearest_workday)]
    nxt = pd.Timestamp(day) + pd.Timedelta(days=1)
    return bool(nxt.dayofweek < 5 and not len(_NYSE().holidays(nxt, nxt)))

def job_close(ig, s, group, hist_fn):
    """Calendar books: exits after their fixed number of days, entries on their known dates; USCL exits at the European close."""
    day = pd.Timestamp(utcnow().date())
    for name, (tk, epic, g) in sorted(MKT.items(), key=lambda kv: kv[0] != "NQ"):   # US Tech 100 first: under the one-US-index rule the first signal takes
        # the slot, and IBS is worth most there (4 Dec: US 500 took it and blocked the US Tech 100 entry)
        if g != group: continue
        try:
            snap = ig.snap(epic)
            if snap.get("marketStatus") != "TRADEABLE": log(f"{name}: market {snap.get('marketStatus')} — skipped"); continue
            for p in [p for p in s["pos"] if p["market"] == name and p["book"] == "TT" and str(p["entered"]) < str(day.date())]:
                # doc 371 (checker 369 defect 6): the one-night exit comes first and needs no price history, so a data failure cannot leave it on
                p["days"] = max(int(p.get("days", 0)), 1); close_pos(ig, s, p, (float(snap["bid"]) + float(snap["offer"])) / 2, "next close", day.date())
            d, k, mid = today_bar(hist_fn(name), snap, day); b = d.iloc[-1]; atr_ig = b.atr / k
            for p in [p for p in s["pos"] if p["market"] == name and p["book"] in CLOSE_BOOKS]:
                p["days"] = int((d.index > pd.Timestamp(p["entered"])).sum())
                if p["days"] >= MAXD[p["book"]]: close_pos(ig, s, p, mid, f"{p['days']} days", day.date())
            for bk in CLOSE_BOOKS:
                if bk not in BOOKS or name not in BOOKS[bk] or any(q["book"] == bk and q["market"] == name for q in s["pos"]): continue
                if not bool(entries(d, bk, name).iloc[-1]): continue
                f_ = fit(s, round(STOP_ATR[bk] * atr_ig, 1), atr_ig, ig.min_size(epic), name)
                if f_: sz, w, stop_pts = f_; open_pos(ig, s, bk, name, epic, sz, mid, k, stop_pts=stop_pts, want=w, risk=w * stop_pts)
            if "S3" in BOOKS and name in BOOKS["S3"]:   # same bar, same market (never a stale d)
                try: s3_close(ig, s, name, epic, d, k, mid, day)
                except Exception: log(f"S3 {name} failed:", traceback.format_exc())   # one book failing must not skip the others (checker 369)
            if "IBS" in BOOKS and name in BOOKS["IBS"]:
                try: ibs_close(ig, s, name, epic, d, k, mid, day)
                except Exception: log(f"IBS {name} failed:", traceback.format_exc())   # one book failing must not skip the others (checker 369)
            if "CON" in BOOKS and name in BOOKS["CON"]:
                try: con_close(ig, s, name, epic, d, k, mid, day)
                except Exception: log(f"CON {name} failed:", traceback.format_exc())   # one book failing must not skip the others (checker 369)
            if "TT" in BOOKS and name in BOOKS["TT"]:
                try: tt_close(ig, s, name, epic, d, k, mid, day)
                except Exception: log(f"TT {name} failed:", traceback.format_exc())   # one book failing must not skip the others (checker 369)
            if "ONF" in BOOKS and name in BOOKS["ONF"] and not any(q["book"] == "ONF" for q in s["pos"]):
                # doc 284: daily RSI(2) < 10 on today's (near-final) close -> hold overnight, sell at the next 09:35 NY open. Alpaca 2021-26 net of IG
                # spread + funding: QQQ +29 bp/night (t 2.7), SPY +19.5 bp (t 2.4), every year positive.
                if d.r2.iloc[-1] < 10 and not onf_one_night(day): log(f"SKIP ONF {name}: the next US session is not tomorrow (weekend or holiday) - no hold tonight (doc 545)")
                elif d.r2.iloc[-1] < 10:
                    sig = float(d.close.pct_change().rolling(14).std().iloc[-1]); stop_pts = round(3 * sig * mid, 1)
                    f_ = fit(s, stop_pts, b.atr / k, ig.min_size(epic), name)
                    if f_: sz, w, stp = f_; open_pos(ig, s, "ONF", name, epic, sz, mid, k, stop_pts=stp, want=w, risk=w * stp if LIVE else None)   # doc 545: on demo ONF (measurement book, one night) neither uses nor is refused by the equity-index risk cap, as TT and RSI4D on demo (checker 414)
        except Exception: log(f"{name} failed:", traceback.format_exc())
    if group == "eu":
        for p in [p for p in s["pos"] if p["book"] == "USCL"]:
            try: close_pos(ig, s, p, (lambda sn: (float(sn["bid"]) + float(sn["offer"])) / 2)(ig.snap(MKT[p["market"]][1])), "European close", day.date())
            except Exception: log("USCL close failed:", traceback.format_exc())

def job_open(ig, s, group, hist_fn):
    """Dip books (RSI2, TPS): every decision uses the last FINAL daily bar (yesterday's close); exits, ladder rungs and entries are all
    traded now, at the open. Backtest of exactly this (doc 206): RSI2 t 4.14, 19/26 years; TPS t 4.85, 21/26 years."""
    day = pd.Timestamp(utcnow().date())
    # doc 220 (regime layer, reviewer 2 sec. 4): no NEW dip-book positions (RSI4, TPS first rung) while the US 500 closed below its 200-day.
    # Out of sample 2008-26: RSI4 +303 -> +323 (Sharpe 0.88 -> 0.97), TPS +178 -> +189 (0.51 -> 0.57); exits and open ladders unaffected.
    bear = False
    try:
        sp = hist_fn("US500"); sp = sp[sp.index < day]; bear = bool(sp.close.iloc[-1] < sp.close.rolling(200).mean().iloc[-1])
        if bear: log(f"REGIME: US 500 {sp.close.iloc[-1]:.1f} below its 200-day {sp.close.rolling(200).mean().iloc[-1]:.1f} — no new dip-book entries today")
    except Exception as e: log("regime check failed (no filter today):", e)
    for name, (tk, epic, g) in MKT.items():
        if g != group: continue
        try:
            snap = ig.snap(epic)
            if snap.get("marketStatus") != "TRADEABLE": log(f"{name}: market {snap.get('marketStatus')} — skipped"); continue
            mid = (float(snap["bid"]) + float(snap["offer"])) / 2
            for p in [p for p in s["pos"] if p["market"] == name and p["book"] == "ONF"]:   # doc 545: the one-night exit comes first and needs no price history (as TT's, checker 369 defect 6)
                close_pos(ig, s, p, mid, "next cash open (overnight hold done)", day.date())
            h = hist_fn(name); d = add_ind(h[h.index < day].copy()); b = d.iloc[-1]
            k = b.close / mid; atr_ig = b.atr / k
            log(f"{name}: final close {d.index[-1].date()} {b.close:.1f} RSI2 {b.r2:.1f} RSI4 {b.r4:.1f} 5d {b.ma5:.1f} 200d {b.ma200:.1f} ATR {b.atr:.1f} | IG open {mid:.1f}")
            for p in [p for p in s["pos"] if p["market"] == name and p["book"] in OPEN_BOOKS + ("TPSS", "LBS", "INS", "BRF")]:
                p["days"] = int((d.index >= pd.Timestamp(p["entered"])).sum()); why = None
                if p["book"] in ("RSI4", "RSI4L", "RSI2", "RSI4D") and b.r4 > 55: why = "RSI(4) > 55"
                if p["book"] == "TPS":
                    rungs = [q for q in s["pos"] if q["book"] == "TPS" and q["market"] == name]
                    avg = sum(q["entry_ig"] * q["size"] for q in rungs) / sum(q["size"] for q in rungs)
                    if b.r2 > 70: why = "RSI2 > 70"
                    elif b.close / k <= avg * (1 - float(os.environ.get("IG_TPS_KILL", "0.15"))): why = f"{100*float(os.environ.get('IG_TPS_KILL', '0.15')):.0f}% below avg"   # 27 Nov (doc 268): IG_TPS_KILL=0.10 on demo (same mean, worst episode -11.4% vs -14.8%)
                if p["book"] == "TPSS":
                    rungs = [q for q in s["pos"] if q["book"] == "TPSS" and q["market"] == name]
                    avg = sum(q["entry_ig"] * q["size"] for q in rungs) / sum(q["size"] for q in rungs)
                    if b.r2 < 30: why = "RSI2 < 30"
                    elif b.close / k >= avg * 1.15: why = "15% above avg"
                if p["book"] == "LBS" and b.close > d.close.rolling(10).max().shift(1).iloc[-1]: why = "close above the 10-day high"
                if p["book"] == "BRF" and b.r4 < 45: why = "RSI(4) < 45"
                if p["book"] == "INS" and not p.get("be") and b.close / k <= p["entry_ig"] - p.get("atr_ig", atr_ig):   # dropped back 1 ATR -> stop to breakeven
                    try: ig.move_stop(p["deal_id"], round(p["entry_ig"], 1), p.get("limit_ig")); p["be"] = True; p["stop_ig"] = p["entry_ig"]; log(f"INS {name}: dropped back 1 ATR — stop moved to breakeven {p['entry_ig']:.1f}")
                    except Exception as e: log("INS breakeven move failed (will close at breakeven instead):", e); p["be"] = True; p["stop_ig"] = p["entry_ig"]
                if p["book"] == "INS" and p.get("be") and mid >= p["entry_ig"]: why = "back to breakeven"
                if why is None and p["days"] >= MAXD[p["book"]]: why = f"{p['days']} days"
                if why: close_pos(ig, s, p, mid, why, day.date())
                elif ADD_RULE and name != "RUT" and p["book"] == "RSI4L" and p["days"] == 4 and not p.get("is_add") and not p.get("add_done") and mid - float(snap.get("netChange") or 0) < p["entry_ig"]:
                    # the open after the close of day 3 (entry day = day 0), THAT CLOSE below entry (IG's own previous close = mid - netChange; checker 473 fix B: b.close / k is only this morning's mid),
                    # RSI(4) not above 55 (else it would have exited): one equal unit, same stop, same entry date so it leaves with the position. Counts inside the index risk cap (fix C).
                    pc_ = mid - float(snap.get("netChange") or 0); p["add_done"] = True   # fix A: flag before the order (open_pos saves the state)
                    q = open_pos(ig, s, "RSI4L", name, epic, p["size"], mid, k, stop_level=p["stop_ig"], want=p.get("want", p["size"]), risk=(p.get("want", p["size"]) * max(mid - p["stop_ig"], 0.0) if name in IDX else None), extra={"entered": p["entered"], "is_add": True})
                    if q: log(f"ADD RSI4L {name}: day 3 close {pc_:.1f} below entry {p['entry_ig']:.1f} - one more {p['size']}/pt (demo test, doc 473)")
                    else: p.pop("add_done", None)
            if "BBD" in BOOKS and name in BOOKS["BBD"]:
                # BBD (doc 295, src/engine/strategies/daily_set.py Bollinger long calm): final close below the lower 20-day 2-sd band -> buy this open;
                # sell at the open after a close at or above the 20-day mean; no new entry when 20-day volatility is above 1.5x its 250-day median.
                c_ = d.close; ma20 = c_.rolling(20).mean().iloc[-1]; sd20 = c_.rolling(20).std().iloc[-1]; v_ = c_.pct_change().rolling(20).std()
                wild = bool(v_.iloc[-1] > 1.5 * v_.rolling(250, min_periods=120).median().iloc[-1])
                for p in [q for q in s["pos"] if q["book"] == "BBD" and q["market"] == name]:
                    p["days"] = int((d.index >= pd.Timestamp(p["entered"])).sum())
                    if b.close >= ma20: close_pos(ig, s, p, mid, "close back at the 20-day mean", day.date())
                    elif p["days"] >= MAXD["BBD"]: close_pos(ig, s, p, mid, f"{p['days']} days", day.date())
                sigb = bool(b.close < ma20 - 2 * sd20); log(f"BBD {name}: close {b.close:.1f} lower band {ma20 - 2 * sd20:.1f} mean {ma20:.1f} {'wild' if wild else 'calm'} -> {'ENTRY' if sigb and not wild else 'no entry'}")
                if sigb and not wild and not any(q["book"] == "BBD" and q["market"] == name for q in s["pos"]):
                    f_ = fit(s, round(5 * atr_ig, 1), atr_ig, ig.min_size(epic), name)
                    if f_: sz, w, stp = f_; open_pos(ig, s, "BBD", name, epic, sz, mid, k, stop_pts=stp, want=w)
            tps = [q for q in s["pos"] if q["book"] == "TPS" and q["market"] == name]
            if tps and len(tps) < TPS_RUNGS and b.close < tps[-1].get("sig_close", 1e18):
                n_ = len(tps) + 1
                open_pos(ig, s, "TPS", name, epic, max(ig.min_size(epic), round(tps[0]["unit"] * n_, 2)), mid, k, stop_level=tps[0]["stop_ig"],
                         extra={"unit": tps[0]["unit"], "unitw": tps[0]["unitw"], "sig_close": float(b.close)}, want=tps[0]["unitw"] * n_, risk=0.15 * tps[0]["unitw"] * n_ * mid)
            # TPSS (doc 221, demo only): short ladder mirror of TPS — the market below its 200-day AND the US 500 below its 200-day, RSI(2) > 75 on two
            # closes -> short 10% of the budget; each HIGHER close adds 20/30/40%; exit RSI(2) < 30, 30 days, or 15% above the average short price.
            if "TPSS" in BOOKS and name in BOOKS["TPSS"]:
                ss = [q for q in s["pos"] if q["book"] == "TPSS" and q["market"] == name]
                if ss and len(ss) < TPS_RUNGS and b.close > ss[-1].get("sig_close", -1e18):
                    n_ = len(ss) + 1
                    open_pos(ig, s, "TPSS", name, epic, max(ig.min_size(epic), round(ss[0]["unit"] * n_, 2)), mid, k, stop_level=ss[0]["stop_ig"], side=-1,
                             extra={"unit": ss[0]["unit"], "unitw": ss[0]["unitw"], "sig_close": float(b.close)}, want=ss[0]["unitw"] * n_, risk=0.15 * ss[0]["unitw"] * n_ * mid)
                elif not ss and bear and b.close < b.ma200 and b.r2 > 75 and d.r2.iloc[-2] > 75:
                    mn = ig.min_size(epic); unitw = TPS_RISK * size_eq(s) / (sum(range(1, TPS_RUNGS + 1)) * 0.15 * mid); unit = max(mn, math.floor(unitw * 100) / 100)
                    open_pos(ig, s, "TPSS", name, epic, unit, mid, k, stop_level=round(mid * 1.20, 1), side=-1,
                             extra={"unit": unit, "unitw": unitw, "sig_close": float(b.close)}, want=unitw, risk=0.15 * unitw * mid)
            # LBS (doc 222, demo only): an ESTABLISHED long bear in this market — its 200-day average lower than 60 days ago AND the close >= 15% below the
            # 1-year high — plus close below the 200-day and below the prior 20-day low -> short at the open; exit close above the 10-day high, 60 days; stop 2 ATR.
            if "LBS" in BOOKS and name in BOOKS["LBS"] and not any(q["book"] == "LBS" and q["market"] == name for q in s["pos"]):
                m200 = d.close.rolling(200).mean(); est = m200.iloc[-1] < m200.iloc[-61] and b.close <= 0.85 * d.close.rolling(252).max().iloc[-1]
                if est and b.close < b.ma200 and b.close < d.low.rolling(20).min().shift(1).iloc[-1]:
                    log(f"LBS {name}: established long bear (200-day falling, {100 * (1 - b.close / d.close.rolling(252).max().iloc[-1]):.0f}% below the 1-year high) + 20-day breakdown")
                    sp_ = round(2.0 * atr_ig, 1); sz, w = size_for(size_eq(s), RISK, sp_, ig.min_size(epic))
                    open_pos(ig, s, "LBS", name, epic, sz, mid, k, stop_pts=sp_, want=w, risk=w * sp_, side=-1)
            # BRF (doc 221 G1, demo only): US 500 below its 200-day AND this market below its own 200-day AND RSI(4) > 75 at the final close -> short at the open;
            # exit RSI(4) < 45 or 10 days; stop 3 ATR. Tested 2000-26 on 7 indices: 358 trades, +0.138 ATR a trade (t 1.8), 12 of 20 years; not proven, a bear-market line.
            if "BRF" in BOOKS and name in BOOKS["BRF"] and bear and not any(q["book"] == "BRF" and q["market"] == name for q in s["pos"]):
                if b.close < b.ma200 and b.r4 > 75:
                    log(f"BRF {name}: bear-market rally, RSI(4) {b.r4:.1f} > 75 below the 200-day - short, stop 3 ATR")
                    sp_ = round(3.0 * atr_ig, 1); sz, w = size_for(size_eq(s), RISK, sp_, ig.min_size(epic))
                    open_pos(ig, s, "BRF", name, epic, sz, mid, k, stop_pts=sp_, want=w, risk=None, side=-1)   # checker 569: BRF (demo measurement book) neither uses nor is refused by the equity-index risk cap of the other demo books, as RSI4D (checker 414) and ONF (doc 545)
            # INS (doc 223, demo only, DK 11:42-11:47): the US 500 closed at a new ALL-TIME high -> short at the next open, stop 1.5 ATR; once it drops back 1 ATR
            # the stop moves to breakeven; take-profit 3 ATR (IG limit); out after 60 days. With INTRADAY stops, S&P 1962-2026: -6 ATR in 65 years (about free),
            # since 2001 +5, worst year -12; pays a little at most tops (1973 +3, 2007 +6, 2020 +7, 2022 +1). Risk 0.5% of the book.
            if "INS" in BOOKS and name in BOOKS["INS"] and not any(q["book"] == "INS" and q["market"] == name for q in s["pos"]):
                ref = d.close.iloc[:-1].max()
                try:   # long history, only dates BEFORE today's final bar (no look-ahead in replays)
                    hh = pd.read_csv("data_hist/SPX_yahoo.csv", index_col=0, parse_dates=True).Close; ref = max(ref, float(hh[hh.index < d.index[-1]].max())) if name == "US500" else ref
                except Exception: pass
                if b.close > ref:
                    sp_ = round(1.5 * atr_ig, 1); sz, w = size_for(size_eq(s), 0.005, sp_, ig.min_size(epic))
                    log(f"INS {name}: new all-time closing high {b.close:.1f} (previous {ref:.1f}) — insurance short, stop {sp_} pts")
                    open_pos(ig, s, "INS", name, epic, sz, mid, k, stop_pts=sp_, want=w, risk=w * sp_, side=-1, limit_pts=round(3.0 * atr_ig, 1), extra={"atr_ig": float(atr_ig)})
            for bk in OPEN_BOOKS:
                if bear and bk != "RSI4D": continue   # the long dip books sit out while the US 500 is below its 200-day; RSI4D (demo) exists to trade exactly then (doc 414)
                if bk not in BOOKS or name not in BOOKS[bk] or any(q["book"] == bk and q["market"] == name for q in s["pos"]): continue
                if not bool(entries(d, bk, name).iloc[-1]): continue
                mn = ig.min_size(epic)
                if bk == "TPS":   # whole ladder (1+2+3+4 = 10 units) loses 2% of the book at the 15% kill
                    unitw = TPS_RISK * size_eq(s) / (sum(range(1, TPS_RUNGS + 1)) * 0.15 * mid); unit = max(mn, math.floor(unitw * 100) / 100)
                    open_pos(ig, s, "TPS", name, epic, unit, mid, k, stop_level=round(mid * 0.80, 1), extra={"unit": unit, "unitw": unitw, "sig_close": float(b.close)},
                             want=unitw, risk=0.15 * unitw * mid)
                else:
                    f_ = fit(s, round(STOP_ATR[bk] * atr_ig, 1), atr_ig, mn, name)
                    if f_: sz, w, stop_pts = f_; open_pos(ig, s, bk, name, epic, sz, mid, k, stop_pts=stop_pts, want=w, risk=(w * stop_pts if (LIVE or bk != "RSI4D") else None))   # checker 414: RSI4D (demo measurement book) must not use up the index risk cap of the other demo books
        except Exception: log(f"{name} failed:", traceback.format_exc())

def job_eu_open(ig, s, hist_fn):
    spx = add_ind(hist_fn("US500")); spx = spx[spx.index < pd.Timestamp(utcnow().date())]; y = spx.iloc[-1]; prev = spx.close.iloc[-2]
    strong = (y.close - y.low) / (y.high - y.low) > 0.9 and y.close / prev - 1 > 0.01
    log(f"US 500 {spx.index[-1].date()}: close in range {(y.close - y.low) / (y.high - y.low):.2f}, change {100 * (y.close / prev - 1):+.2f}% -> {'SIGNAL' if strong else 'no signal'}")
    if not strong: return
    for name in ("DAX", "FTSE"):
        try:
            epic = MKT[name][1]; snap = ig.snap(epic); d, k, mid = today_bar(hist_fn(name), snap, pd.Timestamp(utcnow().date()))
            stop_pts = round(STOP_ATR["USCL"] * d.atr.iloc[-2] / k, 1)
            if not any(q["book"] == "USCL" and q["market"] == name for q in s["pos"]):
                sz, w = size_for(size_eq(s), RISK, stop_pts, ig.min_size(epic)); open_pos(ig, s, "USCL", name, epic, sz, mid, k, stop_pts=stop_pts, want=w, risk=w * stop_pts)
        except Exception: log(f"USCL {name} failed:", traceback.format_exc())

# ------------------------------------------------------------------ gold London breakout (doc 197/198: WEAK, n104, +8 pts/trade)
GOLD_EPIC = MKT["GOLD"][1]
def num(x):
    try: return float("".join(ch for ch in str(x) if ch in "0123456789.-"))
    except Exception: return 0.0
def job_gold_ldn(ig, s):
    """06:00 UTC: Asian range 01:00-06:00 UTC on IG's own 5-min mid bars; width 0.3-1.6% of price; stop-entry 0.02% beyond the side nearer
    the price; stop at the other side (capped at 0.6%); target 2.5x risk; flat at 19:00 UTC (job gold_flat). Same rules as market_search_3."""
    today = utcnow().strftime("%Y-%m-%d")
    if s.get("gold", {}).get("day") == today: log("gold: already placed today"); return
    try:
        from ig_hist import fetch_prices; h = fetch_prices(ig.ig, GOLD_EPIC, "5Min", 80)
        rows = []
        for b in h:
            t = pd.Timestamp(b.get("snapshotTimeUTC") or b["snapshotTime"].replace("/", "-"), tz="UTC" if b.get("snapshotTimeUTC") else None)
            mid = lambda k: (float(b[k]["bid"]) + float(b[k]["ask"])) / 2
            rows.append((t, mid("highPrice"), mid("lowPrice"), mid("closePrice")))
        d = pd.DataFrame(rows, columns=["t", "high", "low", "close"]).set_index("t")
        if d.index.tz is None: d.index = d.index.tz_localize("Europe/London").tz_convert("UTC")
    except Exception as e:   # the demo account's weekly price-history allowance is shared with the 5-min runner
        log(f"gold: IG history unavailable ({e}) — using Yahoo gold futures 5-min bars scaled to IG's price")
        import yfinance as yf
        y = yf.download("GC=F", period="2d", interval="5m", progress=False)
        if isinstance(y.columns, pd.MultiIndex): y.columns = y.columns.get_level_values(0)
        y = y.rename(columns=str.lower)[["high", "low", "close"]].dropna(); y.index = pd.to_datetime(y.index).tz_convert("UTC")
        sn = ig.snap(GOLD_EPIC); k = ((float(sn["bid"]) + float(sn["offer"])) / 2) / float(y.close.iloc[-1]); d = y * k
    a = d[(d.index.strftime("%Y-%m-%d") == today) & (d.index.hour >= 1) & (d.index.hour < 6)]
    if len(a) < 48: log(f"gold: only {len(a)} Asian bars — no trade"); return
    hi, lo = a.high.max(), a.low.min(); C = float(d.close.iloc[-1]); w = (hi - lo) / C
    log(f"gold: Asian range {lo:.1f}-{hi:.1f} ({100 * w:.2f}% of {C:.1f}), {len(a)} bars")
    if w < 0.003 or w > 0.016: log("gold: range outside 0.3-1.6% — no trade"); s["gold"] = {"day": today, "none": True}; return
    buf = 0.0002 * C
    L = (1, hi + buf, max(lo, hi * (1 - 0.006))); S = (-1, lo - buf, min(hi, lo * (1 + 0.006)))
    side, lvl, st = min((L, S), key=lambda x: abs(x[1] - C)); risk = abs(lvl - st); tgt = lvl + side * 2.5 * risk
    sz, want = size_for(size_eq(s), RISK, risk, ig.min_size(GOLD_EPIC))
    log(f"gold: {'BUY' if side == 1 else 'SELL'} STOP at {lvl:.1f}, stop {st:.1f} ({risk:.1f} pts), target {tgt:.1f}; {sz}/pt (counted at {want:.4f})")
    o = {"day": today, "side": side, "level": round(lvl, 1), "stop": round(st, 1), "target": round(tgt, 1), "size": sz, "want": want, "deal_id": None}
    if not ig.dry:
        mk = ig.market(GOLD_EPIC); cc = [c["code"] for c in mk["instrument"]["currencies"]]
        r = ig.ig.create_working_order(currency_code="GBP" if "GBP" in cc else cc[0], direction="BUY" if side == 1 else "SELL", epic=GOLD_EPIC,
                                       expiry=mk["instrument"]["expiry"], guaranteed_stop=False, level=o["level"], size=sz, time_in_force="GOOD_TILL_CANCELLED",
                                       order_type="STOP", force_open=True, stop_level=o["stop"], limit_level=o["target"])
        if r.get("dealStatus") != "ACCEPTED": log("gold: order rejected:", r.get("reason")); return
        o["deal_id"] = r.get("dealId"); log("gold: working order placed", o["deal_id"])
    s["gold"] = o

def job_gold_flat(ig, s):
    """19:00 UTC: cancel the unfilled order, close an open position at market, book the day's real IG P&L on gold."""
    o = s.get("gold") or {}
    if o.get("day") != utcnow().strftime("%Y-%m-%d") or o.get("none") or o.get("booked"): log("gold: nothing to flatten today"); return
    if ig.dry: log("gold: dry — would cancel/close"); return
    try:
        if o.get("deal_id") in {x["workingOrderData"]["dealId"] for x in ig.ig.fetch_working_orders().get("workingOrders", [])}:
            ig.ig.delete_working_order(o["deal_id"]); log("gold: order never filled — cancelled"); o["booked"] = True; return
    except Exception as e: log("gold: working orders:", e)
    for x in ig.ig.fetch_open_positions()["positions"]:
        if x["market"]["epic"] == GOLD_EPIC:
            q = x["position"]; r = ig.sell(q["dealId"], float(q["size"]), direction="SELL" if q["direction"] == "BUY" else "BUY"); log("gold: closed at 19:00", r.get("level"))
    import time; time.sleep(5)
    now = utcnow(); tx = ig.ig.fetch_transaction_history(trans_type="ALL", from_date=now.strftime("%Y-%m-%dT05:50:00"), to_date=now.strftime("%Y-%m-%dT%H:%M:%S"), page_size=50)
    rows = [t for t in (tx.get("transactions", tx) if isinstance(tx, dict) else tx) if str(t.get("transactionType", "")).upper() == "DEAL" and "gold" in str(t.get("instrumentName", "")).lower()]
    pnl_ig = sum(num(t.get("profitAndLoss")) for t in rows); pnl = pnl_ig * o["want"] / o["size"]; s["eq"] += pnl; o["booked"] = True
    ledger({"closed": now.date(), "book": "GOLDLDN", "market": "GOLD", "entered": o["day"], "entry": o["level"], "exit": "", "size": o["size"],
            "pnl_gbp": round(pnl, 2), "days": 0, "why": f"day's IG gold P&L £{pnl_ig:.2f} x intended/placed"})
    log(f"gold: day's IG P&L £{pnl_ig:+.2f} -> counted £{pnl:+.2f} (book £{s['eq']:.2f})")

def main():
    global STATE, LEDGER, RISK
    job = sys.argv[1]; dry = "--dry" in sys.argv
    if job.startswith("gold"): STATE, LEDGER = f"{OUT}/gold_state.json", f"{OUT}/trades_gold.csv"   # own file: runs in its own concurrency group
    hist_fn = (lambda n: local(n)) if "--local" in sys.argv else (lambda n, c={}: c.setdefault(n, patch_stale(n, yahoo(MKT[n][0]))))
    s = load_state(); log(f"job {job}{' (dry)' if dry else ''}; daily sub-book £{s['eq']:.2f}, open positions {len(s['pos'])}")
    tag = f"{job}:{utcnow():%Y-%m-%d}"
    if not dry and tag in s.setdefault("done", []): log(f"{job} already ran today — exit (backup cron)"); return
    ig = IG(dry); _IGH["ig"] = ig; reconcile(ig, s, utcnow().date())
    if LIVE:
        today = utcnow().strftime("%Y-%m-%d")
        if s.get("day") != today: s["day"], s["day_eq"] = today, s["eq"]
        s["entries_ok"], s["stop_why"] = True, ""
        # doc 212: every live book shares the pot (config/live_pot.json): day stop, floor and exposure on the WHOLE account
        if not dry:
            try:
                pot = L.Pot(ig.ig, s, daily_state=s).refresh(); s["pot_now"] = pot.pot; s["entries_ok"], s["stop_why"] = pot.entries_ok()
                RISK = float(L.tier(pot.pot)["risk_per_trade"]); tps_check(ig, s, hist_fn)
                log(f"pot £{pot.pot:.2f} (start £{L.POT:.0f}, all books {pot.change:+.2f}); entries {'on' if s['entries_ok'] else 'OFF: ' + s['stop_why']}")
            except Exception as e: log("account check failed — no new entries this run:", e); s["entries_ok"], s["stop_why"] = False, "account check failed"
        if job.startswith("gold"): log("live: gold London book is demo-only — exit"); return
    if job == "eu_open":
        # USCL removed 10 Nov (doc 209): its edge came from Yahoo's stale FTSE opens (look-ahead); on real DAX prices it loses
        job_open(ig, s, "eu", hist_fn)
    elif job == "us_open": job_open(ig, s, "us", hist_fn)
    elif job in ("eu_close", "us_close"): job_close(ig, s, job[:2], hist_fn)
    elif job == "gold_ldn": job_gold_ldn(ig, s)
    elif job == "gold_flat": job_gold_flat(ig, s)
    if not dry: s["done"] = (s["done"] + [tag])[-30:]
    save_state(s); log(f"done; book £{s['eq']:.2f}, open {[(p['book'], p['market'], p['size']) for p in s['pos']]}")
    open(f"{OUT}/last_{job}.log", "w").write("\n".join(LOG) + "\n")

if __name__ == "__main__":
    main()
