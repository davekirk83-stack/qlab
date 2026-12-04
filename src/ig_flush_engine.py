"""
FLUSH-BID BOOK on IG US Tech 100 - DEMO ONLY (docs 325, 329, 331, 341; DK 4 Dec: narrow fails stay in testing; ideas that made money go to demo).
Where it comes from: the profitable Hyperliquid "bid builders" (doc 325) buy large flushes in clips with resting bids below and sell in stages.
Test (src/research/flush_bid_lots.py, Dukascopy 1-min 2020-Nov 2026, whole-lot form, payrolls sit-out, funding every calendar night):
US Tech 100 380 positions, 81% won, +9.5 bp of the full four-clip size each, +3,614 bp in total, 6 of 7 years up (2026 down). S&P 500 and Wall Street
about zero. NOT proven: doc 329's checker put the evidence at t 1.8-1.9 without the sit-out and showed most of it overlaps the daily dip effect.
This engine measures what the test cannot: real IG fills on the market entry, the resting bids, the targets and the stop.

Rule (R = median daily range, high/low - 1, of the last 20 complete days):
  signal on a completed 5-min bar, Monday-Friday, not 21:00-23:59 UTC: price down R or more against 24 hours earlier AND the close in the bottom
    seventh of the last 24 hours' range; no open flush position; not a US payrolls day (first Friday) or the two trading days before it (New York date).
  entry: one lot at market; three resting LIMIT bids of one lot each 0.10 / 0.20 / 0.30 R below the entry, cancelled after 2 hours.
  exits: lots sold whole at IG limit levels +0.25 R, +0.45 R, +0.65 R above the AVERAGE entry (a fourth lot goes with the third target);
    stop for every lot 1.5 R below the average entry; everything left is closed at market from 15:55 New York on the 2nd trading day after entry.
  one lot = IG's minimum stake. Levels are reset whenever a bid fills (the average moves).
Differences from the test, to be read with the results: decisions on 5-min bars (test: 1-min); the 24 h window is built from IG hourly bars plus the
live 5-min bars; R comes from IG daily bars. Logs: <OUT>/flush_trades.csv (one row per position), <OUT>/flush_fills.csv (every fill against its
intended level). State: <OUT>/flush_state.json.
"""
import os, json, csv, datetime as dt, traceback
import numpy as np, pandas as pd
from ig_mode import OUT, LIVE

STATE = f"{OUT}/flush_state.json"; TRADES = f"{OUT}/flush_trades.csv"; FILLS = f"{OUT}/flush_fills.csv"
TZ = "America/New_York"; BIDS = (0.10, 0.20, 0.30); TGTS = (0.25, 0.45, 0.65); STOP_R = 1.5; BID_MIN = 120


def utcnow(): return dt.datetime.now(dt.timezone.utc)
def log(*a): print(utcnow().strftime("%H:%M:%S"), "[flush]", *a, flush=True)
_BD = pd.bdate_range("2025-01-01", "2030-12-31"); _POS = {x.date(): i for i, x in enumerate(_BD)}; _NFP = {x.date() for x in _BD if x.dayofweek == 4 and x.day <= 7}
def near_payrolls(d):
    i = _POS.get(d); return i is not None and any(_BD[j].date() in _NFP for j in range(i, min(i + 3, len(_BD))))


def r_from_hourly(h, now):
    """R as the test defines it: the median, over the last 20 samples, of the 24-hour range (high / low - 1) measured at 21:00 UTC each day.
    h: hourly bars indexed by CLOSE time. Only samples before `now`, each needing at least 10 hours of bars."""
    out = []
    for t in pd.date_range(now.normalize() - pd.Timedelta(days=40), now, freq="D") + pd.Timedelta(hours=21):
        if t >= now: continue
        w = h[(h.index > t - pd.Timedelta(hours=24)) & (h.index <= t)]
        if len(w) >= 10: out.append(float(w.high.max() / w.low.min() - 1))
    return float(np.median(out[-20:])) if len(out) >= 15 else np.nan


class FlushEngine:
    def __init__(self, ig, ccy, dry, range_engine, book, notional_fn, daily_fn, hourly_fn, name="NQ"):
        if LIVE: raise SystemExit("flush engine: DEMO ONLY (docs 329/331/341; the promotion rule applies)")
        self.ig, self.ccy, self.dry, self.eng, self.beq, self.notional_fn, self.name = ig, ccy, dry, range_engine, book, notional_fn, name
        self.st = json.load(open(STATE)) if os.path.exists(STATE) else {}; self.st.setdefault("pos", None)
        self.ok = name in range_engine.mkt and name not in range_engine.disabled; self.R = np.nan; self.win = pd.DataFrame(columns=["high", "low", "close", "mins"], index=pd.DatetimeIndex([], tz="UTC"), dtype=float)
        if not self.ok: log("idle (no bars)"); return
        try:
            h = hourly_fn(); h.index = pd.DatetimeIndex(h.index).tz_localize("UTC") if pd.DatetimeIndex(h.index).tz is None else pd.DatetimeIndex(h.index)
            h = h[~h.index.duplicated(keep="last")].sort_index(); h.index = h.index + pd.Timedelta(hours=1)   # the window is indexed by each bar's CLOSE time
            self.R = r_from_hourly(h, pd.Timestamp(utcnow()))             # as the test: 24 h ranges sampled at 21:00 UTC (4 Dec review: plain daily bars gave a different R)
            self.win = h[["high", "low", "close"]].astype(float).tail(130).assign(mins=60.0)
        except Exception: log("history failed (no entries this job):", traceback.format_exc()); self.R = np.nan
        log("on" if np.isfinite(self.R) else "idle (no history)", name, f"- R {self.R * 100:.2f}%, {len(self.win)} hourly bars for the 24 h window" + (" | position carried in" if self.st.get("pos") else ""))

    # ------------------------------------------------------------------ bars
    def on_bar5(self, epic, c):
        if self.eng.epic2name.get(epic) != self.name or not (self.ok or self.st.get("pos")): return   # a carried position is managed even if entries are off
        try:
            ts = pd.Timestamp(c["ts"]); ts = ts.tz_localize("UTC") if ts.tzinfo is None else ts
            now = ts + pd.Timedelta(minutes=5); prev = self.win[self.win.index > now - pd.Timedelta(hours=125)]   # 5 days, so Monday still has Friday's close as its 24 h reference
            if self.st.get("pos"): self.manage(ts, c)
            elif np.isfinite(self.R): self.signal(ts, c, prev[prev.index <= ts])
            self.win = pd.concat([prev, pd.DataFrame([dict(high=float(c["high"]), low=float(c["low"]), close=float(c["close"]))], index=[now]).assign(mins=5.0)]); self.save()
        except Exception: log("step error:", traceback.format_exc())

    def signal(self, ts, c, prev):
        if ts.weekday() >= 5 or ts.hour in (21, 22, 23): return
        now = ts + pd.Timedelta(minutes=5); w = prev[prev.index > now - pd.Timedelta(hours=24)]; old = prev[prev.index <= now - pd.Timedelta(hours=24)]   # bars closed before this one
        if w.mins.sum() < 600 or not len(old): return                # as the test: at least 600 minutes of bars in the last 24 hours
        hi, lo, ref, cl = float(w.high.max()), float(w.low.min()), float(old.close.iloc[-1]), float(c["close"])
        if not (cl / ref - 1 <= -self.R and cl <= lo + (hi - lo) / 7): return
        nyd = (ts + pd.Timedelta(minutes=5)).tz_convert(TZ).date()
        why = "taken"
        if near_payrolls(nyd): why = "skipped: payrolls day or the two days before"
        elif self.beq and not self.beq.day_ok(): why = "skipped: book day stop"
        log(f"SIGNAL: {cl:.1f} is {(cl / ref - 1) * 100:+.2f}% on 24 h (R {self.R * 100:.2f}%), 24 h range {lo:.1f}-{hi:.1f} -> {why}")
        if why == "taken": self.open(ts, cl)

    # ------------------------------------------------------------------ orders
    def _levels(self, p):
        """(stop, [target per open lot]) from the average entry of everything bought so far."""
        cost = sum(l["px"] * l["sz"] for l in p["lots"]) + sum(x["entry"] * x["sz"] for x in p["sold"]); tot = sum(l["sz"] for l in p["lots"]) + sum(x["sz"] for x in p["sold"])
        avg = cost / tot; n_out = len(p["sold"]); r = p["R"]
        return avg, avg * (1 - STOP_R * r), [avg * (1 + TGTS[min(n_out + k, 2)] * r) for k in range(len(p["lots"]))]

    def _set(self, p):
        avg, stop, tg = self._levels(p); p["avg"], p["stop"] = avg, stop
        for l, t in zip(p["lots"], tg):
            if abs(l.get("tgt", 0) - t) < 0.3 and abs(l.get("stop", 0) - stop) < 0.3: continue
            if self.dry or str(l["deal_id"]).startswith("dry"): l["tgt"], l["stop"] = t, stop; continue
            try:
                r_ = self.ig.update_open_position(limit_level=round(t, 1), stop_level=round(stop, 1), deal_id=l["deal_id"])
                if (r_ or {}).get("dealStatus", "ACCEPTED") == "ACCEPTED": l["tgt"], l["stop"] = t, stop
                else: l.setdefault("tgt", t); l.setdefault("stop", stop); log("update levels rejected (retried next bar):", (r_ or {}).get("reason"))
            except Exception as ex: l.setdefault("tgt", t); l.setdefault("stop", stop); log("update levels (retried next bar):", ex)

    def open(self, ts, close):
        mk = self.eng.mkt[self.name]; lot = mk["min"]; r = self.R
        n = 4
        if self.beq:
            room = self.beq.cap(4 * lot, close, self.notional_fn() if self.notional_fn else 0.0, lot, floor=0.0); n = int(round(room / lot + 1e-9))
        if n < 1: log("skipped, 5x exposure cap"); return
        if self.dry: px = close; deal = "dry-0"
        else:
            res = self.ig.create_open_position(currency_code=self.ccy, direction="BUY", epic=mk["epic"], expiry=mk["expiry"], force_open=True, guaranteed_stop=False, level=None,
                                               limit_distance=None, limit_level=round(close * (1 + TGTS[0] * r), 1), order_type="MARKET", quote_id=None, size=lot,
                                               stop_distance=None, stop_level=round(close * (1 - STOP_R * r), 1), trailing_stop=False, trailing_stop_increment=None)
            if res.get("dealStatus") != "ACCEPTED": log("order rejected:", res.get("reason")); return
            px = float(res["level"]); deal = res["dealId"]
        p = dict(t0=utcnow().isoformat(timespec="seconds") if not self.dry else ts.isoformat(), sig_ts=ts.isoformat(), sig_close=close, e0=px, R=r, lot=lot,
                 lots=[dict(deal_id=deal, px=px, sz=lot, k=0)], bids=[], sold=[], day0=str((ts + pd.Timedelta(minutes=5)).tz_convert(TZ).date()))
        self.st["pos"] = p; self.save(); self.fill_log(ts, "entry", close, px, lot)          # saved before the bids, so a fault below cannot lead to a second entry
        for k, b in enumerate(BIDS[:n - 1], 1):
            lvl = round(px * (1 - b * r), 1)
            if self.dry: p["bids"].append(dict(deal_id=f"dry-b{k}", ref=None, level=lvl, k=k)); continue
            try:
                o = self.ig.create_working_order(currency_code=self.ccy, direction="BUY", epic=mk["epic"], expiry=mk["expiry"], guaranteed_stop=False, level=lvl, size=lot,
                                                 time_in_force="GOOD_TILL_CANCELLED", order_type="LIMIT", stop_level=round(px * (1 - (STOP_R + 0.15) * r), 1), force_open=True)
                if o.get("dealStatus") == "ACCEPTED": p["bids"].append(dict(deal_id=o.get("dealId"), ref=o.get("dealReference"), level=lvl, k=k))
                else: log(f"bid {k} rejected:", o.get("reason"))
            except Exception as ex: log(f"bid {k}:", ex)
        self.st["pos"] = p; self._set(p)
        log(f"OPEN {lot}/pt at {px} (signal close {close}, slip {px - close:+.1f}); bids {[b['level'] for b in p['bids']]}; stop {p['stop']:.1f}; first target {p['lots'][0]['tgt']:.1f}"); self.save()

    def cancel_bids(self, p, why):
        n0 = len(p["bids"])
        for b in list(p["bids"]):
            if not self.dry and not str(b["deal_id"]).startswith("dry"):
                try: self.ig.delete_working_order(b["deal_id"])
                except Exception as ex: log(f"cancel bid {b.get('k')} failed - kept in the state so the next bar resolves it (it may have filled):", ex); continue
            p["bids"].remove(b)
        if n0: log(f"{n0 - len(p['bids'])} unfilled bid(s) cancelled ({why})" + (f"; {len(p['bids'])} could not be cancelled" if p["bids"] else ""))

    # ------------------------------------------------------------------ management
    def manage(self, ts, c):
        p = self.st["pos"]; hi, lo = float(c["high"]), float(c["low"]); changed = False
        if self.dry:
            if p["lots"] and lo <= p["stop"]:                                              # dry/replay: stop first (worst case), then bids, then targets
                for l in list(p["lots"]): self._sold(p, l, p["stop"], "stop", ts)
                self.cancel_bids(p, "stopped")
            else:
                for b in list(p["bids"]):
                    if lo <= b["level"]: p["lots"].append(dict(deal_id=f"dry-{b['k']}", px=b["level"], sz=p["lot"], k=b["k"])); p["bids"].remove(b); self.fill_log(ts, f"bid {b['k']}", b["level"], b["level"], p["lot"]); changed = True
                if changed: self._set(p)
                else:
                    for l in list(p["lots"]):
                        if hi >= l["tgt"]: self._sold(p, l, l["tgt"], "target", ts); changed = True
                    if changed and p["lots"]: self._set(p)
        else:
            try:                                                                             # working orders FIRST: a bid that fills between the two calls is then still seen as a position
                wo = {x["workingOrderData"]["dealId"] for x in self.ig.fetch_working_orders().get("workingOrders", [])}
                opn = {x["position"]["dealId"]: x["position"] for x in self.ig.fetch_open_positions()["positions"]}
            except Exception as ex: log("sync:", ex); return
            byref = {v.get("dealReference"): v for v in opn.values()}
            for b in list(p["bids"]):
                if b["deal_id"] in wo: continue
                q = byref.get(b.get("ref"))
                if not q and b.get("miss", 0) < 1: b["miss"] = b.get("miss", 0) + 1; continue      # not resting and not yet a position: look again next bar before dropping it
                p["bids"].remove(b)
                if q: p["lots"].append(dict(deal_id=q["dealId"], px=float(q["level"]), sz=float(q["size"]), k=b["k"])); self.fill_log(ts, f"bid {b['k']}", b["level"], float(q["level"]), float(q["size"])); log(f"bid {b['k']} FILLED at {q['level']} (wanted {b['level']})"); changed = True
                else: log(f"bid {b['k']} gone without a position (expired or rejected)")
            gone = [l for l in p["lots"] if l["deal_id"] not in opn]
            if gone:
                lv = self.eng.exit_levels(self.name, [dict(deal_id=l["deal_id"], px=l["px"], sz=l["sz"]) for l in gone])
                for l in gone:
                    px = lv.get(l["deal_id"], np.nan)
                    if not np.isfinite(px): px = l["tgt"] if hi >= l["tgt"] else l["stop"]
                    self._sold(p, l, px, "target" if px > l["px"] and abs(px - l["tgt"]) <= abs(px - l["stop"]) else "stop", ts)
                changed = True
            if p["lots"]: self._set(p)                                                       # every bar: also retries any level update IG refused
        if not p["lots"] and p["bids"]: self.cancel_bids(p, "flat")                          # all lots out: the position is over (as the test)
        if p["bids"] and ts >= pd.Timestamp(p["sig_ts"]) + pd.Timedelta(minutes=BID_MIN): self.cancel_bids(p, "2 hours up")
        if p["lots"]:
            ny = (ts + pd.Timedelta(minutes=5)).tz_convert(TZ); d0 = pd.Timestamp(p["day0"]).date(); nd = _POS.get(ny.date(), 0) - _POS.get(d0, 0) if ny.date() in _POS and d0 in _POS else int(np.busday_count(d0, ny.date()))
            if nd > 2 or (nd >= 2 and ny.weekday() < 5 and ny.hour * 60 + ny.minute >= 955): self.close_all(p, "time (2nd trading day)", ts, float(c["close"]))
        if not p["lots"] and not p["bids"]: self.book(p)
        self.save()

    def _sold(self, p, l, px, how, ts):
        p["lots"].remove(l); p["sold"].append(dict(entry=l["px"], sz=l["sz"], exit=float(px), how=how, k=l["k"], t=ts.isoformat()))
        self.fill_log(ts, how, l["tgt"] if how == "target" else (l["stop"] if how == "stop" else px), float(px), l["sz"])
        log(f"lot {l['k']} OUT ({how}) {l['px']} -> {float(px):.1f} = {float(px) - l['px']:+.1f} pts")
        if how == "stop": self.cancel_bids(p, "stopped")

    def close_all(self, p, how, ts, last):
        self.cancel_bids(p, how)
        for l in list(p["lots"]):
            px = last
            if not self.dry and not str(l["deal_id"]).startswith("dry"):
                try:
                    r = self.ig.close_open_position(deal_id=l["deal_id"], direction="SELL", epic=None, expiry=None, level=None, order_type="MARKET", quote_id=None, size=l["sz"])
                    px = float(r.get("level") or last)
                except Exception as ex: log("close:", ex); continue
            self._sold(p, l, px, how, ts)

    def fill_log(self, ts, what, wanted, got, size):
        new = not os.path.exists(FILLS)
        with open(FILLS, "a") as f:
            if new: f.write("bar,what,wanted,got,slip_pts,size,logged\n")
            f.write(f"{ts.isoformat()},{what},{wanted:.1f},{got:.1f},{got - wanted:+.1f},{size},{utcnow().isoformat(timespec='seconds')}\n")

    def book(self, p):
        self.st["pos"] = None
        if not p["sold"]: self.save(); return
        pts = sum((x["exit"] - x["entry"]) * x["sz"] for x in p["sold"]); gbp = pts; n = len(p["sold"]); full = 4 * p["lot"] * p["e0"]
        hdr = not os.path.exists(TRADES)
        with open(TRADES, "a", newline="") as f:
            w = csv.writer(f)
            if hdr: w.writerow(["opened", "closed", "signal_close", "entry", "entry_slip", "R_pct", "lots", "avg_entry", "exits", "gbp", "bp_of_full_size", "hows"])
            w.writerow([p["t0"], p["sold"][-1]["t"], f"{p['sig_close']:.1f}", p["e0"], f"{p['e0'] - p['sig_close']:+.1f}", f"{p['R'] * 100:.2f}", n, f"{p.get('avg', p['e0']):.1f}",
                        "/".join(f"{x['exit']:.1f}" for x in p["sold"]), f"{gbp:.2f}", f"{gbp / full * 1e4:.1f}", "/".join(x["how"] for x in p["sold"])])
        if self.beq and np.isfinite(gbp) and not self.dry: self.beq.add(gbp, "flush")
        log(f"CLOSED: {n} lot(s), {gbp:+.2f} {self.ccy} ({gbp / full * 1e4:+.1f} bp of the full size)"); self.save()

    def end_of_job(self):
        p = self.st.get("pos")
        if p and p.get("bids"): self.cancel_bids(p, "job ending: bids only rest while a job is running")
        if p and not p["lots"] and not p["bids"]: self.book(p)
        if self.st.get("pos"): log("job ending - position kept (stops and targets sit on IG; managed again by the next job)")
        self.save()

    def save(self):
        s = dict(self.st); json.dump(s, open(STATE, "w"), indent=1, default=str)
