"""
PRE-FED-MEETING DRIFT on IG US Tech 100 (docs 566a, 566c; register 025). DEMO ONLY until DK promotes it.
Source rule (Lucca and Moench, "The Pre-FOMC Announcement Drift"): hold from 2 pm New York the day before a scheduled decision to just before the 2 pm announcement.
Re-audit 2 Jan 2027, QQQ 2016-26, 14:00 the session before -> 13:55 decision day: +25.6bp a meeting (86 meetings, t 2.6; halves +20.1 / +30.2; 2024-26 +13.6).

Rule here: BUY on the 5-minute bar ending 14:00 New York on the NYSE session before a decision day listed in runs/fomc_dates.txt (late start allowed up to the bar
ending 15:00 if the runner was down at 14:00). SELL on the bar ending 13:55 New York on the decision day (or the first bar seen after that). One position, long only;
seven decision days in 2027 (Fed release of 12 Nov 2026; the 26-27 Oct meeting has no decision). Size: 100% of book equity in notional (minimum stake at a small pot), inside the 5x exposure cap. A disaster stop 3% away sits on IG.
Live: only once "prefomc" is in config/live_pot.json intraday engines and not paused. State: <OUT>/prefomc_state.json.
Checker 566 amendments (2 Jan 2027): (A) the EXIT no longer waits on the range engine's per-session "disabled" flag; (B) a close order IG does not accept keeps the
position and is tried again on the next bar; (C) an order call that fails or is unclear is resolved against IG, and if it cannot be, no second order is sent for that meeting.
"""
import os, json, csv, time, datetime as dt, traceback
import numpy as np, pandas as pd
from ig_mode import OUT, LIVE

STATE = f"{OUT}/prefomc_state.json"; TRADES = f"{OUT}/prefomc_trades.csv"
TZ = "America/New_York"; DISASTER = 0.03; RESOLVE_WAIT = 2.0


def utcnow(): return dt.datetime.now(dt.timezone.utc)
def log(*a): print(utcnow().strftime("%H:%M:%S"), "[prefomc]", *a, flush=True)


def session_info(day):
    """(close minute NY or None if not a session, next session date)."""
    import exchange_calendars as xc
    c = xc.get_calendar("XNYS"); d = pd.Timestamp(day)
    if not c.is_session(d): return None, None
    t = c.schedule.loc[d, "close"].tz_convert(TZ)
    return t.hour * 60 + t.minute, c.next_session(d).date()


def fomc_days(path="runs/fomc_dates.txt"):
    out = set()
    for ln in open(path):
        t = ln.split("#")[0].strip()
        if len(t) == 10 and t[4] == "-" and t[7] == "-": out.add(t)
    return out


class PreFomcEngine:
    def __init__(self, ig, ccy, dry, range_engine, book, notional_fn, name="NQ"):
        if LIVE:
            import live_limits as L
            if "prefomc" not in [e.lower() for e in L.engines("intraday")]: raise SystemExit("pre-Fed engine: not in the live intraday engines (config/live_pot.json)")
            pz, why = L.paused("prefomc")
            if pz: raise SystemExit(f"pre-Fed engine paused on live: {why}")
        self.ig, self.ccy, self.dry, self.eng, self.beq, self.notional_fn, self.name = ig, ccy, dry, range_engine, book, notional_fn, name
        self.st = json.load(open(STATE)) if os.path.exists(STATE) else {}
        self.st.setdefault("pos", None)
        self.ok = name in range_engine.mkt and name not in range_engine.disabled
        self.days = fomc_days(); nxt = sorted(d for d in self.days if d >= str(utcnow().date()))
        log("on" if self.ok else "idle (no bars)", name, "- buy 14:00 NY the session before a Fed decision, sell 13:55 NY on the day; next decision day:", nxt[0] if nxt else "NONE LISTED")

    def on_bar5(self, epic, c):
        if self.eng.epic2name.get(epic) != self.name: return                               # checker 566 (A): self.ok gates ENTRIES only (below) - an open position must still be closed
        ts = pd.Timestamp(c["ts"]); ts = ts.tz_localize("UTC") if ts.tzinfo is None else ts
        ny = (ts + pd.Timedelta(minutes=5)).tz_convert(TZ); m = ny.hour * 60 + ny.minute; day = ny.date()   # ny = the END of the bar
        if ny.weekday() >= 5: return
        p = self.st.get("pos")
        if p:
            if str(day) > p["exit_day"] or (str(day) == p["exit_day"] and m >= 835): self.close("13:55 on the decision day" if str(day) == p["exit_day"] and m == 835 else "late close after 13:55 on the decision day")
            return
        if not self.ok or not (840 <= m <= 900): return
        cm, nxt = session_info(day)
        if cm is None or cm < 960 or nxt is None: return                                   # not a session, or a half day
        if str(nxt) not in self.days or self.st.get("done") == str(nxt): return             # the next session is not a decision day, or already traded for it
        if self.beq and not self.beq.day_ok(): log("skipped, book day stop"); return
        self.open(float(c["close"]), day, str(nxt), late=(m != 840))

    def open(self, px, day, exit_day, late=False):
        mk = self.eng.mkt[self.name]; eq = self.beq.eq if self.beq else 500.0
        size = max(mk["min"], int(eq / px * 100) / 100)
        if self.beq: size = self.beq.cap(size, px, self.notional_fn() if self.notional_fn else 0.0, mk["min"])
        if size <= 0: log("skipped, 5x exposure cap"); return
        stop = px * (1 - DISASTER)
        if self.dry: self.st["pos"] = dict(deal_id="dry", px=px, sz=size, day=str(day), exit_day=exit_day, t=utcnow().isoformat(timespec="seconds"))
        else:
            # checker 566 (C): the late-start window retries on every bar to 15:00, so an order call that times out AFTER IG filled it must not lead to a second order
            try: before = {x["position"]["dealId"] for x in self.ig.fetch_open_positions()["positions"]}
            except Exception as ex: log("cannot read open positions before the order - no order this bar:", ex); return
            r = None
            try:
                r = self.ig.create_open_position(currency_code=self.ccy, direction="BUY", epic=mk["epic"], expiry=mk["expiry"], force_open=True, guaranteed_stop=False,
                                                 level=None, limit_distance=None, limit_level=None, order_type="MARKET", quote_id=None, size=size, stop_distance=None,
                                                 stop_level=round(stop, 1), trailing_stop=False, trailing_stop_increment=None)
            except Exception as ex: log("order call raised - resolving against IG:", ex)
            if isinstance(r, dict) and r.get("dealStatus") == "REJECTED": log("order rejected:", r.get("reason")); return
            deal = fill = None
            if isinstance(r, dict) and r.get("dealStatus") == "ACCEPTED" and r.get("dealId"): deal = r["dealId"]; fill = float(r.get("level") or px)
            if deal is None:
                for _ in range(3):
                    try:
                        new = [x["position"] for x in self.ig.fetch_open_positions()["positions"] if x["market"]["epic"] == mk["epic"] and x["position"]["dealId"] not in before
                               and x["position"]["direction"] == "BUY" and abs(float(x["position"]["size"]) - size) < 1e-9]
                        if new: deal = new[0]["dealId"]; fill = float(new[0]["level"]); log("order confirmation was unclear; position found at IG and adopted:", deal); break
                    except Exception as ex: log("resolve:", ex)
                    time.sleep(RESOLVE_WAIT)
            if deal is None:
                self.st["done"] = exit_day; self.save()
                log(f"ORDER UNCONFIRMED and no new position found at IG - no further entry for the {exit_day} decision (if a position appears it carries its IG stop; close it by hand)"); return
            self.st["pos"] = dict(deal_id=deal, px=fill, sz=size, day=str(day), exit_day=exit_day, t=utcnow().isoformat(timespec="seconds"))
        self.st["done"] = exit_day
        log(f"OPEN BUY {size}/pt at ~{self.st['pos']['px']} for the {exit_day} decision{' (late start)' if late else ''}, disaster stop {stop:.1f}"); self.save()

    def close(self, how):
        p = self.st.get("pos"); px = np.nan
        if not p: return
        if self.dry or p["deal_id"] == "dry":
            try: px = float(self.eng.bars5[self.name].close.iloc[-1])
            except Exception: pass
        else:
            try:
                ids = {x["position"]["dealId"] for x in self.ig.fetch_open_positions()["positions"]}
                if p["deal_id"] not in ids:
                    lv = self.eng.exit_levels(self.name, [dict(deal_id=p["deal_id"], px=p["px"], sz=p["sz"])]); px = lv.get(p["deal_id"], np.nan); how = "IG disaster stop"
                else:
                    r = self.ig.close_open_position(deal_id=p["deal_id"], direction="SELL", epic=None, expiry=None, level=None, order_type="MARKET", quote_id=None, size=p["sz"])
                    if r.get("dealStatus") != "ACCEPTED": log("close not accepted by IG - position kept, trying again on the next bar:", r.get("reason")); return   # checker 566 (B)
                    px = float(r.get("level") or np.nan)
            except Exception as ex: log("close:", ex); return
        self.st["pos"] = None; pts = px - p["px"] if np.isfinite(px) else np.nan; gbp = pts * p["sz"] if np.isfinite(pts) else np.nan
        hdr = not os.path.exists(TRADES)
        with open(TRADES, "a", newline="") as f:
            w = csv.writer(f)
            if hdr: w.writerow(["opened", "closed", "entry", "exit", "size", "pts", "gbp", "how"])
            w.writerow([p["t"], utcnow().isoformat(timespec="seconds"), p["px"], px, p["sz"], f"{pts:.1f}", f"{gbp:.2f}", how])
        if self.beq and np.isfinite(gbp): self.beq.add(gbp, "prefomc")
        log(f"CLOSED ({how}) {pts:+.1f} pts, {gbp:+.2f} {self.ccy}"); self.save()

    def save(self): json.dump(self.st, open(STATE, "w"), indent=1)
