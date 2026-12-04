"""Doc 326 - eToro public leaderboard study (DK 4 Dec 10:21 "Also check other public trading leaderboards"). Public endpoints, no key, no login.
1) rankings: index-focused traders (top traded asset class = indices), last 12 months gain >= 15%, >= 100 trades, risk score <= 7, active >= 40 weeks.
2) for the selected traders: every closed position since 1 Dec 2025 (open/close time and rate, instrument, side, leverage, net profit %). Cached to data_etoro/. Resumable."""
import json, time, os, uuid, urllib.request, pandas as pd
H = {"User-Agent": "Mozilla/5.0", "accept": "application/json"}
def get(u):
    for k in range(5):
        try: return json.load(urllib.request.urlopen(urllib.request.Request(u + f"&client_request_id={uuid.uuid4()}", headers=H), timeout=40))
        except Exception as e: err = e; time.sleep(3 + 4 * k)
    print("fail", err, flush=True); return None
rf = "data_etoro/rankings_index_2026-12-04.csv"
if not os.path.exists(rf):
    r = get("https://www.etoro.com/sapi/rankings/rankings/?Period=OneYearAgo&pagesize=500&sort=-gain&tradesmin=100&activeweeksmin=40&gainmin=15&maxmonthlyriskscoremax=7&toptradedassetclassid=4")
    pd.DataFrame(r["Items"]).drop(columns=["Tags"]).to_csv(rf, index=False)
R = pd.read_csv(rf); print("ranked", len(R))
S = R[(R.ProfitableMonthsPct >= 60) & (R.PeakToValley >= -35) & (R.Trades <= 6000) & (~R.IsFund)].sort_values("Gain", ascending=False).head(80); S.to_csv("data_etoro/selected.csv", index=False); print("selected", len(S))
for cid, name in zip(S.CustomerId, S.UserName):
    f = f"data_etoro/hist_{cid}.csv.gz"
    if os.path.exists(f): continue
    out = []; page = 1
    while page <= 40:
        r = get(f"https://www.etoro.com/sapi/trade-data-real/history/public/credit/flat?CID={cid}&ItemsPerPage=200&PageNumber={page}&StartTime=2025-12-01T00:00:00.000Z")
        if not r or not r.get("PublicHistoryPositions"): break
        out += r["PublicHistoryPositions"]
        if len(r["PublicHistoryPositions"]) < 200: break
        page += 1; time.sleep(0.4)
    pd.DataFrame(out).to_csv(f, index=False); print(name, cid, len(out), flush=True); time.sleep(0.5)
