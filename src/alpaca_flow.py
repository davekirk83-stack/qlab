"""Doc 301 (AuclairsDad rebuild): REAL order flow for the Nasdaq from QQQ trades (Alpaca SIP, data only - no orders).
Every QQQ trade in the New York cash session is signed by the tick rule (uptick = buyer-initiated, downtick = seller-initiated,
unchanged = previous sign); irregular prints (out of sequence, extended hours, opening/closing auction and other non-regular
conditions) are excluded from the signing and the totals. Output per month: data_alpaca/flow/QQQ_YYYY-MM.csv.gz with 1-minute
rows: open high low close vol buy sell n (raw, unadjusted trade prices). Months already on disk are skipped, so a re-run resumes.
Keys from GitHub secrets ALPACA_API_KEY_ID / ALPACA_API_SECRET_KEY (never printed). Rate-limited to stay under 200 requests/min."""
import os, sys, time, json, threading, urllib.request, urllib.parse, urllib.error
from concurrent.futures import ThreadPoolExecutor
import numpy as np, pandas as pd
KEY, SEC = os.environ["ALPACA_API_KEY_ID"], os.environ["ALPACA_API_SECRET_KEY"]
SYM = os.environ.get("SYM", "QQQ"); YEAR = int(os.environ["YEAR"])
BAD = set("ZUT47WQO6M9HPV")   # out-of-sequence, extended, sold-last, auctions/opening-closing prints, average-price, contingent etc.
OUTD = "data_alpaca/flow"; os.makedirs(OUTD, exist_ok=True)
_lock = threading.Lock(); _times = []
def throttle():                       # shared limiter: at most 190 requests in any 60 s across threads
    while True:
        with _lock:
            now = time.time(); _times[:] = [t for t in _times if now - t < 60]
            if len(_times) < 190: _times.append(now); return
        time.sleep(0.2)
def req(q):
    for k in range(8):
        throttle()
        try:
            r = urllib.request.Request(f"https://data.alpaca.markets/v2/stocks/{SYM}/trades?" + urllib.parse.urlencode(q), headers={"APCA-API-KEY-ID": KEY, "APCA-API-SECRET-KEY": SEC})
            return json.load(urllib.request.urlopen(r, timeout=90))
        except urllib.error.HTTPError as e:
            if e.code == 429: time.sleep(15 * (k + 1)); continue
            if e.code >= 500: time.sleep(10 * (k + 1)); continue
            raise
        except Exception: time.sleep(10 * (k + 1))
    raise RuntimeError("Alpaca kept failing")
def day_trades(d, so, sc):
    out, tok = [], None
    while True:
        q = {"start": so.strftime("%Y-%m-%dT%H:%M:%SZ"), "end": sc.strftime("%Y-%m-%dT%H:%M:%SZ"), "limit": 10000, "feed": "sip"}
        if tok: q["page_token"] = tok
        r = req(q); out += r.get("trades") or []; tok = r.get("next_page_token")
        if not tok: return out
import exchange_calendars as xc
sch = xc.get_calendar("XNYS").schedule.loc[f"{YEAR}-01-01":f"{YEAR}-12-31"]
sch = sch[sch.close < pd.Timestamp.utcnow() - pd.Timedelta("1h")]
for mon, ms in sch.groupby(sch.index.to_period("M")):
    f = f"{OUTD}/{SYM}_{mon}.csv.gz"
    if os.path.exists(f): print(mon, "on disk - skip", flush=True); continue
    t0 = time.time()
    def one(item):
        d, r = item; tr = day_trades(d, r.open, r.close)
        if not tr: return None
        T = pd.DataFrame(tr); T["t"] = pd.to_datetime(T["t"], utc=True, format="ISO8601")
        ok = ~T["c"].apply(lambda cs: bool(set(cs or []) & BAD))
        T = T[ok].sort_values("t"); p = T["p"].values.astype(float)
        dp = np.sign(np.diff(p, prepend=p[0])); sgn = pd.Series(np.where(dp == 0, np.nan, dp)).ffill().fillna(0).values
        T["buy"] = np.where(sgn > 0, T["s"], 0); T["sell"] = np.where(sgn < 0, T["s"], 0)
        g = T.set_index("t").resample("1min")
        return pd.DataFrame({"open": g.p.first(), "high": g.p.max(), "low": g.p.min(), "close": g.p.last(), "vol": g.s.sum(), "buy": g.buy.sum(), "sell": g.sell.sum(), "n": g.p.count()}).dropna(subset=["open"])
    with ThreadPoolExecutor(int(os.environ.get("THREADS", "4"))) as ex: parts = [b for b in ex.map(one, list(ms.iterrows())) if b is not None]
    if parts:
        M = pd.concat(parts); M.index.name = "ts"; M.to_csv(f, compression="gzip")
        print(mon, len(ms), "days", len(M), "minutes", f"{time.time() - t0:.0f}s", "buy share", round(M.buy.sum() / max(M.buy.sum() + M.sell.sum(), 1), 3), flush=True)
