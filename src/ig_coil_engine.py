"""
AUCLAIRSDAD "COIL IGNITION" BOOK on IG US Tech 100 - DEMO ONLY (docs 350-352a; DK 5 Dec 08:38 "Crack on", 09:14 "Keep going").
His own Sierra Chart study (docs/auclairsdad/CoilIgnition_part1/2.cpp.txt) with the inputs HE ran it with (his post of 29 Jul 2026), minus the
order-flow condition, which IG cannot supply. Backtest on complete price bars (doc 361; IG cost 1.2 cash hours / 2.2 outside): 2024 +2,195 pts, Jan-Nov 2025 -540, Dec 2025-Nov 2026 +783;
about 4 trades a weekday, 52% won, winner ~+48, loser ~-47. (Docs 352-358 quoted higher figures from bars with missing overnight sessions.) NOT PROVEN: the pre-registered pass mark was
narrowly missed (2025 lost), and the checker showed the result turns negative if the high is assumed to come before the low inside every fast minute -
the 27.5-point trail is inside one-minute noise and one-minute data cannot settle it. THIS ENGINE EXISTS TO SETTLE THAT WITH REAL FILLS.
Promotion rule: 2 weeks and 20+ trades; DK decides; nothing goes live on backtests.

Rule (each completed 5-minute bar i of US Tech 100, all sessions):
  ATR = Wilder ATR(20). Coil = highest high / lowest low of bars i-5..i-1; coiled if (coil high - coil low) / ATR[i-1] <= 4.0.
  Ignited if true range[i] / ATR[i-1] >= 1.25. LONG if close[i] > coil high and close in the upper half of the bar; SHORT mirror.
  Trend gate (close beyond EMA36 and EMA72, EMA36 beyond EMA72) and range-expansion gate ((high - low) >= 1.3 x mean true range of the 5 coil bars):
  both ON (doc 361 corrected doc 358: on complete price bars gates-on made +2,438 pts after IG cost over 2024-Nov 2026, gates-off +2,020 with twice the
  worst stretch). Both are worked out and logged for every setup, so the demo record can be split by them. IG_COIL_GATES=0 turns them off.
  Entry: market, as soon as the bar completes; one position; IG minimum size.
  Exit: hard stop 50 pts resting on IG. Once the mid price is 47 pts in favour the stop is moved to 27.5 pts behind the best mid price and ratcheted on
  ticks (IG holds the stop, so it fills in real time on IG's own quote). No target, no time stop. Closed at market at 15:55 New York.
  No entries from bars starting 15:50-18:05 NY, Fri from 15:50, Sat, Sun before 18:05. At most 5 trades a trading day (day starts 18:00 NY); 5-bar cooloff after an exit.
Safety (independent code review, 5 Dec - doc 353a): an order whose confirmation is unclear is resolved against IG's open positions before anything else is done;
  a rejected close keeps the position on the book; stop updates run on a worker thread (never in the stream callback) and must be explicitly ACCEPTED;
  if the trail level cannot be placed and the market trades through it, the position is closed at market; a position found on a new trading day or in the
  closed window is flattened; bars come from the range engine's checked 5-minute store (IG history + stream), and a signal bar built from a stalled stream is skipped.
Logs: <OUT>/coil_signals.csv (EVERY core setup with each gate's pass/fail and what was done - his logger method), <OUT>/coil_trades.csv
(fills, slippage vs the signal close, spread, best excursion, whether the trail armed, exit). State: <OUT>/coil_state.json.
"""
import os, json, csv, time, threading, datetime as dt, traceback
import numpy as np, pandas as pd
from ig_mode import OUT, LIVE

STATE = f"{OUT}/coil_state.json"; TRADES = f"{OUT}/coil_trades.csv"; SIGS = f"{OUT}/coil_signals.csv"
TZ = "America/New_York"; ATRN = 20; COIL = 5; MAXC = 4.0; MINEXP = 1.25; CPOS = 0.5; F1 = 36; F2 = 72; REXP = 1.3
STOP = 50.0; ACT = 47.0; OFF = 27.5; MAXD = 5; COOL = 5; MAXB = 1500; MINBARS = 120
_sk = os.environ.get("IG_COIL_SKIP_UTC", "")   # doc 420 (22 Dec): "7-13" = no entries from 07:00 to 13:00 UTC. Set on the DEMO workflow only; unset (live) = no change
SKIPH = tuple(int(x) for x in _sk.split("-")) if _sk.count("-") == 1 and all(x.strip().isdigit() for x in _sk.split("-")) else None
GATES = os.environ.get("IG_COIL_GATES", "1") == "1"   # doc 361 (6 Dec, evening): gates ON again. Doc 358 turned them off on figures from price bars that had whole overnight sessions missing; on the complete bars gates-on made more after IG cost (+2,438 against +2,020 over 2024-Nov 2026) with half the worst stretch, so doc 358's own rule keeps gates on. Gates-off is still his likely setting (87 trades against his 85 in January). Both gates are computed and logged on every setup, so demo measures both.
COLS = ["open", "high", "low", "close", "vol", "delta", "spread"]
# doc 547 (1 Jan 2027; DK: "coil is only one or two tweaks from succeas"): DEMO ONLY, set in ig-demo.yml; ignored on live whatever the environment says.
#   IG_COIL_ENTRY=hold10 : a signal is not dealt at once. It waits two completed 5-minute bars (10 minutes) and is then dealt at market ONLY IF price never traded
#                          HOLD_ADV points against the signal close during the wait and is not more than HOLD_RUN points beyond it. Otherwise no trade.
#   IG_COIL_TRACK=1      : for every setup (dealt or not) log the close 10 and 20 minutes later and the worst price against it, to <OUT>/coil_hold_log.csv.
_en = "" if LIVE else os.environ.get("IG_COIL_ENTRY", "").strip().lower()
ENTRY = "hold10" if _en == "hold10" else ""; TRACK = (not LIVE) and os.environ.get("IG_COIL_TRACK", "") == "1"   # checker 546: only the exact value hold10 switches it on
HOLD_ADV = 30.0; HOLD_RUN = 25.0; HOLD_BARS = 2; HOLDLOG = f"{OUT}/coil_hold_log.csv"


def utcnow(): return dt.datetime.now(dt.timezone.utc)
def log(*a): print(utcnow().strftime("%H:%M:%S"), "[coil]", *a, flush=True)


def wilder_atr(h, l, c, n):
    pc = np.r_[c[0], c[:-1]]; tr = np.maximum(h - l, np.maximum(np.abs(h - pc), np.abs(l - pc))); tr[0] = h[0] - l[0]; a = np.empty(len(tr)); a[0] = tr[0]
    for i in range(1, len(tr)):
        if i < n: a[i] = (a[i - 1] * i + tr[i]) / (i + 1)
        elif i == n: a[i] = tr[i - n + 1:i + 1].mean()
        else: a[i] = (a[i - 1] * (n - 1) + tr[i]) / n
    return tr, a


def setup(b):
    """Reading for the LAST bar of b: dict(side, atr, contract, expa, cpos, htf, rexp_ok, rexp) - side 0 if no core setup. Same formulas as the tests."""
    o, h, l, c = (b[k].values.astype(float) for k in ("open", "high", "low", "close")); n = len(c); i = n - 1
    tr, atr = wilder_atr(h, l, c, ATRN); ra = atr[i - 1]; ch = h[i - COIL:i].max(); cl = l[i - COIL:i].min()
    contract = (ch - cl) / ra if ra > 0 else np.inf; expa = tr[i] / ra if ra > 0 else 0.0; rng = h[i] - l[i]; cpos = (c[i] - l[i]) / rng if rng > 0 else 0.5
    S = pd.Series(c); ef = S.ewm(span=F1, adjust=False).mean().values[i]; es = S.ewm(span=F2, adjust=False).mean().values[i]
    side = 0
    if contract <= MAXC and expa >= MINEXP:
        if c[i] > ch and cpos >= CPOS: side = 1
        elif c[i] < cl and cpos <= 1 - CPOS: side = -1
    htf = bool((c[i] > ef and c[i] > es and ef > es) if side == 1 else (c[i] < ef and c[i] < es and ef < es) if side == -1 else False)
    mtr = tr[i - COIL:i].mean(); rexp = rng / mtr if mtr > 0 else 0.0
    return dict(side=side, atr=float(atr[i]), contract=float(contract), expa=float(expa), cpos=float(cpos), htf=htf, rexp=float(rexp), rexp_ok=bool(rexp >= REXP))


def closed_for_entry(ts):
    ny = ts.tz_convert(TZ); m = ny.hour * 60 + ny.minute; d = ny.weekday()
    return (950 <= m < 1085) or d == 5 or (d == 6 and m < 1085) or (d == 4 and m >= 950)


def trading_day(ts): return str((ts.tz_convert(TZ) + pd.Timedelta(hours=6)).date())


class CoilEngine:
    def __init__(self, ig, ccy, dry, range_engine, book, notional_fn, name="NQ", buf=None):
        self.loss_limit = 0.0
        if LIVE:   # doc 377 (DK 15 Dec 15:27 "Put Coil into action. Then we'll see."): live only while "coil" is in config/live_pot.json intraday engines and not paused
            import live_limits as L
            if "coil" not in [e.lower() for e in L.engines("intraday")]: raise SystemExit("coil engine: not in the live intraday engines (config/live_pot.json)")
            pz, why = L.paused("coil")
            if pz: raise SystemExit(f"coil engine paused on live: {why}")
            self.loss_limit = float(L.C.get("book_loss_limits_gbp", {}).get("coil", 0) or 0)
        self.ig, self.ccy, self.dry, self.eng, self.beq, self.notional_fn, self.name = ig, ccy, dry, range_engine, book, notional_fn, name
        self.st = json.load(open(STATE)) if os.path.exists(STATE) else {}
        for k, v in (("pos", None), ("days", {}), ("last_exit", None), ("pending", None)): self.st.setdefault(k, v)
        if ENTRY or TRACK: log(f"demo entry mode: {ENTRY or 'market'}{' + every-signal log' if TRACK else ''} (doc 547)")
        if _en and not ENTRY: log(f"IG_COIL_ENTRY={_en!r} is not a known entry mode - ignored, entries at market")
        self.hold_bar = None   # checker 546: the bar a hold10 decision was made on (the backtest keeps the slot through that bar)
        self.ok = name in range_engine.mkt and name not in range_engine.disabled
        self.own = buf.tail(MAXB) if buf is not None else None       # tests only: a supplied bar history
        self.vols = []; self.lock = threading.RLock(); self.job = utcnow().isoformat(timespec="seconds"); self.last_sync = 0.0; self.stop_evt = threading.Event()
        self.last_bar = None; self.last_spread = np.nan
        if not dry: threading.Thread(target=self.worker, daemon=True, name="coil-worker").start()
        p = self.st.get("pos")
        log(("on" if self.ok else "idle (no bars)"), name, f"| stop {STOP:.0f}, trail arms +{ACT:.0f}, trails {OFF}", f"| carried position {p.get('deal_id')}" if p else "")

    def bars(self):
        if self.own is not None: return self.own
        b = getattr(self.eng, "bars5", {}).get(self.name)
        if b is None or not len(b): return pd.DataFrame(columns=["open", "high", "low", "close"])
        b = b[["open", "high", "low", "close"]].tail(MAXB)
        if b.index.tz is None: b = b.tz_localize("UTC")
        return b

    def real(self, p): return bool(p) and p.get("deal_id") not in (None, "dry")

    # ------------------------------------------------------------------ bars
    def on_bar5(self, epic, c):
        if not self.ok or self.eng.epic2name.get(epic) != self.name: return
        try:
            ts = pd.Timestamp(c["ts"]); ts = ts.tz_localize("UTC") if ts.tzinfo is None else ts
            if self.own is not None:
                row = pd.DataFrame([dict(open=c["open"], high=c["high"], low=c["low"], close=c["close"])], index=[ts])
                self.own = pd.concat([self.own[["open", "high", "low", "close"]], row]); self.own = self.own[~self.own.index.duplicated(keep="last")].sort_index().tail(MAXB)
            self.last_spread = c["spread_sum"] / max(c["vol"], 1)
            with self.lock: self.step(ts, float(c["vol"]))
        except Exception: log("step error:", traceback.format_exc())

    def step(self, ts, ticks):
        nxt = ts + pd.Timedelta(minutes=5); self.last_bar = ts
        if self.st.get("pending"): self.settle_pending()
        p = self.st.get("pos")
        if p and p.get("unconfirmed"): self.resolve_unconfirmed(); p = self.st.get("pos")
        if p:
            if self.dry and self.real(p): return                                  # a dry job never touches a real position (review 10)
            self.sync(); p = self.st.get("pos")
            if p and not self.real(p): self.dry_bar(p); p = self.st.get("pos")
            if p and not p.get("unconfirmed") and (self.in_flat_window(nxt) or p.get("day") != trading_day(nxt)):
                self.close("day end 15:55 NY" if self.in_flat_window(nxt) else "flattened: carried into a new session")
        b = self.bars(); self.vols = (self.vols + [ticks])[-60:]
        if ENTRY or TRACK:   # doc 547, demo only: never reached on live (both are off there)
            try: self.hold_step(ts, nxt, b, ticks)
            except Exception: log("hold step error:", traceback.format_exc())
        if len(b) < MINBARS or b.index[-1] != ts: return
        tail = b.index[-(COIL + 2):]
        if (tail[-1] - tail[0]) > pd.Timedelta(minutes=5 * (COIL + 1) + 1): return          # the coil bars must be consecutive
        r = setup(b)
        if r["side"] == 0: return
        day = trading_day(nxt); why = "taken"
        if self.st.get("pos"): why = "skipped: in position"
        elif ENTRY and (self.st.get("wait") or self.hold_bar == ts): why = "skipped: waiting on an earlier signal (hold10)"   # checker 546: also the decision bar itself, as in the backtest
        elif self.st.get("pending"): why = "skipped: last exit not settled"
        elif closed_for_entry(ts): why = "skipped: closed window"
        elif ticks < 20 or (len(self.vols) >= 3 and min(self.vols[-3:-1]) < 20): why = "skipped: stalled-stream bar"   # a near-empty bar, or one straight after a hole (its ticks are a replayed backlog). NOT a volume cap: ignition bars are busy by nature
        elif SKIPH and SKIPH[0] <= pd.Timestamp(nxt).hour < SKIPH[1]: why = "skipped: European morning (demo test, doc 420)"
        elif GATES and not r["htf"]: why = "rejected: trend gate"
        elif GATES and not r["rexp_ok"]: why = "rejected: range expansion"
        elif self.st["days"].get(day, 0) >= MAXD: why = "skipped: 5 trades today"
        elif self.st.get("last_exit") and (ts - pd.Timestamp(self.st["last_exit"])) < pd.Timedelta(minutes=5 * COOL): why = "skipped: cooloff"
        elif self.beq and not self.beq.day_ok(): why = "skipped: book day stop"
        elif self.live_lost() <= -self.loss_limit < 0: why = "skipped: coil live loss limit reached (DK restarts it)"
        if why == "taken" and ENTRY == "hold10":   # doc 547: wait two bars instead of dealing now
            self.st["wait"] = dict(bar=ts.isoformat(), side=int(r["side"]), close=float(b.close.iloc[-1]), r={k: (bool(v) if isinstance(v, (bool, np.bool_)) else int(v) if isinstance(v, (int, np.integer)) else float(v) if isinstance(v, (float, np.floating)) else v) for k, v in r.items()})
            self.save(); why = "waiting 10 minutes (hold10)"
        if why == "taken": why = self.open(r, ts, day, float(b.close.iloc[-1]))
        self.sig_log(ts, r, why, float(b.close.iloc[-1]))
        if TRACK:
            self.st.setdefault("track", []).append(dict(bar=ts.isoformat(), side=int(r["side"]), close=float(b.close.iloc[-1]), what=str(why))); self.st["track"] = self.st["track"][-40:]; self.save()

    # ------------------------------------------------------------------ doc 547: hold-confirmation entry and the every-signal log (DEMO ONLY)
    @staticmethod
    def path_after(b, bar, side, close, nbars):
        """(bars seen, close of the nbars-th bar after the signal bar, worst points against the signal close over those bars) from completed 5-minute bars."""
        w = b[(b.index > bar) & (b.index <= bar + pd.Timedelta(minutes=5 * nbars))]
        if not len(w): return 0, np.nan, np.nan
        adv = float(close - w.low.min()) if side == 1 else float(w.high.max() - close)
        return len(w), float(w.close.iloc[-1]), adv

    def hold_step(self, ts, nxt, b, ticks=np.nan):
        w = self.st.get("wait")
        if w and ENTRY == "hold10":
            bar = pd.Timestamp(w["bar"]); due = bar + pd.Timedelta(minutes=5 * HOLD_BARS)
            if ts >= due:
                self.st["wait"] = None; self.save()                                 # checker 546: cleared and saved FIRST - whatever happens below, one decision per signal
                if ts == due: self.hold_bar = ts
                side = int(w["side"]); sc = float(w["close"]); n = 0; last = adv = run = np.nan
                try:
                    n, last, adv = self.path_after(b, bar, side, sc, HOLD_BARS); day = trading_day(nxt)
                    if n: adv = round(adv, 2); run = round(side * (last - sc), 2)   # to the penny: a touch at exactly 30.0 cancels, a run of exactly 25.0 is allowed (as the backtest)
                    if ts > due or n < HOLD_BARS or not len(b) or b.index[-1] != ts: out = "no trade: bars missing during the wait"
                    elif ticks < 20 or (len(self.vols) >= 2 and self.vols[-2] < 20): out = "no trade: stalled-stream bar during the wait"   # same guard as a signal bar: a near-empty bar has no real low/high/close
                    elif adv >= HOLD_ADV: out = f"no trade: went {adv:.1f} against during the wait"
                    elif run > HOLD_RUN: out = f"no trade: already {run:.1f} beyond the signal"
                    elif self.st.get("pos") or self.st.get("pending"): out = "no trade: position or unsettled exit"
                    elif closed_for_entry(ts): out = "no trade: closed window"
                    elif SKIPH and SKIPH[0] <= pd.Timestamp(nxt).hour < SKIPH[1]: out = "no trade: European morning (demo test, doc 420)"   # the stand-aside hours are about when the order goes
                    elif self.st["days"].get(day, 0) >= MAXD: out = "no trade: 5 trades today"
                    elif self.beq and not self.beq.day_ok(): out = "no trade: book day stop"
                    else: out = self.open(dict(w["r"], side=side), ts, day, float(last))
                except Exception:
                    log("hold decision error:", traceback.format_exc())
                    out = "error at the decision: a position IS on the book (see the job log)" if self.st.get("pos") else "error at the decision: no position recorded (see the job log)"
                log(f"hold10 {w['bar']} {'BUY' if side == 1 else 'SELL'} signal {sc:.1f}: worst against {adv:.1f}, now {run:+.1f} -> {out}")
                self.hold_log(w["bar"], side, sc, "decision", n, last, adv, out, c10=last, a10=adv, n10=n)
        if TRACK and self.st.get("track"):
            keep = []
            for q in self.st["track"]:
                bar = pd.Timestamp(q["bar"])
                if ts < bar + pd.Timedelta(minutes=20): keep.append(q); continue
                try:
                    n2, c10, a10 = self.path_after(b, bar, q["side"], q["close"], 2); n4, c20, a20 = self.path_after(b, bar, q["side"], q["close"], 4)
                    self.hold_log(q["bar"], q["side"], q["close"], "track", n4, c20, a20, q["what"], c10=c10, a10=a10, n10=n2)
                except Exception: log("hold track error (entry dropped):", traceback.format_exc())
            if len(keep) != len(self.st["track"]): self.st["track"] = keep; self.save()

    def hold_log(self, bar, side, close, kind, n, last, adv, what, c10=np.nan, a10=np.nan, n10=0):
        """One row per hold10 decision (kind decision: the two wait bars, in both the _10 and the last columns) and, with TRACK, one per setup 20 minutes on (kind track:
        _10 = the first two bars after the signal bar, last = the first four). The decision bar is always bar + 10 minutes; coil_trades.csv carries it as signal_bar."""
        new = not os.path.exists(HOLDLOG) or os.path.getsize(HOLDLOG) == 0
        with open(HOLDLOG, "a") as f:
            if new: f.write("bar,side,signal_close,kind,bars_10,close_10,worst_against_10,bars_seen,close_last,worst_against,what,logged\n")
            f.write(f"{bar},{int(side)},{float(close):.1f},{kind},{n10},{c10:.1f},{a10:.1f},{n},{last:.1f},{adv:.1f},{' '.join(str(what).replace(',', ';').split())},{utcnow().isoformat(timespec='seconds')}\n")

    def live_lost(self):
        """Live only: this book's own closed result in pounds (from the live book log). 0 on demo or when no limit is set."""
        if not self.loss_limit or not self.beq: return 0.0
        try: return float(sum(float(r[2]) for r in self.beq.s.get("log", []) if str(r[1]).lower() == "coil"))
        except Exception: return 0.0

    @staticmethod
    def in_flat_window(nxt):
        ny = nxt.tz_convert(TZ); m = ny.hour * 60 + ny.minute; d = ny.weekday()
        return (955 <= m < 1085) or d == 5 or (d == 6 and m < 1085) or (d == 4 and m >= 955)

    def sig_log(self, ts, r, why, close):
        new = not os.path.exists(SIGS)
        with open(SIGS, "a") as f:
            if new: f.write("bar,side,close,atr,contract,expa,cpos,trend_ok,rexp,rexp_ok,spread,what,logged\n")
            f.write(f"{ts.isoformat()},{r['side']},{close:.1f},{r['atr']:.2f},{r['contract']:.2f},{r['expa']:.2f},{r['cpos']:.2f},{int(r['htf'])},{r['rexp']:.2f},{int(r['rexp_ok'])},"
                    f"{self.last_spread:.2f},{why},{utcnow().isoformat(timespec='seconds')}\n")

    # ------------------------------------------------------------------ orders
    def open_ids(self):
        return {x["position"]["dealId"]: x for x in self.ig.fetch_open_positions()["positions"]}

    def find_new(self, before, side, size):
        """A position on our market, our direction and size, that was not open before the order. Returns (deal_id, level) or None; raises if IG cannot be read."""
        mk = self.eng.mkt[self.name]
        for did, x in self.open_ids().items():
            pp = x["position"]
            if did in before or x["market"]["epic"] != mk["epic"]: continue
            if (1 if pp["direction"] == "BUY" else -1) == side and abs(float(pp.get("size", pp.get("dealSize", 0))) - size) < 1e-9: return did, float(pp["level"])
        return None

    def open(self, r, ts, day, close):
        mk = self.eng.mkt[self.name]; side = r["side"]; spr = float(self.last_spread); size = mk["min"]
        if self.beq: size = self.beq.cap(size, close, self.notional_fn() if self.notional_fn else 0.0, mk["min"])
        if size <= 0: log("refused, 5x exposure cap"); return "refused: 5x exposure cap"
        base = dict(side=side, sz=size, sig_ts=ts.isoformat(), sig_close=close, atr=r["atr"], spread=spr, armed=False, day=day, job=self.job, fails=0, miss=0, t=utcnow().isoformat(timespec="seconds"))
        if self.dry: px = close; deal = "dry"
        else:
            try: before = sorted(self.open_ids())
            except Exception as ex: log("cannot read open positions before the order - no trade:", ex); return "refused: IG positions unreadable"
            res = None
            try:
                res = self.ig.create_open_position(currency_code=self.ccy, direction="BUY" if side == 1 else "SELL", epic=mk["epic"], expiry=mk["expiry"], force_open=True,
                                                   guaranteed_stop=False, level=None, limit_distance=None, limit_level=None, order_type="MARKET", quote_id=None, size=size,
                                                   stop_distance=None, stop_level=round(close - side * STOP, 1), trailing_stop=False, trailing_stop_increment=None)
            except Exception as ex: log("order call raised - resolving against IG:", ex)
            status = (res or {}).get("dealStatus") if isinstance(res, dict) else None
            if status == "REJECTED": log("order rejected:", res.get("reason")); return f"refused: {res.get('reason')}"
            deal = px = None
            if status == "ACCEPTED":
                try: deal = res["dealId"]; px = float(res["level"])
                except Exception: deal = px = None
            if deal is None:                                                          # review 1: unclear confirmation - never assume "no position"
                found = None
                for k in range(3):
                    try:
                        found = self.find_new(set(before), side, size)
                        if found: break
                    except Exception as ex: log("resolve:", ex); found = "unreadable"
                    time.sleep(1.5)
                if found == "unreadable" or (found is None and status is None and res is None):
                    self.st["pos"] = dict(base, unconfirmed=True, before=before, deal_id=None, px=close, best=close, want=close - side * STOP, ig_stop=round(close - side * STOP, 1))
                    self.st["days"][day] = self.st["days"].get(day, 0) + 1; self.save(); log("order state UNCONFIRMED - entries blocked until IG can be read"); return "unconfirmed"
                if found is None: log("order not confirmed and no new position at IG - treated as not filled"); return "refused: no confirmation, no position"
                deal, px = found; log("order confirmation was unclear; position found at IG and adopted:", deal)
        self.st["pos"] = dict(base, deal_id=deal, px=px, best=px, want=px - side * STOP, ig_stop=round(close - side * STOP, 1) if deal != "dry" else px - side * STOP)
        self.st["days"][day] = self.st["days"].get(day, 0) + 1; self.st["days"] = dict(sorted(self.st["days"].items())[-10:]); self.save()
        log(f"OPEN {'BUY' if side == 1 else 'SELL'} {size}/pt at {px} (signal close {close}, slip {side * (px - close):+.1f}) stop {px - side * STOP:.1f}; trail arms at {px + side * ACT:.1f}")
        return "taken"

    def resolve_unconfirmed(self):
        p = self.st["pos"]
        try: found = self.find_new(set(p["before"]), p["side"], p["sz"])
        except Exception as ex: log("unconfirmed order still unresolved:", ex); return
        if found:
            p.pop("unconfirmed", None); p["deal_id"], p["px"] = found; p["best"] = p["px"]; p["want"] = p["px"] - p["side"] * STOP; log("unconfirmed order resolved: position", p["deal_id"], "at", p["px"])
        else: self.st["pos"] = None; log("unconfirmed order resolved: no position at IG")
        self.save()

    def push_stop(self, deal_id, level):
        """REST call, made WITHOUT the lock. True only on an explicit ACCEPTED."""
        try:
            r = self.ig.update_open_position(limit_level=None, stop_level=round(level, 1), deal_id=deal_id)
            if isinstance(r, dict) and r.get("dealStatus") == "ACCEPTED": return True
            log("stop update not accepted:", (r or {}).get("reason") if isinstance(r, dict) else r)
        except Exception as ex: log("update stop:", str(ex)[:160])
        return False

    def worker(self):
        """Every 0.3 s: keep IG's stop at the wanted level; close at market if the trail could not be placed and price is through it; check for closure after a touch."""
        while not self.stop_evt.wait(0.3):
            try:
                with self.lock:
                    p = self.st.get("pos")
                    if not self.real(p) or p.get("unconfirmed"): continue
                    s = p["side"]; deal = p["deal_id"]; want = p["want"]; cur = p["ig_stop"]; act = None
                    if p.get("force_close"): act = "close"
                    elif p.get("hit") and time.time() - self.last_sync > 3.0: act = "sync"
                    elif (want - cur) * s >= 1.0 or (not p["armed"] and abs(want - cur) >= 0.5): act = "move"
                if act == "move":
                    ok = self.push_stop(deal, want)
                    with self.lock:
                        q = self.st.get("pos")
                        if q and q.get("deal_id") == deal:
                            if ok: q["ig_stop"] = round(want, 1); self.save(); log(f"IG stop -> {want:.1f} (best {q['best']:.1f})")
                            else: q["fails"] = q.get("fails", 0) + 1
                    if not ok: time.sleep(1.0)
                elif act == "sync":
                    with self.lock: self.last_sync = time.time(); self.sync()
                elif act == "close":
                    with self.lock: self.close("trail at market (stop update failed)")
            except Exception: log("worker error:", traceback.format_exc()); time.sleep(1.0)

    def on_tick(self, bid, ofr):
        """Every US Tech 100 quote. No network here: it only records the best price, arms the trail and sets the wanted stop; the worker thread talks to IG."""
        if not self.lock.acquire(False): return
        try:
            p = self.st.get("pos")
            if not p or p.get("unconfirmed") or (self.dry and self.real(p)): return
            mid = (bid + ofr) / 2; s = p["side"]; out = bid if s == 1 else ofr
            if p.get("hit"): return                                                    # stop touched: wait for the worker to confirm the closure (review 7)
            if (s == 1 and out <= p["ig_stop"]) or (s == -1 and out >= p["ig_stop"]):
                if self.real(p): p["hit"] = True; return
                self.book(p["ig_stop"], "trail (dry)" if p["armed"] else "stop (dry)"); return
            if (mid - p["best"]) * s > 0: p["best"] = mid
            if not p["armed"] and s * (p["best"] - p["px"]) >= ACT: p["armed"] = True; log(f"trail ARMED at {p['best']:.1f} (+{s * (p['best'] - p['px']):.1f})")
            if p["armed"]:
                new = p["best"] - s * OFF
                if (new - p["want"]) * s > 0: p["want"] = new
                if not self.real(p): p["ig_stop"] = p["want"]
                elif (p["want"] - p["ig_stop"]) * s >= 1.0 and ((s == 1 and out <= p["want"]) or (s == -1 and out >= p["want"])): p["force_close"] = True   # review 3
        except Exception: log("tick error:", traceback.format_exc())
        finally: self.lock.release()

    def dry_bar(self, p):
        """Dry/replay without ticks: the bar's adverse extreme first, then the favourable one."""
        bar = self.bars().iloc[-1]; s = p["side"]; adv = float(bar.low) if s == 1 else float(bar.high); fav = float(bar.high) if s == 1 else float(bar.low)
        if (s == 1 and adv <= p["ig_stop"]) or (s == -1 and adv >= p["ig_stop"]): self.book(p["ig_stop"], "trail (dry)" if p["armed"] else "stop (dry)"); return
        if (fav - p["best"]) * s > 0: p["best"] = fav
        if s * (p["best"] - p["px"]) >= ACT:
            p["armed"] = True; p["want"] = max(p["want"], p["best"] - OFF) if s == 1 else min(p["want"], p["best"] + OFF); p["ig_stop"] = p["want"]

    def sync(self):
        p = self.st.get("pos")
        if not self.real(p) or self.dry: return
        try: ids = set(self.open_ids())
        except Exception as ex: log("sync:", ex); return
        if p["deal_id"] in ids: p["miss"] = 0; p.pop("hit", None); return                # still open (a touch on our quote that IG did not fill): carry on
        p["miss"] = p.get("miss", 0) + 1
        if p["miss"] < 2 and not p.get("hit"): return                                 # one empty read is not proof (review 12)
        px = self.exit_level(p)
        if np.isfinite(px): self.book(px, "IG trail stop" if p["armed"] else "IG stop")
        else:
            self.st["pending"] = dict(p, tries=0, how="IG trail stop" if p["armed"] else "IG stop"); self.st["pos"] = None
            self.st["last_exit"] = (self.last_bar or pd.Timestamp(utcnow())).isoformat(); self.save(); log("position closed at IG; exit price not posted yet - will retry")

    def exit_level(self, p):
        """IG's closing transaction for OUR position: same open level (to 0.5) and size; if several, the close nearest the stop IG was holding (review 5)."""
        try:
            now = utcnow(); tx = self.ig.fetch_transaction_history(trans_type="ALL", from_date=(now - dt.timedelta(hours=30)).strftime("%Y-%m-%dT%H:%M:%S"), to_date=now.strftime("%Y-%m-%dT%H:%M:%S"), page_size=100)
            rows = [t for t in (tx.get("transactions", tx) if isinstance(tx, dict) else tx) if str(t.get("transactionType", "")).upper() == "DEAL"]; c = []
            for t in rows:
                try: ol, cl, sz = float(t.get("openLevel")), float(t.get("closeLevel")), abs(float(str(t.get("size")).replace("+", "")))
                except Exception: continue
                if abs(ol - p["px"]) <= 0.5 and abs(sz - p["sz"]) < 1e-9: c.append(cl)
            if c: return min(c, key=lambda x: abs(x - p["ig_stop"]))
        except Exception as ex: log("exit level:", ex)
        return np.nan

    def settle_pending(self):
        q = self.st["pending"]; px = self.exit_level(q); q["tries"] = q.get("tries", 0) + 1
        if np.isfinite(px) or q["tries"] >= 6:
            self.st["pending"] = None; self.st["pos"] = q; how = q.pop("how", "IG stop"); q.pop("tries", None); self.book(px, how + ("" if np.isfinite(px) else " (exit price never posted)"))
        else: self.save()

    def close(self, how):
        p = self.st.get("pos")
        if not p or p.get("unconfirmed"): return
        if not self.real(p): self.book(float(self.bars().close.iloc[-1]), how); return
        if self.dry: return
        try:
            r = self.ig.close_open_position(deal_id=p["deal_id"], direction="SELL" if p["side"] == 1 else "BUY", epic=None, expiry=None, level=None, order_type="MARKET", quote_id=None, size=p["sz"])
        except Exception as ex: log("close raised:", str(ex)[:160]); p.pop("force_close", None); p["hit"] = True; return
        if not (isinstance(r, dict) and r.get("dealStatus") == "ACCEPTED" and r.get("level") is not None):
            log("close NOT accepted - position kept on the book:", (r or {}).get("reason") if isinstance(r, dict) else r); p.pop("force_close", None); p["hit"] = True; return   # review 2
        self.book(float(r["level"]), how)

    def book(self, px, how):
        p = self.st["pos"]; self.st["pos"] = None; self.st["last_exit"] = (self.last_bar or pd.Timestamp(utcnow())).isoformat()
        pts = p["side"] * (px - p["px"]) if np.isfinite(px) else np.nan; gbp = pts * p["sz"] if np.isfinite(pts) else np.nan
        hdr = not os.path.exists(TRADES)
        with open(TRADES, "a", newline="") as f:
            w = csv.writer(f)
            if hdr: w.writerow(["opened", "closed_seen", "side", "signal_bar", "signal_close", "entry", "entry_slip", "spread", "atr", "best_excursion", "armed", "wanted_stop", "ig_stop", "exit", "exit_vs_ig_stop",
                                "stop_update_fails", "spanned_job", "size", "pts", "gbp", "how"])
            w.writerow([p["t"], utcnow().isoformat(timespec="seconds"), p["side"], p["sig_ts"], f"{p['sig_close']:.1f}", p["px"], f"{p['side'] * (p['px'] - p['sig_close']):+.1f}", f"{p['spread']:.2f}", f"{p['atr']:.1f}",
                        f"{p['side'] * (p['best'] - p['px']):+.1f}", int(p["armed"]), f"{p['want']:.1f}", f"{p['ig_stop']:.1f}", px, f"{p['side'] * (px - p['ig_stop']):+.1f}" if np.isfinite(px) else "",
                        p.get("fails", 0), int(p.get("job") != self.job), p["sz"], f"{pts:.1f}", f"{gbp:.2f}", how])
        if self.beq and np.isfinite(gbp): self.beq.add(gbp, "coil")
        log(f"CLOSED ({how}) {pts:+.1f} pts, {gbp:+.2f} {self.ccy}; best {p['side'] * (p['best'] - p['px']):+.1f}, armed {p['armed']}"); self.save()

    def end_of_job(self):
        self.stop_evt.set()
        with self.lock:
            if self.st.get("pos"): log("job ending - position kept (the stop sits on IG; the next job carries on)")
            self.save()

    def save(self): json.dump(self.st, open(STATE, "w"), indent=1)
