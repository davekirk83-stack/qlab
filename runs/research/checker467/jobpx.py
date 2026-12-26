"""Checker 467: price of each market at the four times the live runner really trades, from the repo's 1-minute index data (data_dukas, 2020-2026).
eu_open 08:05 London, eu_close 16:10 London (Germany 40, FTSE 100); us_open 09:35 New York, us_close 15:40 New York (US 500, US Tech 100, Wall Street, gold).
Also the cash-session high/low up to the close job (for the inside-bar-strength signal as the runner sees it) and the price at the official cash close.
Output: jobpx.csv.gz in this folder (date, market, p_open_job, p_close_job, p_cash_close, hi_to_job, lo_to_job, hi_day, lo_day)."""
import glob, sys, pandas as pd, numpy as np
sys.dont_write_bytecode = True
R = "/home/claude/qlab/data_dukas/"; OUT = "/home/claude/qlab/runs/research/checker467/jobpx.csv.gz"
SYM = {"US500": ("USA500IDXUSD", "America/New_York", "09:35", "15:40", "09:30", "16:00"), "NQ": ("USATECHIDXUSD", "America/New_York", "09:35", "15:40", "09:30", "16:00"),
       "WALLST": ("USA30IDXUSD", "America/New_York", "09:35", "15:40", "09:30", "16:00"), "GOLD": ("XAUUSD", "America/New_York", "09:35", "15:40", "09:30", "16:00"),
       "DAX": ("DEUIDXEUR", "Europe/London", "08:05", "16:10", "08:00", "16:30"), "FTSE": ("GBRIDXGBP", "Europe/London", "08:05", "16:10", "08:00", "16:30")}
out = []
for name, (sym, tz, t_open, t_close, c_open, c_close) in SYM.items():
    d = pd.concat([pd.read_csv(f, usecols=["ts", "open", "high", "low", "close", "vol"]) for f in sorted(glob.glob(R + sym + "_*1m.csv.gz"))])
    d["ts"] = pd.to_datetime(d.ts); d = d.drop_duplicates("ts").set_index("ts").sort_index()
    hv = d.vol.groupby(d.index.hour).mean(); print(name, len(d), d.index[0], d.index[-1], "busiest UTC hours", list(hv.sort_values().index[-3:]), flush=True)
    d.index = d.index.tz_localize("UTC").tz_convert(tz); d["day"] = d.index.normalize().tz_localize(None); hm = d.index.strftime("%H:%M"); d["hm"] = hm
    def at(t):   # first 1-minute bar at or after t (within 10 minutes): its open
        x = d[(d.hm >= t) & (d.hm < f"{t[:2]}:{int(t[3:]) + 10:02d}")]; return x.groupby("day").open.first()
    cash = d[(d.hm >= c_open) & (d.hm < c_close)]; tojob = d[(d.hm >= c_open) & (d.hm < t_close)]
    lastc = cash.groupby("day").close.last()
    t = pd.DataFrame({"p_open_job": at(t_open), "p_close_job": at(t_close), "p_cash_close": lastc, "hi_to_job": tojob.groupby("day").high.max(), "lo_to_job": tojob.groupby("day").low.min(),
                      "hi_day": cash.groupby("day").high.max(), "lo_day": cash.groupby("day").low.min(), "nbars": cash.groupby("day").close.size()})
    t["market"] = name; out.append(t.reset_index().rename(columns={"day": "date"}))
o = pd.concat(out); o.to_csv(OUT, index=False); print(o.groupby("market").agg(n=("date", "size"), first=("date", "min"), last=("date", "max"), miss_open=("p_open_job", lambda x: x.isna().sum()), miss_close=("p_close_job", lambda x: x.isna().sum())))
