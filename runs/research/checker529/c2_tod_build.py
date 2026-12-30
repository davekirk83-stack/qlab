"""Check 2 (dealing time): from Dukascopy 1-minute index/gold prices (data_dukas, 2020 - Nov 2026, UTC) take the price at the minutes the live runner
really deals: eu_open 08:05 London, eu_close 16:10 London, us_open 09:35 New York, us_close 15:40 New York, plus the cash close for a sanity check.
Writes tod_prices.csv (small)."""
import pandas as pd, glob, sys
M = {"US500": ("USA500IDXUSD", "us"), "NQ": ("USATECHIDXUSD", "us"), "WALLST": ("USA30IDXUSD", "us"), "GOLD": ("XAUUSD", "us"), "DAX": ("DEUIDXEUR", "eu"), "FTSE": ("GBRIDXGBP", "eu")}
T = {"us": ("America/New_York", {"open": "09:35", "close": "15:40", "cash": "16:00"}), "eu": ("Europe/London", {"open": "08:05", "close": "16:10", "cash": "16:35"})}
rows = []
for name, (sym, g) in M.items():
    fs = sorted(glob.glob(f"/home/claude/qlab/data_dukas/{sym}_*1m.csv.gz")); parts = []
    for f in fs:
        d = pd.read_csv(f, usecols=["ts", "close"]); parts.append(d)
    d = pd.concat(parts); d["ts"] = pd.to_datetime(d.ts); d = d.drop_duplicates("ts").set_index("ts").sort_index()
    tz, tt = T[g]; loc = d.tz_localize("UTC").tz_convert(tz); loc.index = loc.index.tz_localize(None)
    days = pd.Index(loc.index.normalize().unique())
    for k, hhmm in tt.items():
        want = days + pd.Timedelta(hours=int(hhmm[:2]), minutes=int(hhmm[3:]))
        idx = loc.index.searchsorted(want, side="right") - 1
        ok = idx >= 0; got = loc.index[idx.clip(0)]; lag = (want - got).total_seconds() / 60
        for dd, p, lg, o in zip(days, loc.close.values[idx.clip(0)], lag, ok):
            if o and lg <= 10: rows.append((name, dd.date(), k, round(float(p), 2)))
    print(name, len(d), d.index[0], d.index[-1], flush=True); del d, loc, parts
out = pd.DataFrame(rows, columns=["market", "date", "k", "px"]).pivot_table(index=["market", "date"], columns="k", values="px").reset_index()
out.to_csv("/home/claude/qlab/runs/research/checker529/tod_prices.csv", index=False); print(len(out))
