"""IG historical prices with the resolution actually sent.
2 Dec 2026: trading_ig's fetch_historical_prices_by_epic only puts `resolution` in the request when the client was built with
return_dataframe=True. Ours are built with return_dataframe=False, so every history call got IG's default 1-MINUTE bars whatever we asked
for ("5Min", "D"): the overnight engine had no 200-day mean (skipped 1 Dec), the 5-min caches filled with 1-min rows, live noise momentum
missed two decisions (14:30, 15:00 NY on 1 Dec, "too few history points") and the gold London job built its Asian range from 80 minutes.
This calls IG's v3 /prices endpoint directly with the converted resolution and returns the raw price dicts, like the library did."""
import time


def fetch_prices(ig, epic, res, n, pagesize=0):
    from trading_ig.utils import conv_resol
    params = {"resolution": conv_resol(res), "max": int(n), "pageSize": pagesize}
    prices, page = [], 1
    while True:
        params["pageNumber"] = page
        data = ig.parse_response(ig._req("read", f"/prices/{epic}", params, None, "3").text)
        prices.extend(data.get("prices", []))
        pd_ = (data.get("metadata") or {}).get("pageData") or {}
        if not pd_ or pd_.get("totalPages", 0) in (0, pd_.get("pageNumber")): break
        page += 1; time.sleep(1)
    return prices
