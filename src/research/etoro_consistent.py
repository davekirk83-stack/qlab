"""Doc 333 - eToro: traders who made money in EVERY year, 2022 included (the worst-year filter of doc 327 applied to the whole board, not just this year's winners).
Step 1: rankings over the last two years for traders whose most-traded asset class is indices (4), commodities (2) or currencies (1): gain >= 20%, >= 200 trades,
active >= 95 weeks, >= 65% profitable months, weekly drawdown no worse than -12%, peak-to-valley no worse than -25%, risk score <= 6. Step 2: public monthly returns
for each; keep those with full years 2022-2026 all positive (a year counts with >= 10 months). Cached in data_etoro/."""
import json, time, os, uuid, urllib.request, numpy as np, pandas as pd
H = {"User-Agent": "Mozilla/5.0", "accept": "application/json"}
def get(u):
    for k in range(4):
        try: return json.load(urllib.request.urlopen(urllib.request.Request(u + f"&client_request_id={uuid.uuid4()}", headers=H), timeout=40))
        except Exception as e: time.sleep(3 + 3 * k)
    return None
rf = "data_etoro/rankings_2y_idx_cmd_fx_2026-12-04.csv"
if not os.path.exists(rf):
    rows = []
    for ac in (4, 2, 1):
        for page in range(1, 20):
            r = get(f"https://www.etoro.com/sapi/rankings/rankings/?Period=LastTwoYears&pagesize=500&page={page}&sort=-gain&gainmin=20&maxmonthlyriskscoremax=6&tradesmin=200&activeweeksmin=95&profitablemonthspctmin=65&weeklyddmin=-12&peaktovalleymin=-25&toptradedassetclassid={ac}")
            if not r or not r.get("Items"): break
            rows += r["Items"]; print("class", ac, "page", page, len(r["Items"]), "of", r.get("TotalRows"), flush=True)
            if len(r["Items"]) < 500: break
            time.sleep(0.5)
    pd.DataFrame(rows).drop(columns=["Tags"], errors="ignore").drop_duplicates("CustomerId").to_csv(rf, index=False)
R = pd.read_csv(rf); R = R[R.WeeksSinceRegistration >= 255]; print("candidates registered 5+ years:", len(R), R.TopTradedAssetClassId.value_counts().to_dict(), flush=True)
mf = "data_etoro/monthly_gain_2y.csv.gz"
if not os.path.exists(mf):
    rows = []
    for k, (cid, name) in enumerate(zip(R.CustomerId, R.UserName)):
        r = get(f"https://www.etoro.com/sapi/userstats/gain/cid/{cid}/history?IncludeSimulation=false")
        if r: rows += [dict(cid=cid, user=name, start=m["start"], gain=m["gain"]) for m in r.get("monthly", [])]
        if k % 100 == 0: print("history", k, flush=True)
        time.sleep(0.3)
    pd.DataFrame(rows).to_csv(mf, index=False)
M = pd.read_csv(mf); M["y"] = pd.to_datetime(M.start, utc=True, format="ISO8601").dt.year
Y = M.groupby(["user", "y"]).gain.apply(lambda g: (np.prod(1 + g / 100) - 1) * 100).unstack(); n = M.groupby(["user", "y"]).size().unstack(); Y = Y.where(n >= 10)
yrs = [2022, 2023, 2024, 2025, 2026]; full = Y.dropna(subset=yrs); print("with full years 2022-26:", len(full), "| 2022 positive:", int((full[2022] > 0).sum()), "| median 2022:", round(full[2022].median(), 1))
good = full[(full[yrs] > 0).all(axis=1)].copy(); good["worst"] = good[yrs].min(axis=1); good["mean5"] = good[yrs].mean(axis=1)
g2 = good.join(R.set_index("UserName")[["CustomerId", "Trades", "WinRatio", "PeakToValley", "TopTradedAssetClassId", "TopTradedInstrumentId", "TopTradedInstrumentPct", "LongPosPct", "HighLeveragePct", "MediumLeveragePct", "Copiers", "AvgPosSize"]])
I = pd.read_csv("data_etoro/instruments.csv").set_index("InstrumentID").SymbolFull; g2["top"] = g2.TopTradedInstrumentId.map(I)
g2.to_csv("data_etoro/consistent_winners.csv"); pd.set_option("display.width", 250)
print("\nPOSITIVE EVERY YEAR 2022-2026:", len(g2)); cols = [c for c in (2020, 2021) if c in g2.columns] + yrs + ["worst", "Trades", "WinRatio", "PeakToValley", "top", "TopTradedInstrumentPct", "LongPosPct", "HighLeveragePct", "Copiers"]
print(g2.sort_values("worst", ascending=False)[cols].round(1).head(45).to_string())
