"""Bad-week flag (doc 426): did each index's last completed Monday-Friday week close down more than 2%? Written nightly by daily-scan.yml to
runs/predict/badweek_state.md and appended to runs/predict/badweek_log.csv so demo and live Turnaround Tuesday / RSI4 fills can be tagged afterwards.
Read-only on prices; places no trades."""
import os, pandas as pd
M = {"SPX": "US 500", "NDX": "US Tech 100", "DJI": "Wall Street", "DAX": "Germany 40", "FTSE": "FTSE 100"}; rows = []
for k, nm in M.items():
    d = pd.read_csv(f"data_daily/{k}.csv", index_col=0); d.index = pd.to_datetime(d.index, utc=True).tz_localize(None).normalize(); c = d.close.dropna()
    w = c.resample("W-FRI").last().dropna(); done = w[w.index <= c.index[-1]]  # W-FRI labels: the unfinished week is labelled with the coming Friday
    r = done.pct_change().iloc[-1]; ma = c.rolling(200).mean().iloc[-1]
    rows.append(dict(asof=str(c.index[-1].date()), market=nm, week_ended=str(done.index[-1].date()), week_pct=round(100 * r, 2), bad_week=bool(r < -0.02), below_200day=bool(c.iloc[-1] < ma), last_day_pct=round(100 * (c.iloc[-1] / c.iloc[-2] - 1), 2)))
T = pd.DataFrame(rows); os.makedirs("runs/predict", exist_ok=True)
open("runs/predict/badweek_state.md", "w").write("# Bad-week flag (doc 426)\nFlag on = dip trades entered this week have paid several times the usual (Turnaround Tuesday +0.80% v +0.07% a trade on US 500 + US Tech 100, 2000-26).\n\n" + T.to_markdown(index=False) + "\n")
p = "runs/predict/badweek_log.csv"; old = pd.read_csv(p) if os.path.exists(p) else pd.DataFrame(); pd.concat([old, T]).drop_duplicates(["asof", "market"], keep="last").to_csv(p, index=False); print(T.to_string(index=False))
