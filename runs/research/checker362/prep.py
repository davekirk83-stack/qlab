# independent data prep: sessions, noise bands, 5-min TWAP, 5-min ATR; builds per-day path tables (1-min and 5-min)
import numpy as np, pandas as pd, pickle, exchange_calendars as xc
OUT = "/tmp/claude-0/-home-claude/6103913e-5d93-5930-ba67-b97312457994/scratchpad/checker362/"
x = pd.read_csv("/home/claude/qlab-git/data_alpaca/QQQ_1m.csv.gz"); x["ts"] = pd.to_datetime(x.ts, utc=True, format="ISO8601")
x = x.drop_duplicates("ts", keep="last").sort_values("ts").reset_index(drop=True)
print("rows", len(x), x.ts.iloc[0], x.ts.iloc[-1])
ny = x.ts.dt.tz_convert("America/New_York")
x["day"] = ny.dt.tz_localize(None).dt.normalize(); x["mm"] = ny.dt.hour * 60 + ny.dt.minute - 570
cal = xc.get_calendar("XNYS"); sch = cal.schedule.loc[str(x.day.iloc[0].date()):str(x.day.iloc[-1].date())]
clm = (sch.close.dt.tz_convert("America/New_York").dt.hour * 60 + sch.close.dt.tz_convert("America/New_York").dt.minute - 570)
clm.index = sch.index.tz_localize(None) if sch.index.tz is not None else sch.index
x["clm"] = x.day.map(clm)
# ---- 5-min ATR on ALL bars (incl. extended hours), as the tested script does; and RTH-only alternative
x["b5"] = x.ts.dt.floor("5min")
a5 = x.groupby("b5").agg(open=("open", "first"), high=("high", "max"), low=("low", "min"), close=("close", "last"))
pc = a5.close.shift(1).fillna(a5.close.iloc[0])
tr = np.maximum(a5.high - a5.low, np.maximum((a5.high - pc).abs(), (a5.low - pc).abs()))
# own Wilder recursion (not pandas ewm) 
v = tr.values; atr = np.empty(len(v)); atr[0] = v[0]
for i in range(1, len(v)): atr[i] = atr[i - 1] + (v[i] - atr[i - 1]) / 20
a5["atr"] = atr
s = x[(x.clm.notna()) & (x.mm >= 0) & (x.mm < x.clm)].copy()
print("in-session rows", len(s), "days", s.day.nunique(), "sessions in calendar", len(sch), "half days in data", int((s.groupby('day').clm.first() < 390).sum()))
missing = [d for d in clm.index if d not in set(s.day.unique())]; print("calendar sessions with no data:", missing[:20], len(missing))
# RTH-only ATR
s["b5"] = s.ts.dt.floor("5min")
r5 = s.groupby("b5").agg(open=("open", "first"), high=("high", "max"), low=("low", "min"), close=("close", "last"), day=("day", "first"), mm=("mm", "first"))
pc = r5.close.shift(1).fillna(r5.close.iloc[0]); trr = np.maximum(r5.high - r5.low, np.maximum((r5.high - pc).abs(), (r5.low - pc).abs())).values
ar = np.empty(len(trr)); ar[0] = trr[0]
for i in range(1, len(trr)): ar[i] = ar[i - 1] + (trr[i] - ar[i - 1]) / 20
r5["atr_rth"] = ar; r5["atr"] = a5.atr.reindex(r5.index).values
r5["m0"] = (r5.mm // 5) * 5; r5["tp"] = (r5.high + r5.low + r5.close) / 3
r5["twap"] = r5.groupby("day").tp.transform(lambda z: z.expanding().mean())
# ---- noise bands (own computation)
days = np.array(sorted(s.day.unique())); nd = len(days); di = {d: i for i, d in enumerate(days)}
Cm = np.full((nd, 390), np.nan); ii = s.day.map(di).values; Cm[ii, s["mm"].values] = s.close.values
for j in range(1, 390):  # forward fill within the day
    nanm = np.isnan(Cm[:, j]); Cm[nanm, j] = Cm[nanm, j - 1]
g = s.groupby("day"); Od = g.open.first().values; Cl = g.close.last().values
mov = np.abs(Cm / Od[:, None] - 1)
sig = np.full((nd, 390), np.nan)
for i in range(14, nd): sig[i] = mov[i - 14:i].mean(axis=0)     # NaN if any of the 14 is NaN (min_periods=14)
prevc = np.r_[np.nan, Cl[:-1]]
dchg = np.r_[np.nan, Cl[1:] / Cl[:-1] - 1]; big_y = np.r_[False, np.abs(dchg[:-1]) > 0.03]
# is yesterday in data the previous calendar session? (data gaps)
sess = list(clm.index); pos = {d: k for k, d in enumerate(sess)}
consec = np.array([i > 0 and pos[days[i]] - pos[days[i - 1]] == 1 for i in range(nd)])
print("non-consecutive day pairs:", [(str(days[i - 1])[:10], str(days[i])[:10]) for i in range(1, nd) if not consec[i]][:20])
print("brake days:", int(big_y.sum()))
# ---- per-day path tables
def build(path):  # path: '1m' or '5m'
    D = []
    for d, gs in s.groupby("day"):
        i = di[d]; g5 = r5[r5.day == d] if False else None
        D.append(None)
    return D
r5g = {d: z for d, z in r5.groupby("day")}
days_out = []
for d, gs in s.groupby("day"):
    i = di[d]; z = r5g[d]
    ok = (not np.isnan(sig[i, 30])) and (not np.isnan(prevc[i]))
    rec = dict(day=d, ok=bool(ok), brake=bool(big_y[i]), o=float(Od[i]), pc=float(prevc[i]), half=bool(gs.clm.iloc[0] < 390), n1=len(gs))
    # decisions: 5-min buckets ending at m = 29, 59, ... (<389), not the last 5-min bucket of the day's data
    m0 = z.m0.values; dec = []
    for k in range(len(z)):
        m = int(m0[k]) + 4
        if m < 29 or (m + 1) % 30 != 0 or m >= 389 or k == len(z) - 1: continue
        sg = sig[i, m] if ok else np.nan
        dec.append((int(m0[k]), m, float(z.close.values[k]), max(Od[i], prevc[i]) * (1 + sg), min(Od[i], prevc[i]) * (1 - sg), float(z.twap.values[k]), float(z.atr.values[k]), float(z.atr_rth.values[k])))
    rec["dec"] = dec
    mod = gs["mm"].values
    rec["p1"] = (gs.open.values.astype(float), gs.high.values.astype(float), gs.low.values.astype(float), gs.close.values.astype(float), mod, (mod // 5) * 5)
    rec["p5"] = (z.open.values.astype(float), z.high.values.astype(float), z.low.values.astype(float), z.close.values.astype(float), m0 + 4, m0)
    days_out.append(rec)
pickle.dump(dict(days=days_out, sig=pd.DataFrame(sig, index=days), prevc=pd.Series(prevc, index=days), big=pd.Series(big_y, index=days), a5=a5.atr), open(OUT + "prep.pkl", "wb"))
print("done", len(days_out), "ok days", sum(r["ok"] for r in days_out))
# data-quality stats
n1 = pd.Series({r["day"]: r["n1"] for r in days_out}); exp = pd.Series({r["day"]: 210 if r["half"] else 390 for r in days_out})
print("days with <95% of 1-min bars:", int((n1 < 0.95 * exp).sum()), "; min", n1.min(), "; by year missing share:")
print((1 - n1.groupby(n1.index.year).sum() / exp.groupby(exp.index.year).sum()).round(4).to_dict())
