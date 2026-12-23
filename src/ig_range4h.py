"""Doc 394 part 3 - 4-hour range book on the IG DEMO account (AUD/CAD, NZD/CAD). DEMO ONLY: refuses to run unless IG_MODE=demo. Nothing here can reach live.
DK 20 Dec: "I still want you to create a working range buy/sell for quiet periods one way or another". Why a demo book: the rule (quiet_cross.py) makes money
before costs on the two Canadian-dollar crosses (+5 to +7bp a trade, 2012-26) and, on IG's measured spreads, AUD/CAD is +30% after costs (t 2.1; quiet-state
version +31.5%, t 2.8) and NZD/CAD +14% (t 0.8). Thin and unproven - DK's rule: made money but unproven goes to demo. The demo is here to measure what the
backtest cannot: IG's real fills, its spread at entry and through the 17:00 New York rollover, and whether resting stops get knocked out there.
RULE (as registered, quiet-state version D1F): IG 4-hour bars, mid prices. Bollinger 20, 2 sd. BUY when a bar closes above its lower band and the bar before
closed below its lower band; SELL SHORT on the mirror; only when ADX14 < 25. Enter at market 15+ minutes into the next bar (skipped if more than 90 minutes
late). Stop 3 x ATR14 from entry, resting at IG. Target = the 20-bar average of completed bars, as a resting limit moved at each new bar. Out after 30 bars.
One position per pair. Size = IG's minimum for the market. Signals of the unfiltered rule (D1) are logged, not traded.
BARS: IG's own 4-hour history - 60 bars once to start, then 3 bars at each new bar (a few points a day against the weekly allowance); kept in state.json.
Every pass (5 minutes; 1 minute from 21:40 to 23:20 UTC) also logs IG's bid and offer, so this is the rollover spread record too.
Files in runs/ig_range4h/: state.json, log.txt, quotes_<date>.csv, trades.csv."""
import os, sys, csv, json, time, datetime as dt
import numpy as np, pandas as pd
assert os.environ.get("IG_MODE") == "demo", "demo only"
OUT = "runs/ig_range4h"; os.makedirs(OUT, exist_ok=True)
PAIRS = {"AUDCAD": "CS.D.AUDCAD.TODAY.IP", "NZDCAD": "CS.D.NZDCAD.TODAY.IP"}
DRY = os.environ.get("RANGE_DRY", "1") != "0"
UTC = dt.timezone.utc
def now(): return dt.datetime.now(UTC)
def log(*a):
    s = now().strftime("%Y-%m-%d %H:%M:%S") + " " + " ".join(str(x) for x in a); print(s, flush=True); open(f"{OUT}/log.txt", "a").write(s + "\n")
def connect():
    from trading_ig import IGService
    u, p, key = (os.environ[x].strip() for x in ("IG_USERNAME", "IG_PASSWORD", "IG_API_KEY")); ig = IGService(u, p, key, acc_type="demo", return_dataframe=False)
    for i in range(4):
        try: ig.create_session(); break
        except Exception as e:
            if "Exceeded" not in type(e).__name__ or i == 3: raise
            time.sleep(90 * (i + 1))
    sb = [a for a in ig.fetch_accounts()["accounts"] if a["accountType"] == "SPREADBET"]
    if sb:
        try: ig.switch_account(sb[0]["accountId"], True)
        except Exception: pass
    return ig
def load_state():
    fn = f"{OUT}/state.json"; return json.load(open(fn)) if os.path.exists(fn) else {}
def save_state(s): json.dump(s, open(f"{OUT}/state.json", "w"), indent=1)
def fetch_bars(ig, epic, n):
    from ig_hist import fetch_prices
    rows = []
    for x in fetch_prices(ig, epic, "4h", n):
        t = x.get("snapshotTimeUTC") or x.get("snapshotTime")
        try:
            m = {k: (float(x[k + "Price"]["bid"]) + float(x[k + "Price"]["ask"])) / 2 for k in ("open", "high", "low", "close")}
        except Exception: continue
        rows.append({"t": str(pd.Timestamp(t).tz_localize(None))[:19], **m})
    return rows
def indicators(bars):
    d = pd.DataFrame(bars); c, h, l = d.close.values, d.high.values, d.low.values
    ma = pd.Series(c).rolling(20).mean().values; sd = pd.Series(c).rolling(20).std(ddof=0).values
    pc = np.r_[c[0], c[:-1]]; tr = np.maximum(h - l, np.maximum(abs(h - pc), abs(l - pc))); e = lambda x: pd.Series(x).ewm(alpha=1 / 14, adjust=False).mean().values
    up = np.r_[0, h[1:] - h[:-1]]; dn = np.r_[0, l[:-1] - l[1:]]; pdm = np.where((up > dn) & (up > 0), up, 0.0); ndm = np.where((dn > up) & (dn > 0), dn, 0.0)
    atr = e(tr); pdi = 100 * e(pdm) / atr; ndi = 100 * e(ndm) / atr; adx = e(100 * abs(pdi - ndi) / np.where(pdi + ndi == 0, 1, pdi + ndi))
    return ma, ma - 2 * sd, ma + 2 * sd, atr, adx
def quote(ig, epic):
    m = ig.fetch_market_by_epic(epic); s = m["snapshot"]; return float(s["bid"]), float(s["offer"]), s.get("marketStatus"), m
def wquote(pair, bid, off, status):
    fn = f"{OUT}/quotes_{now().strftime('%Y-%m-%d')}.csv"; new = not os.path.exists(fn)
    with open(fn, "a", newline="") as f:
        w = csv.writer(f)
        if new: w.writerow(["ts", "pair", "bid", "offer", "spread", "status"])
        w.writerow([now().strftime("%Y-%m-%d %H:%M:%S"), pair, bid, off, round(off - bid, 2), status])
def wtrade(row):
    fn = f"{OUT}/trades.csv"; new = not os.path.exists(fn)
    with open(fn, "a", newline="") as f:
        w = csv.writer(f)
        if new: w.writerow(["ts", "pair", "event", "side", "size", "level", "bid", "offer", "stop", "target", "note"])
        w.writerow(row)
def our_position(ig, epic, deal_id):
    for p in ig.fetch_open_positions()["positions"]:
        if p["market"]["epic"] == epic and (deal_id is None or p["position"]["dealId"] == deal_id): return p
    return None
def step(ig, S, pair, epic):
    st = S.setdefault(pair, {"bars": [], "pos": None, "acted": ""})
    bid, off, status, m = quote(ig, epic); wquote(pair, bid, off, status)
    t = now().replace(tzinfo=None)
    # refresh bars when the newest stored bar's successor should have completed
    last = pd.Timestamp(st["bars"][-1]["t"]) if st["bars"] else None
    if (last is None or t >= last + pd.Timedelta(hours=8, minutes=1) or len(st["bars"]) < 45) and str(t) >= st.get("bars_blocked_until", ""):
        try:
            nb = fetch_bars(ig, epic, 60 if len(st["bars"]) < 45 else 4)
            have = {b["t"]: b for b in st["bars"]}
            for b in nb: have[b["t"]] = b
            bars = [have[k] for k in sorted(have)]
            bars = [b for b in bars if pd.Timestamp(b["t"]) + pd.Timedelta(hours=4) <= t]   # completed bars only
            if bars and (not st["bars"] or bars[-1]["t"] != st["bars"][-1]["t"]): log(pair, "bars", len(bars), "last completed", bars[-1]["t"], "close", round(bars[-1]["close"], 1))
            st["bars"] = bars[-120:]
        except Exception as e:
            log(pair, "bar fetch failed", str(e)[:150])
            if "allowance" in str(e): st["bars_blocked_until"] = str(t + pd.Timedelta(hours=6)); log(pair, "IG's weekly history allowance is used up - no more bar requests for 6 hours (each refused request counts against the rate limit; 23 Dec fix)")
    if len(st["bars"]) < 45: return
    ma, lo, hi, atr, adx = indicators(st["bars"]); i = len(st["bars"]) - 1; c = [b["close"] for b in st["bars"]]; bt = st["bars"][-1]["t"]
    age = (t - (pd.Timestamp(bt) + pd.Timedelta(hours=4))).total_seconds() / 60     # minutes since the last completed bar closed
    pos = st["pos"]
    if pos:
        live = None if pos.get("dry") else our_position(ig, epic, pos["deal_id"])
        if not pos.get("dry") and live is None:
            how = "target" if (pos["side"] == 1 and bid >= pos["tgt"] - 2) or (pos["side"] == -1 and off <= pos["tgt"] + 2) else "stop"
            log(pair, "position closed at IG (", how, "est.) bid", bid, "offer", off, "entry", pos["entry"], "stop", pos["stop"], "target", pos["tgt"]); wtrade([now().strftime("%Y-%m-%d %H:%M:%S"), pair, "closed_at_ig", pos["side"], pos["size"], "", bid, off, pos["stop"], pos["tgt"], how + " (estimated; reconcile with IG history)"]); st["pos"] = None; return
        # Doc 399 follow-up (22 Dec): IG's spread on these pairs goes from 1.5-3.5 to 12-18 points from 16:50 to 18:00 New York (measured 21 Dec). The resting
        # stop is taken off at 16:35 New York and put back at 18:00, so the widened spread cannot trigger it (back-test: AUD/CAD +24.6% -> +28.9%).
        # If price is through the stop when the window ends, the position is closed at market.
        import zoneinfo; _ny = now().astimezone(zoneinfo.ZoneInfo("America/New_York")); _m = _ny.hour * 60 + _ny.minute; in_roll = 16 * 60 + 35 <= _m < 18 * 60
        if not pos.get("dry") and live is not None:
            if in_roll and not pos.get("stop_off"):
                try: r = ig.update_open_position(limit_level=pos["tgt"], stop_level=None, deal_id=pos["deal_id"]); log(pair, "rollover: stop taken off", r.get("dealStatus"), "bid", bid, "offer", off)
                except Exception as e: r = {}; log(pair, "rollover: stop removal failed", str(e)[:150])
                if r.get("dealStatus") == "ACCEPTED":
                    pos["stop_off"] = True
                    try: time.sleep(1); lp = our_position(ig, epic, pos["deal_id"]); log(pair, "rollover: IG now shows stop", (lp or {}).get("position", {}).get("stopLevel"), "limit", (lp or {}).get("position", {}).get("limitLevel"))
                    except Exception as e: log(pair, "rollover: check failed", str(e)[:100])
            elif not in_roll and pos.get("stop_off"):
                through = (pos["side"] == 1 and bid <= pos["stop"]) or (pos["side"] == -1 and off >= pos["stop"])
                if through:
                    r = ig.close_open_position(deal_id=pos["deal_id"], direction="SELL" if pos["side"] == 1 else "BUY", epic=None, expiry=None, level=None, order_type="MARKET", quote_id=None, size=pos["size"]); log(pair, "rollover over: price through the stop - closed at market", r.get("dealStatus"), r.get("level"))
                    if r.get("dealStatus") == "ACCEPTED": wtrade([now().strftime("%Y-%m-%d %H:%M:%S"), pair, "stop_exit_after_rollover", pos["side"], pos["size"], r.get("level"), bid, off, pos["stop"], pos["tgt"], "stop was off 16:35-18:00 NY"]); st["pos"] = None
                    return
                try: r = ig.update_open_position(limit_level=pos["tgt"], stop_level=pos["stop"], deal_id=pos["deal_id"]); log(pair, "rollover over: stop back at", pos["stop"], r.get("dealStatus"), "bid", bid, "offer", off)
                except Exception as e: r = {}; log(pair, "rollover: stop restore failed", str(e)[:150])
                if r.get("dealStatus") == "ACCEPTED": pos["stop_off"] = False
        if pos.get("dry"):
            hit_s = (not in_roll) and ((pos["side"] == 1 and bid <= pos["stop"]) or (pos["side"] == -1 and off >= pos["stop"])); hit_t = (pos["side"] == 1 and bid >= pos["tgt"]) or (pos["side"] == -1 and off <= pos["tgt"])
            if hit_s or hit_t: log(pair, "DRY exit", "stop" if hit_s else "target", "bid", bid, "offer", off); wtrade([now().strftime("%Y-%m-%d %H:%M:%S"), pair, "dry_exit", pos["side"], pos["size"], bid if pos["side"] == 1 else off, bid, off, pos["stop"], pos["tgt"], "stop" if hit_s else "target"]); st["pos"] = None; return
        if pos.get("bar") != bt:                       # a new bar completed: move the target, count the bar, time exit
            pos["bar"] = bt; pos["held"] = pos.get("held", 0) + 1; pos["tgt"] = round(float(ma[i]), 1)
            if pos["held"] >= 30:
                if not pos.get("dry"):
                    r = ig.close_open_position(deal_id=pos["deal_id"], direction="SELL" if pos["side"] == 1 else "BUY", epic=None, expiry=None, level=None, order_type="MARKET", quote_id=None, size=pos["size"]); log(pair, "time exit", r.get("dealStatus"), r.get("level"))
                    if r.get("dealStatus") != "ACCEPTED": return
                    wtrade([now().strftime("%Y-%m-%d %H:%M:%S"), pair, "time_exit", pos["side"], pos["size"], r.get("level"), bid, off, pos["stop"], pos["tgt"], "30 bars"])
                st["pos"] = None; return
            if not pos.get("dry"):
                already = (pos["side"] == 1 and bid >= pos["tgt"]) or (pos["side"] == -1 and off <= pos["tgt"])
                if already:
                    r = ig.close_open_position(deal_id=pos["deal_id"], direction="SELL" if pos["side"] == 1 else "BUY", epic=None, expiry=None, level=None, order_type="MARKET", quote_id=None, size=pos["size"]); log(pair, "target already through - closed at market", r.get("dealStatus"), r.get("level"))
                    if r.get("dealStatus") == "ACCEPTED": wtrade([now().strftime("%Y-%m-%d %H:%M:%S"), pair, "target_exit", pos["side"], pos["size"], r.get("level"), bid, off, pos["stop"], pos["tgt"], "at market"]); st["pos"] = None
                    return
                try: r = ig.update_open_position(limit_level=pos["tgt"], stop_level=(None if pos.get("stop_off") else pos["stop"]), deal_id=pos["deal_id"]); log(pair, "target moved to", pos["tgt"], r.get("dealStatus"), "held", pos["held"])
                except Exception as e: log(pair, "target update failed", str(e)[:150])
        return
    # no position: look for a signal on the last completed bar, once per bar
    if st.get("acted") == bt or not np.isfinite(lo[i - 1]): return
    sig = 1 if (c[i] > lo[i] and c[i - 1] < lo[i - 1]) else -1 if (c[i] < hi[i] and c[i - 1] > hi[i - 1]) else 0
    if not sig:
        st["acted"] = bt; return
    if age < 15: return
    st["acted"] = bt
    if age > 90: log(pair, "signal", sig, "on bar", bt, "but", int(age), "minutes late - skipped"); return
    if adx[i] >= 25: log(pair, "signal", sig, "on bar", bt, "ADX", round(float(adx[i]), 1), ">= 25 - unfiltered rule only, not traded; bid", bid, "offer", off); wtrade([now().strftime("%Y-%m-%d %H:%M:%S"), pair, "d1_signal_not_traded", sig, "", "", bid, off, "", round(float(ma[i]), 1), f"ADX {adx[i]:.1f}"]); return
    if status != "TRADEABLE": log(pair, "signal", sig, "but market", status); return
    rules = m.get("dealingRules", {}); size = float((rules.get("minDealSize") or {}).get("value") or 1.0); mind = float((rules.get("minNormalStopOrLimitDistance") or {}).get("value") or 5.0)
    dist = max(round(3 * float(atr[i]), 1), mind + 1); entry = off if sig == 1 else bid; stop = round(entry - sig * dist, 1); tgt = round(float(ma[i]), 1)
    if (sig == 1 and tgt <= off + mind) or (sig == -1 and tgt >= bid - mind): log(pair, "signal", sig, "but target", tgt, "is inside the minimum distance from", entry, "- skipped"); return
    log(pair, "ENTRY" + (" (DRY)" if DRY else ""), "BUY" if sig == 1 else "SELL", "size", size, "bid", bid, "offer", off, "spread", round(off - bid, 2), "stop", stop, "target", tgt, "ATR", round(float(atr[i]), 1), "ADX", round(float(adx[i]), 1))
    if DRY:
        st["pos"] = {"dry": True, "side": sig, "size": size, "entry": entry, "stop": stop, "tgt": tgt, "bar": bt, "held": 0, "deal_id": None}; wtrade([now().strftime("%Y-%m-%d %H:%M:%S"), pair, "dry_entry", sig, size, entry, bid, off, stop, tgt, ""]); return
    if our_position(ig, epic, None) is not None: log(pair, "a position already exists on this market at IG - not opening another"); return
    cc = [x["code"] for x in m["instrument"]["currencies"]]
    r = ig.create_open_position(currency_code="GBP" if "GBP" in cc else cc[0], direction="BUY" if sig == 1 else "SELL", epic=epic, expiry=m["instrument"]["expiry"], force_open=True, guaranteed_stop=False, level=None,
                                limit_distance=None, limit_level=tgt, order_type="MARKET", quote_id=None, size=size, stop_distance=None, stop_level=stop, trailing_stop=False, trailing_stop_increment=None)
    log(pair, "order", r.get("dealStatus"), r.get("reason"), "level", r.get("level"), "deal", r.get("dealId"))
    if r.get("dealStatus") == "ACCEPTED":
        lv = float(r.get("level") or entry); st["pos"] = {"side": sig, "size": size, "entry": lv, "stop": stop, "tgt": tgt, "bar": bt, "held": 0, "deal_id": r.get("dealId")}
        wtrade([now().strftime("%Y-%m-%d %H:%M:%S"), pair, "entry", sig, size, lv, bid, off, stop, tgt, f"slip {sig * (lv - entry):+.1f} pts vs screen"])
# ---- WAR book (doc 440, DK 22 Dec 2026 18:01 Barbados: "I think we know enough to set that up as a book, rather than miss the boat, no?"). DEMO ONLY, as is this whole file.
# History (doc 439): after 12 surprise war outbreaks / attacks since 1990 Brent rose a further 3.5% on average over the 5 trading days from that day's close
# (7 of 12), then usually faded. RULE: when the war watch (a scheduled news check; it holds no keys and places no orders) publishes a signal file in the
# repo, BUY Brent at market, IG minimum size, resting stop 5% below, RAISED behind the price to 4% under the highest bid seen since entry (DK 18:02
# "For like a 3-5 day long with raising stop loss behind it"; on the 12 events, daily closes: +3.9% a trade v +3.5% with a fixed stop, worst -4.0%),
# sell at market at the first pass after 21:00 UTC on the 5th trading day
# (or on "hold_until" if the watch says barrels are physically off the market). One position. Signal must be under 12 hours old (60 if the market is shut).
WAR_EPIC = "CC.D.LCO.USS.IP"; WAR_URL = "https://raw.githubusercontent.com/davekirk83-stack/qlab/main/runs/research/gold_oil_brief/war_signal.json"
def war_signal():
    import urllib.request
    try:
        with urllib.request.urlopen(urllib.request.Request(WAR_URL + f"?t={int(time.time() // 240)}", headers={"Cache-Control": "no-cache"}), timeout=15) as r: return json.loads(r.read().decode())
    except Exception: return None
def tdays_after(d0, n):
    d = d0
    while n > 0:
        d += dt.timedelta(days=1)
        if d.weekday() < 5: n -= 1
    return d
def war_step(ig, S):
    """Event book (doc 440 war long; doc 441 outbreak short). side +1 = buy Brent, -1 = sell Brent short. Stop 5% against the entry, then moved behind the
    price to 4% from the best price reached (never loosened). Exit at the first pass after 21:00 UTC on the due day: 5 trading days after entry unless the
    signal sets hold_days (outbreak short: 20) or the watch later sets hold_until."""
    st = S.setdefault("WAR", {"pos": None, "done": []}); bid, off, status, m = quote(ig, WAR_EPIC); wquote("BRENT", bid, off, status); t = now(); pos = st["pos"]; ts = t.strftime("%Y-%m-%d %H:%M:%S")
    if pos:
        sg = pos.get("side", 1); px_out = bid if sg == 1 else off          # the price we would close at
        live = None if pos.get("dry") else our_position(ig, WAR_EPIC, pos["deal_id"])
        if not pos.get("dry") and live is None:
            log("WAR position closed at IG (stop, est.) bid", bid, "offer", off, "entry", pos["entry"], "stop", pos["stop"]); wtrade([ts, "BRENT", "war_closed_at_ig", sg, pos["size"], pos["stop"], bid, off, pos["stop"], "", pos["id"]]); st["pos"] = None; return
        if pos.get("dry") and sg * (px_out - pos["stop"]) <= 0: log("WAR DRY stop hit at", px_out); wtrade([ts, "BRENT", "war_dry_stop", sg, pos["size"], px_out, bid, off, pos["stop"], "", pos["id"]]); st["pos"] = None; return
        pos["best"] = max(pos.get("best", pos["entry"]), px_out) if sg == 1 else min(pos.get("best", pos["entry"]), px_out); ns = round(pos["best"] * (1 - sg * 0.04), 1)
        if pos.get("trail", sg == 1) and sg * (ns - pos["stop"]) >= 20:      # (checker 439: the 4% trail is kept for the war LONG only; on the outbreak SHORT it was stopped out a week before the March 2020 collapse, so shorts keep the fixed 5% stop) move the stop behind the price (never loosen it); 20 points = about 0.2%, so IG is not asked on every tick
            if pos.get("dry"): pos["stop"] = ns; log("WAR DRY stop moved to", ns, "best", pos["best"])
            else:
                try: r = ig.update_open_position(limit_level=None, stop_level=ns, deal_id=pos["deal_id"])
                except Exception as e: r = {}; log("WAR stop move failed", str(e)[:150])
                if r.get("dealStatus") == "ACCEPTED": pos["stop"] = ns; log("WAR stop moved to", ns, "best", pos["best"], "bid", bid, "offer", off)
        sig = war_signal() or {}; due = pos["exit_due"]
        if sig.get("id") == pos["id"] and sig.get("hold_until"): due = max(due, str(sig["hold_until"])[:10])
        if t.strftime("%Y-%m-%d") > due or (t.strftime("%Y-%m-%d") == due and t.hour >= 21):
            if status != "TRADEABLE": return
            if not pos.get("dry"):
                r = ig.close_open_position(deal_id=pos["deal_id"], direction="SELL" if sg == 1 else "BUY", epic=None, expiry=None, level=None, order_type="MARKET", quote_id=None, size=pos["size"]); log("WAR time exit", r.get("dealStatus"), "level", r.get("level"))
                if r.get("dealStatus") != "ACCEPTED": return
                lv = r.get("level")
            else: lv = px_out
            wtrade([ts, "BRENT", "war_time_exit", sg, pos["size"], lv, bid, off, pos["stop"], "", f"{pos['id']} | {100 * sg * (float(lv) / pos['entry'] - 1):+.2f}%"]); st["pos"] = None
        return
    sig = war_signal()
    if not sig or not sig.get("id") or sig["id"] in st["done"] or sig.get("direction", "long") not in ("long", "short"): return
    sg = 1 if sig.get("direction", "long") == "long" else -1
    try: age = (t - dt.datetime.fromisoformat(str(sig["detected_utc"]).replace("Z", "+00:00"))).total_seconds() / 3600
    except Exception: log("WAR signal has no readable detected_utc - ignored"); st["done"].append(sig["id"]); return
    if age > 60 or (age > 12 and status == "TRADEABLE" and not st.get("waiting") == sig["id"]): log("WAR signal", sig["id"], "is", round(age, 1), "hours old - too late, skipped"); st["done"].append(sig["id"]); return
    if status != "TRADEABLE":
        if st.get("waiting") != sig["id"]: log("WAR signal", sig["id"], "- market", status, "- waiting for it to open"); st["waiting"] = sig["id"]
        return
    rules = m.get("dealingRules", {}); size = float((rules.get("minDealSize") or {}).get("value") or 0.04); entry = off if sg == 1 else bid; stop = round(entry * (1 - sg * 0.05), 1)
    try: hd = min(20, max(1, int(sig.get("hold_days", 5))))
    except Exception: hd = 5
    due = str(tdays_after(t.date(), hd))
    log("WAR ENTRY" + (" (DRY)" if DRY else ""), "BUY" if sg == 1 else "SELL", "Brent size", size, "bid", bid, "offer", off, "spread", round(off - bid, 1), "stop", stop, "exit due", due, "|", str(sig.get("event"))[:120], "| signal age h", round(age, 1)); st["done"].append(sig["id"]); st["waiting"] = None
    if DRY: st["pos"] = {"dry": True, "id": sig["id"], "side": sg, "trail": bool(sig.get("trail", sg == 1)), "size": size, "entry": entry, "stop": stop, "exit_due": due, "deal_id": None}; wtrade([ts, "BRENT", "war_dry_entry", sg, size, entry, bid, off, stop, "", sig["id"]]); return
    if our_position(ig, WAR_EPIC, None) is not None: log("WAR: a Brent position already exists at IG - not opening another"); return
    cc = [x["code"] for x in m["instrument"]["currencies"]]
    r = ig.create_open_position(currency_code="GBP" if "GBP" in cc else cc[0], direction="BUY" if sg == 1 else "SELL", epic=WAR_EPIC, expiry=m["instrument"]["expiry"], force_open=True, guaranteed_stop=False, level=None, limit_distance=None, limit_level=None,
                                order_type="MARKET", quote_id=None, size=size, stop_distance=None, stop_level=stop, trailing_stop=False, trailing_stop_increment=None)
    log("WAR order", r.get("dealStatus"), r.get("reason"), "level", r.get("level"), "deal", r.get("dealId"))
    if r.get("dealStatus") == "ACCEPTED":
        lv = float(r.get("level") or entry); st["pos"] = {"id": sig["id"], "side": sg, "trail": bool(sig.get("trail", sg == 1)), "size": size, "entry": lv, "stop": stop, "exit_due": due, "deal_id": r.get("dealId")}; wtrade([ts, "BRENT", "war_entry", sg, size, lv, bid, off, stop, "", f"{sig['id']} | slip {sg * (lv - entry):+.1f} pts"])
if __name__ == "__main__":
    mins = float(sys.argv[1]) if len(sys.argv) > 1 else 330; ig = connect(); S = load_state(); end = time.time() + mins * 60; log("range4h demo session start", "DRY" if DRY else "ORDERS ON (demo)", "minutes", mins)
    while time.time() < end:
        for pair, epic in PAIRS.items():
            try: step(ig, S, pair, epic)
            except Exception as e:
                log(pair, "step error", type(e).__name__, str(e)[:200])
                if "Exceeded" in type(e).__name__:   # IG request limit: wait and try this pair once more, so a stop is not left off or on by a refused request
                    time.sleep(25)
                    try: step(ig, S, pair, epic)
                    except Exception as e2: log(pair, "step error after retry", type(e2).__name__, str(e2)[:200])
            time.sleep(2)
        for nm_, ep_ in (("GOLD", "CS.D.USCGC.TODAY.IP"),):   # quotes only, no orders: IG's gold spread through the evening reopen and Asian hours (doc 412 paper ledger)
            try: b_, o_, s_, _ = quote(ig, ep_); wquote(nm_, b_, o_, s_)
            except Exception as e: log(nm_, "quote error", str(e)[:100])
        try: war_step(ig, S)
        except Exception as e: log("WAR step error", type(e).__name__, str(e)[:200])
        save_state(S); h = now(); hm = h.hour * 60 + h.minute; time.sleep(55 if 21 * 60 + 40 <= hm <= 23 * 60 + 20 else 290)
    save_state(S); log("session end")
