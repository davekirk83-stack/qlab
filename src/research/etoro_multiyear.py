"""Doc 327 part 2 - which eToro index traders made money in EVERY year, 2022 included? Public monthly return history for the 211 ranked index traders
(data_etoro/rankings_index_2026-12-04.csv) -> yearly compounded returns. Cached to data_etoro/monthly_gain.csv.gz."""
import json, time, os, uuid, urllib.request, numpy as np, pandas as pd
H = {"User-Agent": "Mozilla/5.0", "accept": "application/json"}
def get(u):
    for k in range(4):
        try: return json.load(urllib.request.urlopen(urllib.request.Request(u + f"&client_request_id={uuid.uuid4()}", headers=H), timeout=40))
        except Exception as e: time.sleep(3 + 3 * k)
    return None
R = pd.read_csv("data_etoro/rankings_index_2026-12-04.csv"); f = "data_etoro/monthly_gain.csv.gz"
if not os.path.exists(f):
    rows = []
    for cid, name in zip(R.CustomerId, R.UserName):
        r = get(f"https://www.etoro.com/sapi/userstats/gain/cid/{cid}/history?IncludeSimulation=false")
        if r: rows += [dict(cid=cid, user=name, start=m["start"], gain=m["gain"]) for m in r.get("monthly", [])]
        time.sleep(0.35)
    pd.DataFrame(rows).to_csv(f, index=False)
M = pd.read_csv(f); M["y"] = pd.to_datetime(M.start, utc=True, format="ISO8601").dt.year
Y = M.groupby(["user", "y"]).gain.apply(lambda g: (np.prod(1 + g / 100) - 1) * 100).unstack(); n = M.groupby(["user", "y"]).size().unstack()
Y = Y.where(n >= 10)                                                    # a year counts only with >= 10 months of record
cols = [c for c in range(2019, 2027) if c in Y.columns]; Y = Y[cols]
full = Y.dropna(subset=[2022, 2023, 2024, 2025, 2026]); print("traders with monthly history", Y.shape[0], "| with full years 2022-2026", len(full))
print("2022 result among those:", full[2022].describe().round(1).to_dict())
good = full[(full[[2022, 2023, 2024, 2025, 2026]] > 0).all(axis=1)].copy(); good["min_year"] = good[[2022, 2023, 2024, 2025, 2026]].min(axis=1)
print("\nPOSITIVE IN EVERY YEAR 2022-2026:", len(good)); g2 = good.join(R.set_index("UserName")[["Trades", "WinRatio", "PeakToValley", "TopTradedInstrumentId", "MaxMonthlyRiskScore", "LongPosPct", "HighLeveragePct", "Copiers"]])
pd.set_option("display.width", 250); print(g2.sort_values(2022, ascending=False).round(1).to_string())
g2.to_csv("data_etoro/multiyear_winners.csv")
