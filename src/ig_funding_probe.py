"""Doc 522 - DEMO ONLY: measure what IG really charges or pays overnight on the carry book's legs (doc 516: "what decides it").
IG's API gives no funding rate, so the only way to read it is to hold the smallest position overnight on the DEMO account and read the funding line in
the account's transactions. Legs probed at IG's minimum size (demo money): SELL USD/MXN (long peso, the carry leg), BUY USD/CHF and BUY USD/THB (the
funding legs). USD/TRY, USD/ZAR and USD/HUF are NOT probed: their minimum sizes need about 7,750 / 890 / 860 pounds of margin each and would crowd the
demo books sharing this account. Modes: open (place any probe leg not already held) | read (write positions and all transactions of the last 7 days for
these markets to runs/ig_scan/funding_probe_*.csv) | close (close the probe legs). Never touches any other market. Hard assert on demo."""
import os, sys, json, datetime as dt, pandas as pd
assert os.environ.get("IG_MODE") == "demo", "demo only"
from trading_ig import IGService
LEGS = {"CS.D.USDMXN.TODAY.IP": ("SELL", 0.01), "CS.D.USDCHF.TODAY.IP": ("BUY", 1.0), "CS.D.USDTHB.TODAY.IP": ("BUY", 1.0)}
u, p, key = (os.environ[x].strip() for x in ("IG_USERNAME", "IG_PASSWORD", "IG_API_KEY")); ig = IGService(u, p, key, acc_type="demo", return_dataframe=False); ig.create_session()
mode = sys.argv[1]; now = dt.datetime.now(dt.timezone.utc); os.makedirs("runs/ig_scan", exist_ok=True)
pos = [x for x in ig.fetch_open_positions()["positions"] if x["market"]["epic"] in LEGS]; held = {x["market"]["epic"] for x in pos}
def log(*a): print(now.strftime("%H:%M"), *a, flush=True)
if mode == "open":
    for e, (side, size) in LEGS.items():
        if e in held: log("already held", e); continue
        try:
            d = ig.fetch_market_by_epic(e); cc = [c["code"] for c in d["instrument"]["currencies"]]
            r = ig.create_open_position(currency_code="GBP" if "GBP" in cc else cc[0], direction=side, epic=e, expiry="DFB", force_open=True, guaranteed_stop=False, level=None, limit_distance=None, limit_level=None, order_type="MARKET", quote_id=None, size=size, stop_distance=None, stop_level=None, trailing_stop=False, trailing_stop_increment=None)
            log("OPEN", e, side, size, r.get("dealStatus"), r.get("reason"), r.get("level"))
        except Exception as ex: log("OPEN ERROR", e, str(ex)[:160])
elif mode == "close":
    for x in pos:
        try:
            q = x["position"]; r = ig.close_open_position(deal_id=q["dealId"], direction="SELL" if q["direction"] == "BUY" else "BUY", epic=None, expiry=None, level=None, order_type="MARKET", quote_id=None, size=q["size"]); log("CLOSE", x["market"]["epic"], r.get("dealStatus"), r.get("reason"))
        except Exception as ex: log("CLOSE ERROR", x["market"]["epic"], str(ex)[:160])
if mode in ("read", "open", "close"):
    pos = [x for x in ig.fetch_open_positions()["positions"] if x["market"]["epic"] in LEGS]
    pd.DataFrame([dict(asof=now.isoformat(), epic=x["market"]["epic"], name=x["market"]["instrumentName"], direction=x["position"]["direction"], size=x["position"]["size"], level=x["position"]["level"], opened=x["position"].get("createdDateUTC"), bid=x["market"]["bid"], offer=x["market"]["offer"]) for x in pos]).to_csv("runs/ig_scan/funding_probe_positions.csv", index=False)
    try:
        t = ig.fetch_transaction_history(trans_type="ALL", from_date=(now - dt.timedelta(days=7)).strftime("%Y-%m-%dT00:00:00"), to_date=now.strftime("%Y-%m-%dT%H:%M:%S"), page_size=500)
        T = pd.DataFrame(t["transactions"] if isinstance(t, dict) else t)
        if len(T): O = T[~T.transactionType.astype(str).str.upper().isin(["DEAL", "TRADE"])]; O.to_csv("runs/ig_scan/funding_probe_other_transactions.csv", index=False); log("all transactions:", len(T), "by type:", T.transactionType.value_counts().to_dict(), "| non-deal rows:", len(O)); print(O.to_string()[:3000])   # 30 Dec: funding lines may not carry the market name
        names = ("USD/MXN", "USD/CHF", "USD/THB"); T = T[T.astype(str).apply(lambda r: any(n in " ".join(r.values) for n in names), axis=1)] if len(T) else T
        T.to_csv("runs/ig_scan/funding_probe_transactions.csv", index=False); log("transactions for the probe markets:", len(T)); print(T.to_string()[:3000])
    except Exception as ex: log("TRANSACTIONS ERROR", str(ex)[:200])
