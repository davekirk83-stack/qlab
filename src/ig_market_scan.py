"""Doc 399 - what IG actually quotes, and what it costs, hour by hour. DEMO login only, read-only: no orders, nothing traded.
Why: (1) doc 396 step 1 - list every commodity IG offers with its real spread and minimum stake before testing anything on it; (2) doc 394 part 2 - the
4-hour cross-pair range trade has a real edge before costs (+3bp a trade) and its result turns on IG's true spread on AUD/CAD, NZD/CAD, AUD/NZD, EUR/CHF,
EUR/GBP in normal hours and through the 17:00 New York rollover, which we have never measured. One search request per term returns bid and offer for every
match, so a snapshot is ~50 light requests, spaced out. Snapshots every 10 minutes, every 3 minutes from 21:40 to 23:20 UTC (rollover, either clock).
Output runs/ig_scan/quotes_<date>.csv (ts, term, epic, name, type, expiry, status, bid, offer) and runs/ig_scan/details.json (once per run: dealing rules)."""
import os, sys, csv, json, time, datetime as dt
OUT = "runs/ig_scan"; os.makedirs(OUT, exist_ok=True)
assert os.environ.get("IG_MODE") == "demo", "demo only"
TERMS = ["AUD/CAD", "NZD/CAD", "AUD/NZD", "EUR/CHF", "EUR/GBP", "EUR/USD", "GBP/USD", "USD/JPY", "AUD/USD", "USD/CAD", "USD/CHF", "NZD/USD", "USD/NOK", "USD/SEK", "USD/MXN", "USD/ZAR", "USD/TRY", "EUR/TRY", "USD/HUF", "EUR/HUF", "USD/PLN", "EUR/PLN", "USD/CZK", "EUR/CZK", "USD/SGD", "USD/CNH", "USD/INR", "USD/BRL", "USD/ILS", "USD/THB", "USD/KRW", "USD/IDR", "USD/CLP", "USD/COP", "GBP/ZAR", "MXN/JPY", "ZAR/JPY", "EUR/NOK", "EUR/SEK",   # doc 510: which high-yield pairs IG quotes
        
         "Spot Gold", "Spot Silver", "Platinum", "Palladium", "Copper", "Aluminium", "Oil - US Crude", "Oil - Brent Crude", "Natural Gas", "Heating Oil", "Gasoline", "London Gas Oil",
         "Corn", "Wheat", "Soybean", "Soyabean Oil", "Soyabean Meal", "Oats", "Rough Rice", "Coffee", "Cocoa", "Sugar", "Cotton", "Orange Juice", "Lumber", "Live Cattle", "Lean Hogs", "Feeder Cattle", "Milk", "Carbon Emissions"]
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
def snapshot(ig, seen):
    now = dt.datetime.now(dt.timezone.utc); fn = f"{OUT}/quotes_{now.strftime('%Y-%m-%d')}.csv"; new = not os.path.exists(fn); n = 0
    with open(fn, "a", newline="") as f:
        w = csv.writer(f)
        if new: w.writerow(["ts", "term", "epic", "name", "type", "expiry", "status", "bid", "offer"])
        for t in TERMS:
            try: res = ig.search_markets(t)
            except Exception as e: print("search failed", t, str(e)[:80], flush=True); time.sleep(20); continue
            for m in (res.get("markets", res) if isinstance(res, dict) else res) or []:
                if str(m.get("instrumentType", "")).upper() in ("SHARES",) or "OPT" in str(m.get("instrumentType", "")).upper(): continue
                w.writerow([now.strftime("%Y-%m-%d %H:%M:%S"), t, m.get("epic"), m.get("instrumentName"), m.get("instrumentType"), m.get("expiry"), m.get("marketStatus"), m.get("bid"), m.get("offer")]); n += 1
                seen.setdefault(m.get("epic"), (m.get("instrumentName"), m.get("expiry")))
            time.sleep(1.2)
    print(now.strftime("%H:%M"), "rows", n, flush=True)
def first_of_day(v): return v.get("asof", "")[:10] != dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d")
def details(ig, seen):
    fn = f"{OUT}/details.json"; d = json.load(open(fn)) if os.path.exists(fn) else {}
    todo = [e for e, (nm, ex) in seen.items() if (e not in d or first_of_day(d[e])) and str(ex) in ("DFB", "-")][:150]
    for e in todo:
        try:
            m = ig.fetch_market_by_epic(e); i = m["instrument"]; r = m.get("dealingRules", {})
            d[e] = {"asof": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d %H:%M"), "status": m.get("snapshot", {}).get("marketStatus"), "name": i.get("name"), "expiry": i.get("expiry"), "type": i.get("type"), "valueOfOnePip": i.get("valueOfOnePip"), "onePipMeans": i.get("onePipMeans"), "lotSize": i.get("lotSize"),
                    "marginFactor": i.get("marginFactor"), "marginFactorUnit": i.get("marginFactorUnit"), "minDealSize": r.get("minDealSize"), "minNormalStop": r.get("minNormalStopOrLimitDistance"),
                    "openingHours": i.get("openingHours"), "currencies": [c.get("code") for c in i.get("currencies", [])], "slippageFactor": i.get("slippageFactor"), "rollover": i.get("rolloverDetails")}
        except Exception as ex: print("detail failed", e, str(ex)[:80], flush=True); time.sleep(15)
        time.sleep(1.5)
    json.dump(d, open(fn, "w"), indent=1); print("details", len(d), flush=True)
if __name__ == "__main__":
    mins = float(sys.argv[1]) if len(sys.argv) > 1 else 330; ig = connect(); seen = {}; end = time.time() + mins * 60; first = True
    while time.time() < end:
        snapshot(ig, seen)
        if first: details(ig, seen); first = False
        h = dt.datetime.now(dt.timezone.utc); hm = h.hour * 60 + h.minute; time.sleep(540)   # 22 Dec: the 2-minute rollover mode is gone - together with the range session it pushed the demo account over IG's request limit (22 refused requests on 21 Dec, 21:41-23:12 UTC); the range session logs the rollover quotes itself
