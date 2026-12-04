"""Doc 338 part 2 - Bitcoin weekend momentum into the CME reopen. Found in part 1 (src/research/btc_cme_gap.py, 2021-26): fading the weekend move LOSES in
both halves; "CME gaps fill" is false (44% filled by Monday's close). So the opposite is the candidate, and it must be judged on data it was not found on.
Plain reason: money that can only trade CME products (futures, and from 2024 the ETFs' hedging) is shut out all weekend and has to catch up to the
weekend move when it returns, pushing the same way.
RULE (fixed before the run): ref = spot at Friday 16:00 Chicago. At Sunday 17:00 Chicago, if spot is 1.0% or more ABOVE ref: buy spot; sell at Monday
16:00 Chicago. Long only (Revolut X is spot). Cost 0.20% round trip. Secondary thresholds 0.5% and 2.0% reported, not picked from.
UNSEEN DATA = the verdict: Coinbase hourly, Jan 2018-Dec 2020 (CME futures began Dec 2017), pulled by this script into data_long/btc_cb_1h_2018_2020.csv.
Seen data (2021-Nov 2026, 15-minute bars) reported beside it. Baseline: buy every Sunday reopen.
REPORT money first: n, win rate, mean and total net, by year, worst trade and worst dip while held; then t."""
import os, time, json, urllib.request, numpy as np, pandas as pd
F = "data_long/btc_cb_1h_2018_2020.csv"
if not os.path.exists(F):
    out = []; t = pd.Timestamp("2017-12-25", tz="UTC"); end = pd.Timestamp("2021-01-10", tz="UTC")
    while t < end:
        u = f"https://api.exchange.coinbase.com/products/BTC-USD/candles?granularity=3600&start={t.isoformat()}&end={(t + pd.Timedelta(hours=299)).isoformat()}"
        for k in range(5):
            try: out += json.load(urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "qlab"}), timeout=30)); break
            except Exception as e: time.sleep(2 + 2 * k)
        t += pd.Timedelta(hours=300); time.sleep(0.25)
    h = pd.DataFrame(out, columns=["t", "low", "high", "open", "close", "vol"]).drop_duplicates("t").sort_values("t"); h["t"] = pd.to_datetime(h.t, unit="s", utc=True)
    h.set_index("t")[["open", "high", "low", "close", "vol"]].to_csv(F)
COST = 0.0020
def run(d, minbars):
    rows = []
    for t in d[(d.index.dayofweek == 4) & (d.index.hour == 16) & (d.index.minute == 0)].index:
        a = t + pd.Timedelta(days=2); b = t + pd.Timedelta(days=3)
        t_open = pd.Timestamp(year=a.year, month=a.month, day=a.day, hour=17, tz="America/Chicago"); t_end = pd.Timestamp(year=b.year, month=b.month, day=b.day, hour=16, tz="America/Chicago")
        if t_open not in d.index or t_end not in d.index: continue
        w = d.loc[t_open:t_end]
        if len(w) < minbars: continue
        ref = float(d.open.loc[t]); px = float(d.open.loc[t_open]); last = float(d.open.loc[t_end])
        rows.append(dict(t=t_open, gap=px / ref - 1, r=last / px - 1 - COST, mae=w.low.min() / px - 1))
    return pd.DataFrame(rows).set_index("t")
def rep(R, x, lab):
    if len(x) < 3: print(f"   {lab}: n {len(x)}"); return
    y = x.groupby(x.index.year).sum() * 100
    print(f"   {lab}: n {len(x)} win {(x > 0).mean()*100:.0f}% mean {x.mean()*100:+.2f}% total {x.sum()*100:+.1f}% worst {x.min()*100:+.1f}% worst dip held {R.mae.reindex(x.index).min()*100:+.1f}% t {x.mean()/x.std()*np.sqrt(len(x)):.2f} | by year {y.round(1).to_dict()}")
u = pd.read_csv(F, index_col=0, parse_dates=True); u.index = u.index.tz_convert("America/Chicago")
s = pd.read_parquet("data_long/btc_1m.parquet"); s.index = pd.DatetimeIndex(s.index).tz_localize("UTC").tz_convert("America/Chicago")
for lab, d, mb in (("UNSEEN 2018-2020 (Coinbase hourly) = THE VERDICT", u["2018":"2020"], 20), ("seen 2021-Nov 2026 (where the idea was found)", s, 80)):
    R = run(d, mb); print(f"\n{lab}: weekends {len(R)}"); R.to_csv(f"runs/research/btc_weekend_momentum_{'unseen' if 'UNSEEN' in lab else 'seen'}.csv")
    rep(R, R.r, "baseline, buy every Sunday reopen")
    for th in (0.01, 0.005, 0.02): rep(R, R.r[R.gap >= th], f"LONG after a weekend rise of {th*100:.1f}%+" + (" [THE RULE]" if th == 0.01 else " (secondary)"))
    rep(R, R.r[R.gap <= -0.01], "(info) long after a weekend FALL of 1%+")
