"""Doc 476 - big-move scanner: can anything known on the day say WHICH WAY?  FIXED BEFORE THE RUN.
Doc 475: three flags mark shares where a 20% move in three months is 2-3x as likely as usual, but on both sides: U3 thrust off the low, D4 laggard,
D2 breakdown on volume. Events as in move_scan_test.py (data_stocks, one per share per flag per 21 days; D4 on the first trading day of the month).
Each event is split on things known that day:
  mkt     S&P 500 above / below its 200-day average
  own     the share above / below its own 200-day average                       (U3 only: D4 and D2 are below by construction)
  yr      the share's 12-month return before the flag: down 30% or more / not
  volx    average volume of the last 20 days at least 1.5x the last 250 / not
  f       accounts improving or not: F-Score 6-9 / 0-4 (latest filed accounts, US shares from mid-2012; runs/research/value_wide_panel.csv.gz)
  profit  latest filed year in profit / in loss (same panel)
  size    market value above / below $10bn (same panel)
Rates: forward 63 trading days, +20% or more / -20% or less. Base rates are those of every share-day in the same period.
Periods: 2006-2015 and 2016-2026 (panel splits: 2012-2018 and 2019-2026).
A side of a split POINTS UP if in BOTH periods its up-rate is at least 2x base while its down-rate is under 1.5x base; POINTS DOWN if its down-rate is at
least 2x base while its up-rate is under 1.5x base; at least 80 events on that side in each period. Everything else is reported as 'either way' or 'nothing'.
24 splits are tried: one or two meeting the mark by chance would not be surprising, so any that do go to the scanner labelled as leads, not as findings."""
import glob, os, sys, numpy as np, pandas as pd
sys.path.insert(0, "src"); import move_flags as MF
out = []
def P(*a):
    s = " ".join(str(x) for x in a); print(s); out.append(s)
S = {}
for f in sorted(glob.glob("data_stocks/*.csv.gz")):
    d = pd.read_csv(f, index_col=0, parse_dates=True).rename(columns=str.lower); d = d[d.close > 0]
    if len(d) >= 600: S[os.path.basename(f)[:-7]] = d[["open", "high", "low", "close", "volume"]]
C = pd.DataFrame({k: d.close for k, d in S.items()}); V = pd.DataFrame({k: d.volume for k, d in S.items()}); H = 63; fwd = C.shift(-H) / C - 1
FL = {k: MF.flags(d) for k, d in S.items()}; M = pd.DataFrame({k: f.mom for k, f in FL.items()}).reindex(C.index); A = pd.DataFrame({k: f.above200 for k, f in FL.items()}).reindex(C.index).fillna(False).astype(bool)
U4, D4 = MF.add_rank_flags(M, A); first = pd.Series(C.index, index=C.index).groupby(C.index.to_period("M")).transform("min") == C.index
E = {f: pd.DataFrame({k: FL[k][f] for k in S}).reindex(C.index).fillna(False).astype(bool) for f in ("U3", "D2")}; E["D4"] = D4 & first.values[:, None]
hist = (C.notna().cumsum() >= 252) & fwd.notna()
sp = pd.read_csv("data_daily/SPX.csv", index_col=0); sp.index = pd.to_datetime(sp.index, utc=True).tz_convert(None).normalize(); spup = (sp.close > sp.close.rolling(200).mean()).reindex(C.index).ffill()
yr = C / C.shift(252) - 1; volx = V.rolling(20, min_periods=15).mean() / V.rolling(250, min_periods=200).mean()   # doc 477 fix: holiday gaps in the mixed calendar blanked every window
Z = pd.read_csv("runs/research/value_wide_panel.csv.gz", usecols=["date", "ticker", "f", "ni", "mcap"], parse_dates=["date"]); Z = Z[Z.ticker.isin(C.columns)]
pan = {c: Z.pivot_table(index="date", columns="ticker", values=c, aggfunc="last").reindex(C.index, method="ffill", limit=45) for c in ("f", "ni", "mcap")}
rows = []
for fl, e in E.items():
    e = e & hist
    for k in e.columns:
        idx = np.where(e[k].values)[0]; last = -10**9
        for i in idx:
            if i - last < 21: continue
            last = i; t = C.index[i]; g = lambda X: (X[k].iloc[i] if k in X.columns else np.nan)
            rows.append(dict(flag=fl, sym=k, t=t, r=fwd[k].iloc[i], mkt=bool(spup.iloc[i]) if pd.notna(spup.iloc[i]) else np.nan, own=bool(A[k].iloc[i]), yr=yr[k].iloc[i], volx=volx[k].iloc[i], f=g(pan["f"]), ni=g(pan["ni"]), mcap=g(pan["mcap"])))
X = pd.DataFrame(rows); X.to_csv("runs/research/move_scan_direction_events.csv.gz", index=False)
def base(a, z):
    m = hist & ((C.index >= a) & (C.index < z))[:, None]; x = fwd.values[m.values]; return (x >= 0.2).mean(), (x <= -0.2).mean()
PER = {"price": [("2006-2015", "2006-01-01", "2016-01-01"), ("2016-2026", "2016-01-01", "2027-01-01")], "panel": [("2012-2018", "2012-07-01", "2019-01-01"), ("2019-2026", "2019-01-01", "2027-01-01")]}
B = {nm: base(a, z) for ps in PER.values() for nm, a, z in ps}; P("base rates (up 20%+, down 20%+): " + "; ".join(f"{k} {100 * u:.1f}% / {100 * d:.1f}%" for k, (u, d) in B.items()))
SPL = [("mkt", "price", lambda x: x.mkt == True, "S&P above its 200-day", lambda x: x.mkt == False, "S&P below its 200-day"),
       ("own", "price", lambda x: x.own, "share above its 200-day", lambda x: ~x.own, "share below its 200-day"),
       ("yr", "price", lambda x: x.yr <= -0.30, "down 30%+ over 12 months", lambda x: x.yr > -0.30, "not down 30%"),
       ("volx", "price", lambda x: x.volx >= 1.5, "volume 1.5x normal", lambda x: x.volx < 1.5, "volume normal"),
       ("f", "panel", lambda x: x.f >= 6, "F-Score 6-9", lambda x: x.f <= 4, "F-Score 0-4"),
       ("profit", "panel", lambda x: x.ni > 0, "in profit", lambda x: x.ni <= 0, "making a loss"),
       ("size", "panel", lambda x: x.mcap >= 1e10, "above $10bn", lambda x: x.mcap < 1e10, "below $10bn")]
leads = []
for fl in ("U3", "D4", "D2"):
    P(f"\n===== {fl} {MF.FLAGS[fl]} =====")
    for key, pk, fa, la, fb, lb in SPL:
        if key == "own" and fl != "U3": continue
        for fn, lab in ((fa, la), (fb, lb)):
            cells = []; verdicts = []
            for nm, a, z in PER[pk]:
                x = X[(X.flag == fl) & (X.t >= a) & (X.t < z)]; x = x[fn(x).fillna(False).astype(bool)]; bu, bd = B[nm]
                if len(x) == 0: cells.append(f"{nm}: none"); verdicts.append("thin"); continue
                u, dn = (x.r >= 0.2).mean(), (x.r <= -0.2).mean(); cells.append(f"{nm}: n {len(x):4d} up {100 * u:4.1f}% ({u / bu:.1f}x) down {100 * dn:4.1f}% ({dn / bd:.1f}x) mid {100 * x.r.median():+5.1f}%")
                verdicts.append("thin" if len(x) < 80 else "UP" if (u >= 2 * bu and dn < 1.5 * bd) else "DOWN" if (dn >= 2 * bd and u < 1.5 * bu) else "either" if (u >= 1.5 * bu and dn >= 1.5 * bd) else "-")
            v = verdicts[0] if len(set(verdicts)) == 1 else "/".join(verdicts); mark = f"POINTS {v}" if v in ("UP", "DOWN") else v
            P(f"  {lab:26s} " + " | ".join(cells) + f"  -> {mark}")
            if v in ("UP", "DOWN"): leads.append((fl, lab, v))
P("\nLEADS (met the mark in both periods): " + ("; ".join(f"{a} + {b}: {c}" for a, b, c in leads) if leads else "none"))
open("runs/research/move_scan_direction.txt", "w").write("\n".join(out) + "\n")
