"""Doc 286 (DK 28 Nov 15:40 "Test it"): the overnight pullback trade across IG-tradeable markets, each on ITS OWN session.
Trade: buy at the market's cash close after a short-term pullback, sell at its next cash open. 24-hour markets (gold, silver, oil, FX,
bitcoin) use the US cash session (16:00 -> 09:30 New York) as their 'close' and 'open'.
Signals (all scale-free / volatility-scaled, so one rule can fit every market):
  R10  RSI(2) of session closes < 10      R5   RSI(2) < 5
  Z15  the last 2 sessions' return < -1.5 x its own 60-session standard deviation
  IBS  close in the bottom 20% of the session's range (internal bar strength; a documented overnight effect on indices)
Costs per trade: IG spread (round trip, in bp of price) + overnight funding (~1.9 bp/night indices & commodities, ~1 bp FX, ~3.5 bp
bitcoin; x nights, so a weekend is 3 nights). Per trade results; halves; years positive; t.
Data: Dukascopy minute candles (data_dukas/*_1m.csv.gz, 2020-26)."""
import warnings; warnings.filterwarnings("ignore")
import os, glob, numpy as np, pandas as pd
# instrument: (label, timezone, close "HH:MM", open "HH:MM", spread_bp, funding_bp_per_night)
M = {"USA500IDXUSD": ("US500", "America/New_York", "16:00", "09:30", 0.7, 1.9), "USATECHIDXUSD": ("US Tech 100", "America/New_York", "16:00", "09:30", 0.5, 1.9),
     "USA30IDXUSD": ("Wall St", "America/New_York", "16:00", "09:30", 0.6, 1.9), "USSC2000IDXUSD": ("Russell 2000", "America/New_York", "16:00", "09:30", 1.3, 1.9),
     "DEUIDXEUR": ("Germany 40", "Europe/Berlin", "17:30", "09:00", 0.7, 1.9), "GBRIDXGBP": ("FTSE 100", "Europe/London", "16:30", "08:00", 1.2, 1.9),
     "FRAIDXEUR": ("France 40", "Europe/Paris", "17:30", "09:00", 1.3, 1.9), "JPNIDXJPY": ("Japan 225", "Asia/Tokyo", "15:30", "09:00", 1.8, 1.9),
     "AUSIDXAUD": ("Australia 200", "Australia/Sydney", "16:00", "10:00", 1.3, 1.9), "HKGIDXHKD": ("Hong Kong HS50", "Asia/Hong_Kong", "16:00", "09:30", 3.2, 1.9),
     "XAUUSD": ("Gold", "America/New_York", "16:00", "09:30", 1.1, 1.9), "XAGUSD": ("Silver", "America/New_York", "16:00", "09:30", 6.5, 1.9),
     "LIGHTCMDUSD": ("US crude", "America/New_York", "16:00", "09:30", 4.0, 1.9), "BRENTCMDUSD": ("Brent", "America/New_York", "16:00", "09:30", 4.0, 1.9),
     "EURUSD": ("EUR/USD", "America/New_York", "16:00", "09:30", 0.6, 1.0), "GBPUSD": ("GBP/USD", "America/New_York", "16:00", "09:30", 0.7, 1.0),
     "USDJPY": ("USD/JPY", "America/New_York", "16:00", "09:30", 0.5, 1.0), "AUDUSD": ("AUD/USD", "America/New_York", "16:00", "09:30", 0.9, 1.0),
     "BTCUSD": ("Bitcoin", "America/New_York", "16:00", "09:30", 6.7, 3.5)}

def sessions(x, tz, cl, op):
    x = x.copy(); x.index = pd.to_datetime(x.index).tz_localize("UTC").tz_convert(tz)
    hm = x.index.hour * 60 + x.index.minute; c = int(cl[:2]) * 60 + int(cl[3:]); o = int(op[:2]) * 60 + int(op[3:])
    day = x.index.normalize()
    inside = (hm >= o) & (hm < c)
    s = x[inside].groupby(day[inside]).agg(o=("open", "first"), h=("high", "max"), l=("low", "min"), c=("close", "last"), n=("close", "size"))
    s = s[s.n >= 0.7 * (c - o)]                                         # sessions with at least 70% of their minutes
    s.index = s.index.tz_localize(None); return s

def run(instr, x):
    lab, tz, cl, op, spr, fund = M[instr]; S = sessions(x, tz, cl, op)
    S["next_o"] = S.o.shift(-1); S["nights"] = (S.index.to_series().shift(-1) - S.index.to_series()).dt.days.values
    # checker 28 Nov: ~10% of sessions are missing in the Dukascopy files; a trade "to the next session in the data" then holds through a
    # whole missing trading day. Keep only true overnights: next calendar day, or Friday -> Monday. RSI diffs across a gap are dropped too.
    wd = S.index.to_series().dt.weekday.values
    ok = (S.nights == 1) | ((S.nights == 3) & (wd == 4)); S["gap_prev"] = ~pd.Series(ok, index=S.index).shift(1, fill_value=True).values
    S["ok"] = ok; S = S[(S.nights >= 1) & (S.nights <= 4)]          # keep every session for indicators/holds; only true overnights are traded
    S["gross"] = S.next_o / S.c - 1; S["cost"] = (spr + fund * S.nights) / 1e4; S["net"] = S.gross - S.cost
    d = S.c.diff(); u = d.clip(lower=0).ewm(alpha=0.5, adjust=False).mean(); dn = (-d.clip(upper=0)).ewm(alpha=0.5, adjust=False).mean(); S["rsi2"] = 100 - 100 / (1 + u / dn)
    r2 = S.c / S.c.shift(2) - 1; S["z"] = r2 / (S.c.pct_change().rolling(60).std() * np.sqrt(2)); S["ibs"] = (S.c - S.l) / (S.h - S.l)
    S = S.iloc[60:]; out = []
    for sg, m in (("every night", S.index == S.index), ("R10: RSI2<10", S.rsi2 < 10), ("R5: RSI2<5", S.rsi2 < 5), ("Z15: 2-day drop > 1.5 sd", S.z < -1.5),
                  ("IBS<0.2", S.ibs < 0.2), ("R10 + IBS<0.2", (S.rsi2 < 10) & (S.ibs < 0.2)), ("short: RSI2>90", S.rsi2 > 90)):
        m = m & S.ok; g = S[m]; r = (g.net if not sg.startswith("short") else (-g.gross - g.cost)) * 1e4
        if len(r) < 15: out.append(dict(market=lab, signal=sg, n=len(r))); continue
        h = len(r) // 2; y = r.groupby(g.index.year).sum()
        out.append(dict(market=lab, signal=sg, n=len(r), per_yr=round(len(r) / ((g.index[-1] - g.index[0]).days / 365.25 + 1e-9), 1), net_bp=round(r.mean(), 2), gross_bp=round(g.gross.mean() * 1e4 * (1 if not sg.startswith("short") else -1), 2),
                        h1=round(r[:h].mean(), 2), h2=round(r[h:].mean(), 2), win=round((r > 0).mean(), 2), t=round(r.mean() / (r.std() / np.sqrt(len(r))), 2), yrs_pos=f"{(y > 0).sum()}/{len(y)}"))
    return out, S

if __name__ == "__main__":
    rows = []
    for instr in M:
        fs = sorted(glob.glob(f"data_dukas/{instr}_1m.csv.gz") + glob.glob(f"data_dukas/{instr}_20[0-9][0-9]_1m.csv.gz") + glob.glob(f"data_dukas/{instr}_fill_1m.csv.gz"))
        if not fs: print("no data:", instr); continue
        x = pd.concat([pd.read_csv(f, index_col=0, parse_dates=True) for f in fs]); x = x[~x.index.duplicated(keep="last")].sort_index()
        if x.index[0] > pd.Timestamp("2021-01-01"): print("short history:", instr, x.index[0]);
        o, _ = run(instr, x); rows += o; print(instr, "done", flush=True)
    R = pd.DataFrame(rows); R.to_csv("runs/research/overnight_xasset.csv", index=False); pd.set_option("display.width", 250)
    for sg, g in R.groupby("signal", sort=False): print("\n==", sg); print(g.drop(columns="signal").to_string(index=False))
    k = R[(R.signal == "R10: RSI2<10") & (R.n >= 15)]
    print("\nR10 summary: markets with net > 0:", int((k.net_bp > 0).sum()), "of", len(k), "| both halves > 0:", int(((k.h1 > 0) & (k.h2 > 0)).sum()), "| trades/yr across all markets:", round(k.per_yr.sum()))
