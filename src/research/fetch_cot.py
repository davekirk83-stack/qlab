"""Fetch CFTC legacy futures-only COT (publicreporting.cftc.gov dataset 6dca-aqww) for chosen contracts -> data_cot/cot_legacy.csv (free API, no key)."""
import os, requests, pandas as pd
os.chdir(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
CODES = {"088691":"GOLD","084691":"SILVER","085692":"COPPER","067651":"OIL","023651":"NATGAS","13874A":"SPX","209742":"NDX","239742":"RUT","12460+":"DJI",
         "043602":"TNOTE","099741":"EURUSD","096742":"GBPUSD","097741":"USDJPY","232741":"AUDUSD","090741":"USDCAD","092741":"USDCHF"}
SEL = "report_date_as_yyyy_mm_dd,cftc_contract_market_code,contract_market_name,open_interest_all,noncomm_positions_long_all,noncomm_positions_short_all,comm_positions_long_all,comm_positions_short_all,nonrept_positions_long_all,nonrept_positions_short_all"
out = []
for code in CODES:
    off = 0
    while True:
        r = requests.get("https://publicreporting.cftc.gov/resource/6dca-aqww.json", params={"$select": SEL, "$where": f"cftc_contract_market_code='{code}'", "$limit": 5000, "$offset": off, "$order": "report_date_as_yyyy_mm_dd"}, timeout=60)
        r.raise_for_status(); j = r.json()
        if not j: break
        out += j; off += len(j)
        if len(j) < 5000: break
df = pd.DataFrame(out); df["name"] = df.cftc_contract_market_code.map(CODES)
df.to_csv("data_cot/cot_legacy.csv", index=False)
print(df.groupby("name").agg(n=("name","size"), first=("report_date_as_yyyy_mm_dd","min"), last=("report_date_as_yyyy_mm_dd","max"), cn=("contract_market_name","first")))
