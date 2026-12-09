"""Doc 366b - HYPOTHESIS H2 (found AFTER seeing 2024-26 on QQQ/SPY/NDX/SPX, so it is a hypothesis, not a result): since 2024 the day's move FADES into the cash close (0DTE-option dealers hedging long gamma
buy dips/sell rallies; regime flipped from momentum 2020-23). RULE fixed now: r = price 30 min before the local cash close / previous local close - 1; if |r|>=1.0% go AGAINST sign(r), exit at the close price.
MARKETS NOT USED TO FIND IT: USA30IDXUSD, USSC2000IDXUSD (close 16:00 New York), GBRIDXGBP (16:30 London), DEUIDXEUR (17:30 Berlin). Dukascopy 1-min, bid-only. Cost 1.5bp round trip (stress 3x).
TRAIN 2020-2023 (shown), TEST 2024-Nov 2026 (verdict). PASS MARKS: M1 MONEY fade net > 0 in TEST on >= 3 of the 4 markets and pooled TEST net > 0 in >= 2 of the 3 TEST years. M2 pooled TEST net t >= 2.
Money without M2 = PAPER TRACKING (ledger from 28 Nov 2026 onward = truly unseen). Fails M1 = closed. Event check on pooled trades."""
import warnings; warnings.filterwarnings("ignore")
import numpy as np, pandas as pd
M = {"USA30IDXUSD": ("America/New_York", 16, 0), "USSC2000IDXUSD": ("America/New_York", 16, 0), "GBRIDXGBP": ("Europe/London", 16, 30), "DEUIDXEUR": ("Europe/Berlin", 17, 30)}
out = []
for nm, (tz, h, mi) in M.items():
    d = pd.concat([pd.read_csv(f"data_dukas/{nm}_1m.csv.gz", usecols=["ts", "close"]), pd.read_csv(f"data_dukas/{nm}_fill_1m.csv.gz", usecols=["ts", "close"])] +
                  [pd.read_csv(f, usecols=["ts", "close"]) for f in __import__("glob").glob(f"data_dukas/{nm}_20*_1m.csv.gz")])
    d["ts"] = pd.to_datetime(d.ts, utc=True).dt.tz_convert(tz); c = d.drop_duplicates("ts").set_index("ts").sort_index().close; c.index = c.index + pd.Timedelta(minutes=1)   # price at bar END
    c = c[c.index.dayofweek < 5]; tm = h * 60 + mi
    pe = c[(c.index.hour * 60 + c.index.minute) == tm]; ps = c[(c.index.hour * 60 + c.index.minute) == tm - 30]
    pe.index = pe.index.normalize(); ps.index = ps.index.normalize(); X = pd.DataFrame({"pe": pe, "ps": ps}).dropna()
    X["prev"] = X.pe.shift(1); X = X[(pd.Series(X.index, X.index).diff().dt.days <= 5)]
    r = (X.ps / X.prev - 1) * 100; fwd = (X.pe / X.ps - 1) * 1e4; m = r.abs() >= 1.0
    T = pd.DataFrame({"gross": -np.sign(r[m]) * fwd[m]}); T["net"] = T.gross - 1.5; T["mkt"] = nm; T["t0"] = T.index + pd.Timedelta(hours=h, minutes=mi - 30); T["t1"] = T.t0 + pd.Timedelta(minutes=30); T["bp"] = T.net
    T["t0"] = pd.to_datetime(T.t0).dt.tz_localize(tz) if T.t0.dt.tz is None else T.t0; T["t1"] = T.t0 + pd.Timedelta(minutes=30); out.append(T)
    for lab, S in [("TRAIN", T[T.index < "2024-01-01"]), ("TEST", T[T.index >= "2024-01-01"])]:
        t = S.net.mean() / S.net.std() * np.sqrt(len(S)) if len(S) > 2 else np.nan
        print(f"{nm:15s} {lab}: n {len(S):4d} gross {S.gross.mean():+6.2f} net {S.net.mean():+6.2f} t {t:5.2f} hit {np.mean(S.gross>0):.0%} | by year " + str({y: (len(g), round(g.net.mean(), 1)) for y, g in S.groupby(S.index.year)}))
A = pd.concat(out); te = A[A.index >= "2024-01-01"]; t = te.net.mean() / te.net.std() * np.sqrt(len(te))
print(f"POOLED TEST n {len(te)} net {te.net.mean():+.2f} t {t:.2f} stress3x {te.gross.mean()-4.5:+.2f} by year {te.groupby(te.index.year).net.mean().round(1).to_dict()} markets>0 {sum(g.net.mean()>0 for _,g in te.groupby('mkt'))}/4")
import os; os.makedirs("runs/research/lev366", exist_ok=True); A.reset_index(drop=True)[["t0", "t1", "bp", "mkt"]].to_csv("runs/research/lev366/fade_trades.csv", index=False)
