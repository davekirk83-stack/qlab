"""Doc 477 - look a market up on IG (DEMO login, read-only: no orders). Usage: python src/ig_find_market.py "Russell" "US 2000" ...
Writes runs/ig_scan/find_<date>.json: for each search term every non-share match (epic, name, type, expiry, status, bid, offer) and, for the daily-funded
(DFB) ones, the dealing rules (minimum stake, minimum stop, margin, hours, currency)."""
import os, sys, json, time, datetime as dt
import ig_market_scan as S
ig = S.connect(); out = {}; now = dt.datetime.now(dt.timezone.utc)
for t in sys.argv[1:]:
    opts = t.lower().startswith("opt:"); t = t[4:].strip() if opts else t   # register 033 (2 Jan 2027): "opt:US Tech 100 call" lists option markets only (read-only)
    shares = t.lower().startswith("share:"); t = t[6:].strip() if shares else t   # doc 545: "share:Oracle" looks up share bets (first 4 matches, with dealing rules)
    res = ig.search_markets(t); rows = []
    for m in (res.get("markets", res) if isinstance(res, dict) else res) or []:
        isshare = str(m.get("instrumentType", "")).upper() == "SHARES"
        isopt = "OPT" in str(m.get("instrumentType", "")).upper()
        if (isshare != shares) or (isopt != opts) or (shares and len(rows) >= 4): continue
        r = {k: m.get(k) for k in ("epic", "instrumentName", "instrumentType", "expiry", "marketStatus", "bid", "offer")}
        if str(m.get("expiry")) in ("DFB", "-"):
            try:
                d = ig.fetch_market_by_epic(m["epic"]); i = d["instrument"]; q = d.get("dealingRules", {})
                r.update(valueOfOnePip=i.get("valueOfOnePip"), onePipMeans=i.get("onePipMeans"), unit=i.get("unit"), scalingFactor=(d.get("snapshot") or {}).get("scalingFactor"), snap_bid=(d.get("snapshot") or {}).get("bid"), snap_offer=(d.get("snapshot") or {}).get("offer"), minDealSize=q.get("minDealSize"), minNormalStop=q.get("minNormalStopOrLimitDistance"), marginFactor=i.get("marginFactor"), marginUnit=i.get("marginFactorUnit"), currencies=[c.get("code") for c in i.get("currencies", [])], openingHours=i.get("openingHours"), lotSize=i.get("lotSize"), onePip=i.get("valueOfOnePip"))
            except Exception as e: r["detail_error"] = str(e)[:100]
            time.sleep(1.5)
        rows.append(r)
    out[t] = rows; print(t, json.dumps(rows, indent=1)[:3000], flush=True); time.sleep(1.5)
os.makedirs("runs/ig_scan", exist_ok=True); json.dump({"asof": now.isoformat(timespec="seconds"), "results": out}, open(f"runs/ig_scan/find_{now.strftime('%Y-%m-%d_%H%M')}.json", "w"), indent=1)
