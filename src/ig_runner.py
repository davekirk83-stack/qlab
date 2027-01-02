"""
IG DEMO RUNNER — Ignition v1 (US-hours variant, doc 101) on IG's US Tech 100 daily-funded spread bet, DEMO ACCOUNT ONLY.
CAP-021 as amended 20 Oct 2026: demo-account credentials only; demo orders and price data permitted; no live account, key or money.
Refuses to start unless the account type returned by IG is a demo (acc_type 'demo' endpoint) — there is no code path to the live API.

What it does (one GitHub Actions job per half-session, see .github/workflows/ig-demo.yml):
  1. logs in to demo-api.ig.com, picks the SPREADBET demo account, loads 300 x 5-min bars of history (REST) for the indicators
  2. subscribes to the tick stream (CHART:<epic>:TICK) and builds 5-minute bars of the MID with tick-rule delta and mean spread —
     the same bar definition as data_nq_cache (paperbook7)
  3. at each bar close runs paperbook7.features on the bar history; entries only 13:30-20:00 UTC (US cash hours);
     opens a MARKET position of MIN size with an attached stop (45 pts) and limit (9 x ATR20)
  4. manages it per paperbook7.manage: breakeven at +15, then a 1-ATR trail — by moving the IG stop; cap 36 bars; flat at session end
  5. governors: max 8 trades/day, 3-bar cooloff, daily loss cap 200 pts
  6. logs every bar (runs/ig_demo/bars_<date>.csv) and every fill (runs/ig_demo/trades.csv) with the price the paper book would
     have assumed (next bar open) beside the price IG actually gave — that is the doc 93 fill-shape evidence
State between jobs: runs/ig_demo/state.json (committed by the job). An open position is recovered from IG at start.
v1.1 (doc 108, from Mon 26 Oct 2026): no entries 16:00-18:59 UTC; stop = max(45, 1.5 x ATR20).
Second engine (doc 116, from Mon 26 Oct 2026): Range v3-IDX in src/ig_range_engine.py on US Tech 100 / Wall Street / Germany 40 — set IG_RANGE=0 to disable.
BOOK 13 REHEARSAL (doc 171, from Mon 2 Nov 2026): the demo trades as the £500 combined book — Ignition risks 2% of BOOK equity (ig_book.py),
the range ladder uses 15% of book equity as margin and rests only its two nearest rungs, a third engine fades CPI/FOMC releases
(ig_news_fade.py, 1% risk), risk halves below -10% from the book's high and a -4% day stops new entries. IG_NEWS=0 disables the fade.
"""
import os, sys, json, time, math, datetime as dt, traceback
import numpy as np, pandas as pd
sys.path.insert(0, os.path.join(os.path.dirname(__file__)))
import paperbook7 as P7
from ig_range_engine import RangeEngine
from event_blackout import in_blackout
from ig_book import BookEquity
from ig_news_fade import NewsFade
ROOT = os.environ.get("QLAB_ROOT", "/home/claude/qlab")
from trading_ig import IGService, IGStreamService
from lightstreamer.client import Subscription, SubscriptionListener, LightstreamerClient, ClientListener

EPIC = os.environ.get("IG_EPIC", "IX.D.NASDAQ.CASH.IP")   # US Tech 100, daily funded SPREAD BET (GBP per point); IX.D.NASDAQ.IFD.IP is the CFD
SIZE = float(os.environ.get("IG_SIZE", "1.0"))               # £ per point on the demo (doc 99 sizing)
V11 = os.environ.get("IG_V11", "1") == "1"                   # Ignition v1.1 (doc 108)
RANGE = os.environ.get("IG_RANGE", "1") == "1"               # Range v3-IDX engine (doc 116)
from ig_mode import OUT, LIVE, ACC_TYPE   # doc 185: demo by default; live only with the CAP-021 confirmation
os.makedirs(OUT, exist_ok=True)


def calibrate_dshare():
    """IG's tick feed carries ~1.7x the ticks of the Dukascopy feed the book was fitted on, so delta SHARE runs smaller in
    the tails (doc 119). Map the registered 0.05 (the top ~9% of Dukascopy bars over the year) to the same percentile of
    IG's own bars, once enough IG bars exist; until then use the tail ratio measured on the first three days (0.878)."""
    import glob
    try:
        full = pd.read_csv(f"{ROOT}/data_nq_cache/nq_5m.csv", index_col=0)
        p = float(((full.delta/full.vol.replace(0, np.nan)).abs().dropna() >= P7.DSHARE).mean())
        fs = sorted(glob.glob(f"{OUT}/bars_*.csv"))
        ig = pd.concat([pd.read_csv(f, header=None, names="ts,open,high,low,close,vol,delta,spread".split(",")) for f in fs]) if fs else pd.DataFrame()
        ig = ig[ig.ts.astype(str).str.startswith("20")] if len(ig) else ig
        if len(ig) >= 500:
            ds = (ig.delta.astype(float)/ig.vol.astype(float).replace(0, np.nan)).abs().dropna()
            thr = float(ds.quantile(1 - p)); src = f"percentile-matched on {len(ig)} IG bars"
        else:
            thr = P7.DSHARE*0.878; src = f"tail-ratio default ({len(ig)} IG bars, <500)"
        thr = min(max(thr, 0.035), P7.DSHARE)
    except Exception as e:
        thr, src = P7.DSHARE, f"calibration failed ({e}); registered threshold"
    return thr, src
STATE = f"{OUT}/state.json"; TRADES = f"{OUT}/trades.csv"
US_OPEN, US_CLOSE = P7.US_OPEN, P7.US_CLOSE   # New York local minutes (DST-proof, 27 Oct 2026)
US_CLOSE = int(os.environ.get("IG_ENTRY_CLOSE_NY", US_CLOSE))   # doc 194 (DK 9 Nov 19:07 "Yes"): live Ignition entries into the US evening (to 18:30 NY)
BAR = 5


def utcnow(): return dt.datetime.now(dt.timezone.utc)
def log(*a): print(utcnow().strftime("%H:%M:%S"), *a, flush=True)


def L_intraday_risk(beq):
    import live_limits as L
    return L.intraday_risk(beq.pot.pot if getattr(beq, "pot", None) is not None and "acc" in beq.pot.s else beq.eq)


class Runner:
    news = None   # doc 189: the stream's first tick can arrive before __init__ sets this (5 Nov 08:15 and 18:05 on_tick errors)
    def __init__(self, end_utc, dry):
        thr, src = calibrate_dshare(); P7.DSHARE = thr; log(f"delta-share threshold {thr:.4f} ({src}); registered 0.05")
        self.end = end_utc; self.dry = dry
        u, p, k = (os.environ[x].strip() for x in ("IG_USERNAME", "IG_PASSWORD", "IG_API_KEY"))
        # ONE session. Step 1: on the CFD demo account, open the price stream and confirm the subscription.
        self.ig = IGService(u, p, k, acc_type=ACC_TYPE, return_dataframe=False)
        from ig_net import guard; guard(self.ig.session, log=log)   # doc 356: no REST call may hang the price stream (it did, 15 min at a time)
        sess = self.ig.create_session(); self.ls_endpoint = sess.get("lightstreamerEndpoint"); cur = sess.get("currentAccountId")
        accs = self.ig.fetch_accounts()["accounts"]
        sb = [a for a in accs if a["accountType"] == "SPREADBET"]; cfd = [a for a in accs if a["accountType"] == "CFD"]
        if not sb: raise RuntimeError(f"no SPREADBET {ACC_TYPE} account")
        self.acc = sb[0]["accountId"]
        want_px = cfd[0]["accountId"] if (cfd and os.environ.get("IG_STREAM_VIA_CFD", "0") == "1") else self.acc
        if cur != want_px: self.ig.switch_account(want_px, False); cur = want_px
        self.stream_acc = cur; self.stream_pw = f"CST-{self.ig.session.headers['CST']}|XST-{self.ig.session.headers['X-SECURITY-TOKEN']}"
        self.ig_px = self.ig
        self.feed = None; self.ticks = 0; self.cur = {}; self.last_sign = {}; self.bars = pd.DataFrame(); self.engine = None; self.epics = [EPIC]
        self.ig_px = self.ig; self.bars = self.history(); log(f"history {len(self.bars)} bars to {self.bars.index[-1]}")
        from ig_hist import clean_and_check
        self.bars, self.input_probs = clean_and_check("primary", self.bars, BAR, 0, log=log)   # 2 Dec: no 1-min rows in Ignition's bars
        self.open_stream()
        for _ in range(20):
            if self.feed: break
            time.sleep(0.5)
        log("stream", "subscribed on " + self.feed if self.feed else "NOT subscribed", "via", self.stream_acc)
        # Step 2: switch the REST session to the spread-bet account for orders
        if cur != self.acc:
            self.ig.switch_account(self.acc, True)
        self.session_acc = self.acc; log("trading session on", self.session_acc if not LIVE else "live spread-bet account (id not logged: public repo)")
        mkt = self.ig.fetch_market_by_epic(EPIC)
        self.min_size = float(mkt["dealingRules"]["minDealSize"]["value"]); self.beq = BookEquity()
        if LIVE:   # doc 212: one pot for every live book on the account
            import live_limits as L; self.beq.pot = L.Pot(self.ig, self.beq.s)
        self.size = max(SIZE, self.min_size); self.expiry = mkt["instrument"]["expiry"]; cc = [c["code"] for c in mkt["instrument"]["currencies"]]; self.ccy = "GBP" if "GBP" in cc else cc[0]
        log(f"{ACC_TYPE.upper()} account {self.acc if not LIVE else '(hidden)'}, {EPIC} {mkt['instrument']['name']} min size {self.size} {self.ccy}/pt, status {mkt['snapshot']['marketStatus']}")
        self.state = json.load(open(STATE)) if os.path.exists(STATE) else {}
        today = utcnow().strftime("%Y-%m-%d")
        if self.state.get("day") != today: self.state = {"day": today, "ntr": 0, "dpl": 0.0, "last_exit_bar": None}
        self.pos = None; self.recover_position()
        if RANGE:
            try:
                self.engine = RangeEngine(self.ig, self.ccy, dry, self.state, self.rest_history, primary=(EPIC, self.bars), book=self.beq, notional_fn=self.open_notional)
                extra = [e for e in self.engine.epic2name if e not in self.epics]; self.epics += extra
                if extra: self.subscribe(extra)
            except Exception: log("range engine failed to start:", traceback.format_exc()); self.engine = None
        self.spike = None
        if os.environ.get("IG_SPIKE", "") and self.engine:   # doc 191 (demo) / doc 194 (live from 9 Nov, widened CAP-021 only; the engine checks)
            try:
                from ig_spike_engine import SpikeEngine
                self.spike = SpikeEngine(self.ig, self.ccy, dry, self.state, self.engine, self.beq, self.open_notional, [x.strip() for x in os.environ["IG_SPIKE"].split(",")])
            except Exception: log("spike engine failed to start:", traceback.format_exc()); self.spike = None
        self.wvb = None
        if os.environ.get("IG_WVB", "") and self.engine:   # doc 228 part 2: Larry Williams' volatility breakout (demo only; the engine refuses live)
            try:
                from ig_wvb_engine import WVBEngine
                self.wvb = WVBEngine(self.ig, self.ccy, dry, self.engine, self.beq, self.open_notional, [x.strip() for x in os.environ["IG_WVB"].split(",")])
            except BaseException: log("Williams breakout engine failed to start:", traceback.format_exc()); self.wvb = None
        self.emac = None
        if os.environ.get("IG_EMAC", "") and self.engine:   # doc 252: EMA contraction breakout (1h), DEMO ONLY (the engine refuses live)
            try:
                from ig_emac_engine import EMACEngine
                self.emac = EMACEngine(self.ig, self.ccy, dry, self.engine, self.beq, self.open_notional, [x.strip() for x in os.environ["IG_EMAC"].split(",")])
            except BaseException: log("EMA contraction engine failed to start:", traceback.format_exc()); self.emac = None
        self.noise = None
        if os.environ.get("IG_NOISE", "") == "1" and self.engine:   # docs 287/288: noise-area intraday momentum on US Tech 100, DEMO ONLY (the engine refuses live)
            try:
                from ig_noise_engine import NoiseEngine
                self.noise = NoiseEngine(self.ig, self.ccy, dry, self.state, self.engine, self.beq, self.open_notional, "NQ")
            except BaseException: log("noise engine failed to start:", traceback.format_exc()); self.noise = None
        self.overnight = None
        if os.environ.get("IG_OVERNIGHT", "") == "1" and self.engine:   # doc 300: overnight Nasdaq (close -> next open, weeknights, above the 200-day)
            try:
                from ig_overnight_engine import OvernightEngine
                self.overnight = OvernightEngine(self.ig, self.ccy, dry, self.engine, self.beq, self.open_notional, lambda: self.rest_history(self.engine.mkt["NQ"]["epic"], "D", 220, "NQ_daily"), "NQ")
            except BaseException: log("overnight engine failed to start:", traceback.format_exc()); self.overnight = None
        self.prefomc = None
        if os.environ.get("IG_PREFOMC", "") == "1" and self.engine:   # docs 566a/566c: pre-Fed-meeting drift on US Tech 100, DEMO ONLY (the engine refuses live unless "prefomc" is in config/live_pot.json)
            try:
                from ig_prefomc_engine import PreFomcEngine
                self.prefomc = PreFomcEngine(self.ig, self.ccy, dry, self.engine, self.beq, self.open_notional, "NQ")
            except BaseException: log("pre-Fed engine failed to start:", traceback.format_exc()); self.prefomc = None
        self.score = None
        if os.environ.get("IG_SCORE", "") == "1" and self.engine:   # docs 307-311: AuclairsDad score book on US Tech 100, DEMO ONLY (the engine refuses live)
            try:
                from ig_score_engine import ScoreEngine
                self.score = ScoreEngine(self.ig, self.ccy, dry, self.engine, self.beq, self.open_notional, "NQ")
            except BaseException: log("score engine failed to start:", traceback.format_exc()); self.score = None
        self.coil = None
        if os.environ.get("IG_COIL", "") == "1" and self.engine:   # docs 350-352a (5 Dec): AuclairsDad's CoilIgnition with his own inputs, no order flow, US Tech 100, DEMO ONLY (the engine refuses live)
            try:
                from ig_coil_engine import CoilEngine
                self.coil = CoilEngine(self.ig, self.ccy, dry, self.engine, self.beq, self.open_notional, "NQ")
            except BaseException: log("coil engine failed to start:", traceback.format_exc()); self.coil = None
        self.flush = None
        if os.environ.get("IG_FLUSH", "") == "1" and self.engine:   # docs 329/331/341: flush-bid book on US Tech 100, DEMO ONLY (the engine refuses live)
            try:
                from ig_flush_engine import FlushEngine
                _e = self.engine.mkt["NQ"]["epic"]
                self.flush = FlushEngine(self.ig, self.ccy, dry, self.engine, self.beq, self.open_notional, lambda: self.rest_history(_e, "D", 220, "NQ_daily"), lambda: self._hourly_full(_e, 540, "NQ_hourly"), "NQ")
            except BaseException: log("flush engine failed to start:", traceback.format_exc()); self.flush = None
        self.news = None
        if os.environ.get("IG_NEWS", "1") == "1":
            try: self.news = NewsFade(self.ig, EPIC, self.expiry, self.ccy, dry, self.state, self.beq, self.min_size, log, notional_fn=self.open_notional)
            except Exception: log("news fade failed to start:", traceback.format_exc())
        log(f"book 13 rehearsal: book equity £{self.beq.eq:,.2f} (risk x{self.beq.k}), news events loaded {len(self.news.ev) if self.news else 0}")


    # ---------------------------------------------------------------- data
    def history(self): return self.rest_history(EPIC, "5Min", 300)

    def _hourly_full(self, epic, n, name):
        """Hourly history for the flush engine. rest_history only tops a cache up, so a cache started short (4 Dec: 46 bars, from an earlier 40-bar request)
        never reaches the 20 days R needs: if it comes back short, drop the cache once and fetch the full run."""
        h = self.rest_history(epic, "1h", n, name)
        if len(h) < 400:
            f = f"{OUT}/hist_cache/{epic.replace('.', '_')}_1h.csv"
            try: os.remove(f); log(f"{name}: hourly cache held only {len(h)} bars - dropped, fetching {n}")
            except OSError: pass
            h = self.rest_history(epic, "1h", n, name)
        return h

    def rest_history(self, epic, res, n, name=None):
        """IG REST history with a local cache (runs/<book>/hist_cache). IG's demo allowance (~10,000 points a week) ran out on 9 Nov 14:55
        because every job re-downloaded 300 bars per market; now each job asks only for the bars since the cache ends (+2), and when IG
        refuses (allowance or throttle) it falls back (DEMO only; live still stops) to the cache plus the bars this runner logged itself (bars_<name>_<date>.csv)."""
        import glob
        os.makedirs(f"{OUT}/hist_cache", exist_ok=True); f = f"{OUT}/hist_cache/{epic.replace('.', '_')}_{res}.csv"; cols = ["open", "high", "low", "close", "vol", "delta", "spread"]
        try: c = pd.read_csv(f, index_col=0); c.index = pd.to_datetime(c.index, utc=True)
        except Exception: c = pd.DataFrame(columns=cols)
        if len(c) > 1 and "Min" in res and res != "1Min":   # 2 Dec: drop 1-min rows left by the resolution bug (src/ig_hist.py)
            k = int(res.replace("Min", "")); keep = (c.index.minute % k == 0) & (c.index.second == 0)
            if not keep.all(): log(f"{name or epic}: {res} cache held {int((~keep).sum())} off-grid (1-min) rows - discarded, refetching"); c = pd.DataFrame(columns=cols)
        if len(c) > 1 and res in ("D", "DAY") and pd.Series(c.index).diff().median() < pd.Timedelta("20h"): c = pd.DataFrame(columns=cols)
        step = pd.Timedelta(res.replace("Min", "min")) if "Min" in res else pd.Timedelta("1D") if res in ("D", "DAY") else pd.Timedelta("1h")
        need = n if not len(c) else int(min(n, max(3, (utcnow() - c.index[-1]) / step + 2)))
        fresh = pd.DataFrame(columns=cols)
        try: fresh = self._rest_fetch(epic, res, need)
        except Exception as ex:
            # 23 Nov: IG's live historical-data allowance ran out (error.public-api.exceeded-account-historical-data-allowance) after the
            # weekend gap made every restart ask for ~2 days of bars per market; six crashed restarts stopped the live chain and no live
            # book traded. Live now falls back like demo when the cache is recent (<= 4 days, i.e. a weekend), and new bars come from the stream.
            if LIVE and (not len(c) or (utcnow() - c.index[-1]) > pd.Timedelta("4D")): raise
            if LIVE: log(f"LIVE {name or epic}: IG history refused ({str(ex)[:80]}) - using cache to {c.index[-1] if len(c) else '-'} + own bars; stream fills the rest")
            log(f"{name or epic}: IG history refused ({str(ex)[:80]}) — using cache {len(c)} bars + own logged bars")
            pat = f"{OUT}/bars_{name}_*.csv" if name else (f"{OUT}/bars_20*.csv" if epic == EPIC else None)
            own = [pd.read_csv(x, header=None, names=["ts"] + cols) for x in sorted(glob.glob(pat))[-5:]] if pat else []
            if own:
                o = pd.concat(own); o = o[o.ts.astype(str).str.startswith("20")]; o.index = pd.to_datetime(o.ts, utc=True); fresh = o[cols].astype(float)
        d = pd.concat([c, fresh]) if len(c) else fresh
        d = d[~d.index.duplicated(keep="last")].sort_index()
        if not len(d): raise RuntimeError(f"no history for {epic}: IG refused and no cache or own bars")
        try: d.tail(2000).to_csv(f)
        except Exception as ex: log("history cache save failed:", ex)
        if len(fresh) < need and need > 3: log(f"{name or epic}: history {len(d)} bars, last {d.index[-1]} (asked IG for {need}, got {len(fresh)})")
        return d.tail(max(n, 300))

    def _rest_fetch(self, epic, res, n):
        from ig_hist import fetch_prices
        try: h = fetch_prices(self.ig_px, epic, res, n)
        except Exception as ex:   # safety net (2 Dec): if the direct call fails, fall back to the library call rather than stop the runner
            log(f"ig_hist fetch {epic} {res} failed ({str(ex)[:120]}) - falling back to the library call (1-min bars)"); h = self.ig_px.fetch_historical_prices_by_epic(epic, resolution=res, numpoints=n)["prices"]
        rows = []
        for x in h:
            ts = pd.Timestamp(x["snapshotTimeUTC"] if "snapshotTimeUTC" in x else x["snapshotTime"]).tz_localize("UTC") if pd.Timestamp(x.get("snapshotTimeUTC", x["snapshotTime"])).tz is None else pd.Timestamp(x["snapshotTimeUTC"])
            mid = lambda k: (x[k]["bid"] + x[k]["ask"])/2 if x[k]["bid"] is not None else np.nan
            rows.append(dict(ts=ts, open=mid("openPrice"), high=mid("highPrice"), low=mid("lowPrice"), close=mid("closePrice"),
                             vol=x.get("lastTradedVolume") or 0, delta=0.0, spread=(x["closePrice"]["ask"] - x["closePrice"]["bid"]) if x["closePrice"]["bid"] is not None else np.nan))
        d = pd.DataFrame(rows).dropna(subset=["close"]).set_index("ts").sort_index()
        d = d[~d.index.duplicated(keep="last")]
        # 2 Dec: never hand back bars of the wrong size. Finer bars than asked for are resampled; daily asked but intraday got -> nothing.
        if len(d) > 2:
            gap = pd.Series(d.index).diff().median()
            if "Min" in res and gap < pd.Timedelta(res.replace("Min", "min")):
                k = res.replace("Min", "min"); log(f"{epic}: IG sent {gap} bars for {res} - resampled")
                d = d.resample(k, label="left", closed="left").agg({"open": "first", "high": "max", "low": "min", "close": "last", "vol": "sum", "delta": "sum", "spread": "last"}).dropna(subset=["close"])
            elif res in ("D", "DAY") and gap < pd.Timedelta("20h"):
                log(f"{epic}: IG sent {gap} bars for daily - discarded"); d = d.iloc[0:0]
        return d

    def on_tick(self, item, epic=EPIC):
        v = item.get("values", item) if isinstance(item, dict) else item
        try:
            bid, ofr = float(v["BID"]), float(v["OFR"])
        except (KeyError, TypeError, ValueError): return
        t = utcnow(); mid = (bid + ofr)/2; spread = ofr - bid
        if epic == EPIC and getattr(self, "coil", None) and self.coil.st.get("pos"): self.coil.on_tick(bid, ofr)   # doc 352a: the trail is ratcheted on ticks
        bucket = t.replace(second=0, microsecond=0, minute=(t.minute//BAR)*BAR)
        cur = self.cur.get(epic)
        if cur is None or bucket != cur["ts"]:
            if cur is not None: self.close_bar(epic)
            self.cur[epic] = {"ts": bucket, "open": mid, "high": mid, "low": mid, "close": mid, "vol": 0, "delta": 0, "spread_sum": 0.0, "last_mid": mid}
        c = self.cur[epic]; s = np.sign(mid - c["last_mid"])
        if s == 0: s = self.last_sign.get(epic, 0)
        self.last_sign[epic] = s; c["delta"] += s; c["vol"] += 1; c["spread_sum"] += spread; c["last_mid"] = mid
        c["high"] = max(c["high"], mid); c["low"] = min(c["low"], mid); c["close"] = mid

    def close_bar(self, epic=EPIC):
        c = self.cur.get(epic); self.cur[epic] = None
        if c is None: return
        if self.engine:
            try: self.engine.on_bar5(epic, c)
            except Exception: log("range engine error:", traceback.format_exc())
        if getattr(self, "coil", None):
            try: self.coil.on_bar5(epic, c)   # straight after the range engine (which stores the bar): least delay to the order
            except Exception: log("coil engine error:", traceback.format_exc())
        if getattr(self, "spike", None):
            try: self.spike.on_bar5(epic, c)
            except Exception: log("spike engine error:", traceback.format_exc())
        if getattr(self, "wvb", None):
            try: self.wvb.on_bar5(epic, c)
            except Exception: log("Williams breakout engine error:", traceback.format_exc())
        if getattr(self, "emac", None):
            try: self.emac.on_bar5(epic, c)
            except Exception: log("EMA contraction engine error:", traceback.format_exc())
        if getattr(self, "noise", None):
            try: self.noise.on_bar5(epic, c)
            except Exception: log("noise engine error:", traceback.format_exc())
        if getattr(self, "overnight", None):
            try: self.overnight.on_bar5(epic, c)
            except Exception: log("overnight engine error:", traceback.format_exc())
        if getattr(self, "prefomc", None):
            try: self.prefomc.on_bar5(epic, c)
            except Exception: log("pre-Fed engine error:", traceback.format_exc())
        if getattr(self, "score", None):
            try: self.score.on_bar5(epic, c)
            except Exception: log("score engine error:", traceback.format_exc())
        if getattr(self, "flush", None):
            try: self.flush.on_bar5(epic, c)
            except Exception: log("flush engine error:", traceback.format_exc())
        if epic != EPIC: return
        log(f"bar {c['ts']:%H:%M} o {c['open']:.1f} h {c['high']:.1f} l {c['low']:.1f} c {c['close']:.1f} ticks {c['vol']} delta {c['delta']:+.0f}")
        row = pd.DataFrame([dict(open=c["open"], high=c["high"], low=c["low"], close=c["close"], vol=c["vol"], delta=c["delta"], spread=c["spread_sum"]/max(c["vol"], 1))], index=[pd.Timestamp(c["ts"])])
        self.bars = pd.concat([self.bars, row]); self.bars = self.bars[~self.bars.index.duplicated(keep="last")].tail(600)
        with open(f"{OUT}/bars_{c['ts'].strftime('%Y-%m-%d')}.csv", "a") as f:
            f.write(f"{c['ts'].isoformat()},{c['open']:.2f},{c['high']:.2f},{c['low']:.2f},{c['close']:.2f},{c['vol']},{c['delta']},{row.spread.iloc[0]:.2f}\n")
        try: self.decide()
        except Exception: log("decide error:", traceback.format_exc())
        if self.news:
            try: self.news.on_bar(self.bars[["open", "high", "low", "close"]], pd.Timestamp(c["ts"]) + pd.Timedelta(minutes=BAR)); self.save()
            except Exception: log("news fade error:", traceback.format_exc())

    # ---------------------------------------------------------------- strategy
    def decide(self):
        if not self.dry: self.resolve_pending()
        d = P7.features(self.bars); i = len(d) - 1; row = d.iloc[i]; ts = d.index[i]
        nyt = P7.ny(ts); mins = nyt.hour*60 + nyt.minute
        if self.pos:
            self.manage(d, i); return
        s = int(row.sig); self.path = "breakout"
        if s == 0 and os.environ.get("IG_AD_STACK", "") == "1" and os.environ.get("IG_AD_CONV", "") == "1" and not np.isnan(row.atr):
            # doc 256 (DK 22 Nov "make it work like his"): AuclairsDad's RAW-CONVICTION continuation path - bid/ask ratio >= 1.19
            # (delta share >= 0.087, scaled to this feed's matched threshold), close in the outer 30% of the bar, HTF EMA20/50 agrees,
            # then the same regime gate (no coil). Backtest with the breakout path: +8.28 pts/trade, 73% win, dev +8.96 / hold-out +7.16.
            thr = 0.087 * (P7.DSHARE / 0.05); rngb = row.high - row.low; locb = (row.close - row.low) / rngb if rngb > 0 else 0.5
            if row.dshare >= thr and locb >= 0.7 and row.htf == 1: s, self.path = 1, "conviction"
            elif row.dshare <= -thr and locb <= 0.3 and row.htf == -1: s, self.path = -1, "conviction"
        if s == 0 or np.isnan(row.atr): return
        why = self.gate(s, row, ts, i, nyt, mins)
        self.sig_log(ts, s, row, why or "taken")
        if why: return
        self.open(s, row, ts)

    def ad_ok(self, s, row):
        """doc 227: AuclairsDad's layers on the live bars — REGIME (16 x 15-min regression, hysteresis) agrees with the signal and COIL
        (prior 20-bar range <= 4 ATR). Returns (regime_agrees, coil)."""
        try:
            c15 = self.bars.close.resample("15min").last().dropna(); n = 16; x = np.arange(n); xm = x - x.mean(); cur = 0
            for k in range(n - 1, len(c15) - 1):                       # shift(1): the regime known before the current 15-min bar
                y = c15.values[k - n + 1:k + 1]; y = y - y.mean(); b = (xm * y).sum() / (xm ** 2).sum(); res = y - b * xm; ss = (res ** 2).sum()
                tt = b / (np.sqrt(ss / (n - 2) / (xm ** 2).sum()) if ss > 0 else 1e-9); r2 = 1 - ss / (y ** 2).sum() if (y ** 2).sum() > 0 else 0
                if cur == 0 and abs(tt) > 2.0 and r2 > 0.3: cur = int(np.sign(tt))
                elif cur != 0 and (abs(tt) < 1.0 or np.sign(tt) != cur): cur = 0
            rng20 = self.bars.high.iloc[-21:-1].max() - self.bars.low.iloc[-21:-1].min()
            return cur == s, bool(rng20 <= 4.0 * row.atr)
        except Exception as e: log("ad layers:", e); return False, False

    def gate(self, s, row, ts, i, nyt, mins):
        """reason a signal is not taken, or None (doc 189: every signal is written to signals.csv for the daily paper-vs-IG check)"""
        hours = os.environ.get("IG_IGN_HOURS", "us")      # doc 227: "runner" = whenever the runner is up (London 08:00 to 17:00 NY), ex US lunch; "all" = any hour (overnight AD stack)
        if hours == "us" and not (US_OPEN <= mins < US_CLOSE): return "outside_us_hours"
        if hours == "runner" and not (P7.ny(ts).tz_convert("Europe/London").hour >= 8 and mins < 17 * 60): return "outside_runner_hours"
        # 28 Nov weekly review: no entries on a dead/closed tape. Live 27 Nov 20:15 UTC (Black Friday, cash closed 18:15) Ignition bought a
        # 10-tick bar with a 5-pt spread and ATR 1.9 (target 17 pts vs a 45-pt stop). IG quotes 5.0 pts whenever CME is shut (daily break,
        # half-day closes); normal IG spreads are 1.0-2.2. The backtest data has no bars in those periods, so this keeps live in line with it.
        mx = os.environ.get("IG_MAX_SPREAD", "")
        if mx and np.isfinite(float(row.spread)) and float(row.spread) > float(mx): log(f"bar {ts:%H:%M} sig {s} spread {float(row.spread):.1f} > {mx} (market shut/thin) — skipped"); return "wide_spread"
        if LIVE:   # doc 257: drift pause - the engine's own live record says stop
            try:
                import live_limits as _L; pz, why_p = _L.paused("ignition")
                if pz: log(why_p); return "drift_pause"
            except Exception as e: log("drift check:", e)
        us_plain = (os.environ.get("IG_US_PLAIN", "") == "1" and getattr(self, "path", "breakout") == "breakout"
                    and P7.US_OPEN <= mins < P7.US_CLOSE)
        # 27 Nov (doc 268): in US cash hours plain Ignition v1.1 (+22.7 pts/trade, 88% win, n86) beats the AD stack gate (+5.8, n15 there).
        # Stack outside US hours + plain v1.1 inside: total +3,486 vs +1,623 pts, halves +10.8 / +15.3, 12/14 months. IG_US_PLAIN=1 skips the gate in US hours.
        if os.environ.get("IG_AD_STACK", "") == "1" and not us_plain:     # doc 227: AuclairsDad's regime + coil gate, Tue/Wed off
            rg, coil = self.ad_ok(s, row)
            if nyt.dayofweek in (1, 2): return "ad_tue_wed"
            if not rg: return "ad_no_regime"
            if not coil and getattr(self, "path", "breakout") == "breakout": return "ad_no_coil"
        if getattr(self, "input_probs", None): log(f"bar {ts:%H:%M} sig {s}: inputs failed the session check ({self.input_probs[0]}) - skipped"); return "input_check"
        if in_blackout(utcnow()) or in_blackout(ts): log(f"bar {ts:%H:%M} sig {s} inside the FOMC blackout — skipped (doc 154)"); return "fomc_blackout"
        if V11 and nyt.hour in P7.V11_SKIP_HOURS: log(f"bar {ts:%H:%M} sig {s} in the US lunch window (12-15 New York) — skipped (v1.1)"); return "lunch"
        st = self.state
        if st["ntr"] >= P7.MAXT: log("governor: daily trade cap reached"); return "governor"
        if not LIVE and st["dpl"] <= -P7.LOSSCAP: log("governor: daily point cap reached"); return "governor"   # 17 Nov: on live the day loss limit is the book's -4% day stop (below), not a fixed 200 points
        if st.get("last_exit_bar") is not None and (i - st["last_exit_bar"]) < P7.COOL: return "cooloff"
        if not self.beq.day_ok(): log("book daily stop (-4%) reached — no new Ignition entries"); return "book_day_stop"
        return None

    def sig_log(self, ts, s, row, what):
        f = f"{OUT}/signals.csv"; new = not os.path.exists(f)
        try:
            with open(f, "a") as fh:
                if new: fh.write("bar,side,close,atr,ign,dshare,what,logged\n")
                fh.write(f"{pd.Timestamp(ts).isoformat()},{s},{row.close:.2f},{row.atr:.2f},{row.ign:.3f},{row.dshare:+.4f},{what},{utcnow().isoformat()}\n")
        except Exception as e: log("signal log:", e)

    def open(self, s, row, ts):
        direction = "BUY" if s == 1 else "SELL"; tgt = round(P7.TGT_ATR*row.atr, 1)
        stop_pts = round(max(P7.STOP, P7.V11_STOP_ATR*row.atr), 1) if V11 else P7.STOP
        log(f"SIGNAL {direction} at bar {ts:%H:%M} close {row.close:.1f} atr {row.atr:.1f} ign {row.ign:.2f} dshare {row.dshare:+.3f}")
        size = self.beq.ign_size(stop_pts, self.min_size)
        size = self.beq.cap(size, float(row.close), self.open_notional(), self.min_size)
        if size <= 0: log(f"SIGNAL {direction} skipped — book exposure already at the 5x cap"); return
        rmax = L_intraday_risk(self.beq) if LIVE else 0.02
        if LIVE and size * stop_pts > rmax * self.beq.eq * self.beq.k + 1e-9:   # rule 186 on real money: never more than the tier's intraday risk (DK 11 Nov: 3% under £1,000)
            log(f"SIGNAL {direction} skipped — {size}/pt x {stop_pts} pts = £{size*stop_pts:.2f} at risk > {rmax:.0%} of book £{self.beq.eq:,.2f}"); return
        if self.dry: log(f"dry run — no order (stop would be {stop_pts} pts, size {size}/pt on book £{self.beq.eq:,.2f})"); return
        r = self.ig.create_open_position(currency_code=self.ccy, direction=direction, epic=EPIC, expiry=self.expiry, force_open=True, guaranteed_stop=False,
                                         level=None, limit_distance=tgt, limit_level=None, order_type="MARKET", quote_id=None, size=size,
                                         stop_distance=stop_pts, stop_level=None, trailing_stop=False, trailing_stop_increment=None)
        if r.get("dealStatus") != "ACCEPTED": log("order rejected:", r.get("reason"), r); return
        self.pos = {"deal_id": r["dealId"], "side": s, "entry": float(r["level"]), "paper_entry": float(row.close), "atr": float(row.atr), "opened": str(ts),
                    "bar_i": len(self.bars) - 1, "best": float(r["level"]), "be": False, "stop": float(r["level"]) - s*stop_pts, "bars": 0, "size": size}
        self.state["ntr"] += 1; self.save()
        log(f"FILLED {direction} {size}/pt at {self.pos['entry']} (paper would assume next open) stop {self.pos['stop']:.1f} ({stop_pts} pts) limit +{tgt}")

    def manage(self, d, i):
        p = self.pos; s = p["side"]; H, L, C = d.high.values, d.low.values, d.close.values
        p["bars"] += 1
        fav = H[i] if s == 1 else L[i]; p["best"] = max(p["best"], fav) if s == 1 else min(p["best"], fav)
        new_stop = p["stop"]
        if not p["be"] and s*(p["best"] - p["entry"]) >= P7.BE: p["be"] = True; new_stop = p["entry"] + s*2*(d.spread.iloc[i]/2)
        if p["be"]:
            t = p["best"] - s*P7.TRAIL_ATR*p["atr"]
            if (s == 1 and t > new_stop) or (s == -1 and t < new_stop): new_stop = t
        if p["bars"] >= P7.CAP: self.close("cap"); return
        if abs(new_stop - p["stop"]) >= 0.5:
            try:
                r = self.ig.update_open_position(limit_level=None, stop_level=round(new_stop, 1), deal_id=p["deal_id"])
                if r.get("dealStatus", "ACCEPTED") == "ACCEPTED": p["stop"] = new_stop; log(f"stop -> {new_stop:.1f} ({'BE/trail' if p['be'] else 'init'})")
            except Exception as e: log("update stop:", e)
        self.check_closed_by_ig()

    def open_notional(self):
        """£ exposure of every open position on the account (all engines, all markets): size x level, £ per point spread bets. Used for the 5x cap (DK 1 Nov)."""
        if self.dry: return 0.0
        try:
            P = self.ig.fetch_open_positions()['positions']; tot = float(sum(float(x['position']['size']) * float(x['position']['level']) for x in P))   # every market (doc 175: US 500 and FTSE ladders too)
            if not LIVE:
                # DEMO only (4 Dec, doc 350): the daily demo books share this demo account and hold IG's minimum stake while COUNTING a much smaller
                # intended size ("want"). Their real stakes (GBP 13,700 on 4 Dec) filled the 5x cap and every intraday demo entry was refused all day
                # (score book: 8 signals, 0 trades). Count those positions at their intended size here. Live is one real account: unchanged.
                try:
                    dp = {str(p.get("deal_id")): p for p in json.load(open(os.path.join(os.path.dirname(OUT.rstrip("/")), "ig_daily", "state.json"))).get("pos", [])}
                    for x in P:
                        q = dp.get(str(x['position']['dealId']))
                        if q: tot -= (float(x['position']['size']) - float(q.get("want", q.get("size", 0)))) * float(x['position']['level'])
                except Exception as e: log('open_notional (demo daily-book adjustment):', e)
            return max(tot, 0.0)
        except Exception as e: log('open_notional:', e); return 0.0

    def check_closed_by_ig(self):
        if not self.pos: return
        open_ids = {x["position"]["dealId"] for x in self.ig.fetch_open_positions()["positions"]}
        if self.pos["deal_id"] not in open_ids:
            lvl, how = self.last_close_level()
            self.book(lvl, how)

    def last_close_level(self):
        """Exit level of the position IG just closed (stop/limit). Transactions first (openLevel/closeLevel), activity as fallback."""
        p = self.pos
        try:
            now = utcnow(); tx = self.ig.fetch_transaction_history(trans_type="ALL", from_date=(now - dt.timedelta(hours=6)).strftime("%Y-%m-%dT%H:%M:%S"), to_date=now.strftime("%Y-%m-%dT%H:%M:%S"), page_size=50)
            rows = tx.get("transactions", tx) if isinstance(tx, dict) else tx
            for t in rows:
                if str(t.get("transactionType", "")).upper() != "DEAL": continue
                try: ol, cl = float(t.get("openLevel")), float(t.get("closeLevel"))
                except Exception: continue
                if abs(ol - p["entry"]) <= 2.0:
                    log("tx:", t.get("instrumentName"), "open", ol, "close", cl, "P&L", t.get("profitAndLoss"))
                    return cl, "ig_stop" if (p["side"]*(cl - ol) < 0) else "ig_limit"
        except Exception as e: log("transactions:", e)
        try:
            act = self.ig.fetch_account_activity_by_period(1_800_000)["activities"]   # last 30 min
            for a in act:
                if a.get("epic") == EPIC and ("clos" in str(a.get("activity", "")).lower() or a.get("status") in ("CLOSED", "DELETED")):
                    return float(a.get("level") or a.get("details", {}).get("level") or np.nan), "ig_stop_or_limit"
        except Exception as e: log("activity:", e)
        return np.nan, "ig_closed"

    def close(self, how):
        p = self.pos
        if self.dry: log("dry run — would close", how); self.pos = None; return
        r = self.ig.close_open_position(deal_id=p["deal_id"], direction="SELL" if p["side"] == 1 else "BUY", epic=None, expiry=None, level=None, order_type="MARKET", quote_id=None, size=p.get("size", self.size))
        lvl = float(r.get("level") or np.nan)
        self.book(lvl, how)

    def resolve_pending(self):
        """A stop/limit exit whose level was unknown when booked (IG posts the transaction a few seconds late): re-query and patch the row."""
        pend = self.state.get("pending_exit")
        if not pend: return
        try:
            now = utcnow(); tx = self.ig.fetch_transaction_history(trans_type="ALL", from_date=(now - dt.timedelta(hours=12)).strftime("%Y-%m-%dT%H:%M:%S"), to_date=now.strftime("%Y-%m-%dT%H:%M:%S"), page_size=50)
            rows = tx.get("transactions", tx) if isinstance(tx, dict) else tx
            for t in rows:
                if str(t.get("transactionType", "")).upper() != "DEAL": continue
                try: ol, cl = float(t.get("openLevel")), float(t.get("closeLevel"))
                except Exception: continue
                if abs(ol - pend["entry"]) <= 2.0:
                    pts = pend["side"]*(cl - ol); how = "ig_stop" if pts < 0 else "ig_limit"
                    lines = open(TRADES).read().splitlines()
                    for k, ln in enumerate(lines):
                        if ln.startswith(pend["opened"]) and ",nan,nan," in ln:
                            f = ln.split(","); f[5] = f"{cl:.2f}"; f[6] = f"{pts:.2f}"; f[7] = how; lines[k] = ",".join(f)
                    open(TRADES, "w").write("\n".join(lines) + "\n")
                    self.beq.add(pts*pend.get("size", self.size), "ignition")
                    self.state["dpl"] += pts; self.state["pending_exit"] = None; self.save(); log(f"pending exit resolved: {how} at {cl} -> {pts:+.1f} pts"); return
            pend["tries"] = pend.get("tries", 0) + 1
            if pend["tries"] >= 6: self.state["pending_exit"] = None; log("pending exit: not found after 6 tries")
            self.save()
        except Exception as e: log("resolve_pending:", e)

    def book(self, lvl, how):
        p = self.pos; s = p["side"]; pts = s*(lvl - p["entry"]) if not np.isnan(lvl) else np.nan
        if np.isnan(lvl): self.state["pending_exit"] = {"opened": p["opened"], "entry": p["entry"], "side": s, "tries": 0, "size": p.get("size", self.size)}
        else: self.beq.add(pts*p.get("size", self.size), "ignition")
        hdr = not os.path.exists(TRADES)
        with open(TRADES, "a") as f:
            if hdr: f.write("opened,closed,side,paper_entry,ig_entry,ig_exit,pts,how,bars\n")
            f.write(f"{p['opened']},{utcnow().isoformat()},{s},{p['paper_entry']:.2f},{p['entry']:.2f},{lvl:.2f},{pts:.2f},{how},{p['bars']}\n")
        self.state["dpl"] += 0 if np.isnan(pts) else pts; self.state["last_exit_bar"] = len(self.bars) - 1
        log(f"CLOSED {how} at {lvl} -> {pts:+.1f} pts (day {self.state['dpl']:+.1f}, trades {self.state['ntr']})")
        self.pos = None; self.save()

    def recover_position(self):
        try:
            other = set()                                  # range lots and news-fade positions share the epic: never adopt them
            try:
                rs = json.load(open(f"{OUT}/range_state.json"))
                for v in rs.values():
                    for pp in (v.get("pos") or {}).values():
                        if pp: other |= {l.get("deal_id") for l in pp.get("lots", [])}
            except Exception: pass
            other |= {v["pos"]["deal_id"] for v in self.state.get("news", {}).values() if v.get("pos")}
            for f, get in ((f"{OUT}/wvb_state.json", lambda st: [m.get("pos") for m in st.values() if isinstance(m, dict)]),     # doc 228: the Williams breakout's positions
                           (f"{OUT}/spike_state.json", lambda st: list((st.get("pos") or {}).values())),                      # the spike engine's positions
                           (f"{OUT}/noise_state.json", lambda st: [st.get("pos")]),                                           # doc 300 fix: noise momentum's position
                           (f"{OUT}/overnight_state.json", lambda st: [st.get("pos")]),
                           (f"{OUT}/prefomc_state.json", lambda st: [st.get("pos")]),                                         # doc 566c: the pre-Fed-meeting position
                           (f"{OUT}/score_state.json", lambda st: [st.get("pos")]),                                           # 4 Dec review: the score book's position
                           (f"{OUT}/flush_state.json", lambda st: list((st.get("pos") or {}).get("lots", []))),               # 4 Dec review: the flush-bid lots
                           (f"{OUT}/coil_state.json", lambda st: [st.get("pos")]),                                            # doc 352a: the coil book's position
                           ):                                      # doc 300: the overnight Nasdaq position
                try: other |= {p.get("deal_id") for p in get(json.load(open(f))) if p}
                except FileNotFoundError: pass
                except Exception as e: log(f"{f} unreadable — not adopting any unknown position:", e); return
            try:   # doc 210 (DK 10 Nov: both live books on one account): never adopt the DAILY books' positions (runs/ig_daily_live)
                other |= {q["deal_id"] for q in json.load(open("runs/ig_daily_live/state.json")).get("pos", [])}
            except FileNotFoundError: pass
            except Exception as e: log("daily-book state unreadable — not adopting any unknown position:", e); return
            try:   # checker 369 defect 9: the DEMO daily books' positions too (8 Dec: this runner adopted and closed their US Tech 100 positions)
                other |= {q["deal_id"] for q in json.load(open("runs/ig_daily/state.json")).get("pos", [])}
            except FileNotFoundError: pass
            except Exception as e: log("daily-book state unreadable — not adopting any unknown position:", e); return
            for x in self.ig.fetch_open_positions()["positions"]:
                if x["market"]["epic"] == EPIC and x["position"]["dealId"] not in other:
                    p = x["position"]; s = 1 if p["direction"] == "BUY" else -1
                    self.pos = {"deal_id": p["dealId"], "side": s, "entry": float(p["level"]), "paper_entry": np.nan, "atr": float(self.state.get("last_atr", 30.0)), "opened": p.get("createdDateUTC", ""),
                                "bar_i": 0, "best": float(p["level"]), "be": False, "stop": float(p["stopLevel"] or 0), "bars": int(self.state.get("open_bars", 0)), "size": float(p["size"])}
                    log("recovered open position", self.pos["deal_id"])
        except Exception as e: log("recover:", e)

    def save(self):
        if self.pos: self.state.update(last_atr=self.pos["atr"], open_bars=self.pos["bars"])
        json.dump(self.state, open(STATE, "w"), indent=1)

    # ---------------------------------------------------------------- loop
    def open_stream(self):
        runner = self
        ls = LightstreamerClient(self.ls_endpoint, None); ls.connectionDetails.setUser(self.stream_acc); ls.connectionDetails.setPassword(self.stream_pw)
        class CL(ClientListener):
            def onStatusChange(self, status): log("ls status:", status)
            def onServerError(self, code, message): log("ls server error:", code, message)
        ls.addListener(CL()); ls.connect(); log("stream user", self.stream_acc, "endpoint", self.ls_endpoint)
        self.ls = ls; self.subscribe([EPIC])

    def subscribe(self, epics):
        runner = self
        class L(SubscriptionListener):
            def __init__(self, name, bidf, ofrf, epic): self.name, self.bidf, self.ofrf, self.epic = name, bidf, ofrf, epic
            def onItemUpdate(self, u):
                try:
                    runner.ticks += 1
                    if runner.ticks <= 3: log(self.name, self.epic, "update:", {f: u.getValue(f) for f in (self.bidf, self.ofrf)})
                    if self.name == runner.feed: runner.on_tick({"BID": u.getValue(self.bidf), "OFR": u.getValue(self.ofrf)}, self.epic)
                except Exception: log("on_tick error:", traceback.format_exc())
            def onSubscriptionError(self, code, message): log(self.name, self.epic, "subscription error", code, message)
            def onSubscription(self): log(self.name, self.epic, "subscribed"); runner.feed = runner.feed or self.name
        for e in epics:
            sub = Subscription(mode="DISTINCT", items=[f"CHART:{e}:TICK"], fields=["BID", "OFR", "UTM"]); sub.addListener(L("CHART", "BID", "OFR", e))
            sub2 = Subscription(mode="MERGE", items=[f"MARKET:{e}"], fields=["BID", "OFFER", "UPDATE_TIME", "MARKET_STATE"]); sub2.addListener(L("MARKET", "BID", "OFFER", e))
            self.ls.subscribe(sub); self.ls.subscribe(sub2); log("streaming", e)

    def run(self):
        last_check = time.time()
        while utcnow() < self.end:
            time.sleep(1)
            if time.time() - last_check > 60:
                last_check = time.time()
                if self.pos and not self.dry: self.check_closed_by_ig()
                for e, c in list(self.cur.items()):
                    if c and (utcnow() - c["ts"]).total_seconds() > BAR*60 + 20: self.close_bar(e)
        if self.pos: self.close("session_end")
        if getattr(self, "spike", None):
            try: self.spike.end_of_job()
            except Exception: log("spike engine end:", traceback.format_exc())
        if getattr(self, "emac", None):
            try: self.emac.end_of_job()
            except Exception: pass
        if getattr(self, "noise", None):
            try: self.noise.end_of_job()
            except Exception: log("noise engine end:", traceback.format_exc())
        if getattr(self, "score", None):
            try: self.score.end_of_job()
            except Exception: log("score engine end:", traceback.format_exc())
        if getattr(self, "flush", None):
            try: self.flush.end_of_job()
            except Exception: log("flush engine end:", traceback.format_exc())
        if getattr(self, "coil", None):
            try: self.coil.end_of_job()
            except Exception: log("coil engine end:", traceback.format_exc())
        if getattr(self, "wvb", None):
            try: self.wvb.end_of_job()
            except Exception: log("Williams breakout engine end:", traceback.format_exc())
        if self.engine:
            try: self.engine.end_of_job()
            except Exception: log("range engine end:", traceback.format_exc())
        self.save(); self.ls.disconnect(); log("done; ticks", self.ticks, "bars", len(self.bars))


def order_test(r):
    """DEMO ONLY: open the minimum position with stop/limit attached, move the stop, close at market. Proves the order path."""
    if LIVE: log("order test refused on the LIVE account"); return
    d = P7.features(r.bars); row = d.iloc[-1]; atr = float(row.atr) if not np.isnan(row.atr) else 30.0
    for a in r.ig.fetch_accounts()["accounts"]:
        log("account", a["accountId"], a["accountType"], a.get("currency"), "balance", a.get("balance"), "preferred", a.get("preferred"), "status", a.get("status"))
    mkt = r.ig.fetch_market_by_epic(EPIC); curs = [c["code"] for c in mkt["instrument"]["currencies"]]; rules = mkt["dealingRules"]
    log("market currencies", curs, "min size", rules["minDealSize"], "min stop", rules.get("minNormalStopOrLimitDistance"), "status", mkt["snapshot"]["marketStatus"])
    log(f"ORDER TEST on demo {r.acc}: BUY {r.size}/pt {EPIC} in {r.ccy}, stop {P7.STOP}, limit +{P7.TGT_ATR*atr:.0f}")
    res = r.ig.create_open_position(currency_code=r.ccy, direction="BUY", epic=EPIC, expiry=r.expiry, force_open=True, guaranteed_stop=False, level=None,
                                    limit_distance=round(P7.TGT_ATR*atr, 1), limit_level=None, order_type="MARKET", quote_id=None, size=r.size,
                                    stop_distance=P7.STOP, stop_level=None, trailing_stop=False, trailing_stop_increment=None)
    log("open ->", {k: res.get(k) for k in ("dealStatus", "reason", "level", "dealId", "stopLevel", "limitLevel", "dealReference")})
    if res.get("dealStatus") != "ACCEPTED": return

    time.sleep(3); lvl = float(res["level"])
    up = r.ig.update_open_position(limit_level=None, stop_level=round(lvl - P7.STOP + 5, 1), deal_id=res["dealId"])
    log("move stop ->", {k: up.get(k) for k in ("dealStatus", "reason", "stopLevel")})
    time.sleep(3)
    cl = r.ig.close_open_position(deal_id=res["dealId"], direction="SELL", epic=None, expiry=None, level=None, order_type="MARKET", quote_id=None, size=r.size)
    log("close ->", {k: cl.get(k) for k in ("dealStatus", "reason", "level", "profit", "profitCurrency")})
    try:
        pts = float(cl["level"]) - lvl; log(f"round trip: in {lvl} out {cl['level']} = {pts:+.1f} pts (spread cost) in {time.time():.0f}")
    except Exception: pass


if __name__ == "__main__":
    minutes = int(sys.argv[1]) if len(sys.argv) > 1 else 60
    dry = "--dry" in sys.argv
    end = utcnow() + dt.timedelta(minutes=minutes)
    try:
        if "--tx" in sys.argv:
            u, p_, k = (os.environ[x].strip() for x in ("IG_USERNAME", "IG_PASSWORD", "IG_API_KEY"))
            ig = IGService(u, p_, k, acc_type=ACC_TYPE, return_dataframe=False); __import__("ig_net").guard(ig.session); sess = ig.create_session()
            sb = [a for a in ig.fetch_accounts()["accounts"] if a["accountType"] == "SPREADBET"]
            if sb and sess.get("currentAccountId") != sb[0]["accountId"]: ig.switch_account(sb[0]["accountId"], True)
            now = utcnow(); tx = ig.fetch_transaction_history(trans_type="ALL", from_date=(now - dt.timedelta(hours=48)).strftime("%Y-%m-%dT%H:%M:%S"), to_date=now.strftime("%Y-%m-%dT%H:%M:%S"), page_size=100)
            rows = tx.get("transactions", tx) if isinstance(tx, dict) else tx
            with open(f"{OUT}/tx.txt", "w") as f:
                for t in rows:
                    line = " | ".join(f"{k}={t.get(k)}" for k in ("dateUtc", "instrumentName", "transactionType", "size", "openLevel", "closeLevel", "profitAndLoss", "reference"))
                    log(line); f.write(line + "\n")
            sys.exit(0)
        if "--markets" in sys.argv:
            u, p_, k = (os.environ[x].strip() for x in ("IG_USERNAME", "IG_PASSWORD", "IG_API_KEY"))
            ig = IGService(u, p_, k, acc_type=ACC_TYPE, return_dataframe=False); __import__("ig_net").guard(ig.session); sess = ig.create_session()
            sb = [a for a in ig.fetch_accounts()["accounts"] if a["accountType"] == "SPREADBET"]
            if sb and sess.get("currentAccountId") != sb[0]["accountId"]: ig.switch_account(sb[0]["accountId"], True)
            for a in ig.fetch_accounts()["accounts"]: log("account", a["accountType"], "balance", a.get("balance") if not LIVE else "(hidden on live)")
            epics = ["IX.D.NASDAQ.CASH.IP", "IX.D.DOW.DAILY.IP", "IX.D.DAX.DAILY.IP", "IX.D.FTSE.DAILY.IP", "IX.D.SPTRD.DAILY.IP", "CS.D.EURUSD.TODAY.IP", "CS.D.GBPUSD.TODAY.IP", "CS.D.USCGC.TODAY.IP", "CC.D.LCO.USS.IP"]
            with open(f"{OUT}/markets.txt", "w") as f:
                for e in epics:
                    try:
                        m = ig.fetch_market_by_epic(e); ins, r, sn = m["instrument"], m["dealingRules"], m["snapshot"]
                        bands = [(b.get("min"), b.get("max"), b.get("margin")) for b in (ins.get("marginDepositBands") or [])][:3]
                        line = (f"{e} | {ins.get('name')} | expiry {ins.get('expiry')} | minSize {r['minDealSize']} | minStop {r.get('minNormalStopOrLimitDistance')} | "
                                f"marginFactor {ins.get('marginFactor')} {ins.get('marginFactorUnit')} | bands {bands} | bid {sn.get('bid')} offer {sn.get('offer')} | "
                                f"valueOfOnePip {ins.get('valueOfOnePip')} onePipMeans {ins.get('onePipMeans')} | status {sn.get('marketStatus')} | ccy {[c['code'] for c in ins.get('currencies', [])]}")
                    except Exception as ex: line = f"{e} | ERROR {ex}"
                    log(line); f.write(line + "\n"); time.sleep(2)
            sys.exit(0)
        if "--order-test" in sys.argv:
            r = Runner(end, True); order_test(r); r.ls.disconnect(); sys.exit(0)
        Runner(end, dry).run()
    except SystemExit: pass
    except Exception:
        log("FATAL", traceback.format_exc())
        open(f"{OUT}/last_error.txt", "w").write(traceback.format_exc())
    sys.stdout.flush(); os._exit(0)   # daemon stream threads otherwise trip a lock at interpreter shutdown
