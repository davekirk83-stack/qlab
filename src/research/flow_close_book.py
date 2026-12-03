"""Doc 315 - NEW BOOK: CLOSING-FLOW CARRY on QQQ, true buy/sell volume. Signal per day: imbalance of 15:30-15:54 ET (FIXED 3 Dec: first version used 15:30-15:59, which includes bars after the 15:55-bar entry price = look-ahead; checker caught it) = (buy-sell)/(buy+sell).
Enter at the 15:55 bar's close in the direction of the sign (CONT) or opposite (FADE); exit either at the NEXT day's 09:30 open (ONIGHT) or the next day's 15:55 close (NDAY).
Cost 1.3bp round trip + funding 1.9bp per night held (stress: 2.5bp + 1.9). 4 configs (CONT/FADE x ONIGHT/NDAY) x size filter {all, top half by |imbalance| on TRAIN} = 8; pick best TRAIN net bp (2016-2021).
VERDICT on TEST 2022-Nov 2026, the pick run once. PASS (fixed now): TEST mean net bp > 0, t >= 2.0, positive in >= 3 of 5 years, positive at stress cost, train mean > 0. Else FAIL."""
import warnings; warnings.filterwarnings("ignore")
import glob, numpy as np, pandas as pd
fs = sorted(glob.glob("data_alpaca/flow/QQQ_20*.csv.gz"))
m = pd.concat([pd.read_csv(f, parse_dates=["ts"]) for f in fs]).drop_duplicates("ts").set_index("ts").sort_index(); m.index = pd.to_datetime(m.index, utc=True).tz_convert("America/New_York")
m["day"] = m.index.date; m["mm"] = m.index.hour * 60 + m.index.minute; rows = []
for day, g in m.groupby("day"):
    a = g[(g.mm >= 930) & (g.mm < 955)]; e = g[g.mm <= 955]; o = g[g.mm >= 570]
    if len(a) < 25 or len(e) < 300 or e.mm.max() < 955: continue
    imb = (a.buy.sum() - a.sell.sum()) / max(a.buy.sum() + a.sell.sum(), 1); rows.append((pd.Timestamp(day), imb, e.iloc[-1].close, o.iloc[0].open))
D = pd.DataFrame(rows, columns=["day", "imb", "c", "o"]).set_index("day"); D["no"] = D.o.shift(-1); D["nc"] = D.c.shift(-1)
D["onight"] = (D.no / D.c - 1) * 1e4; D["nday"] = (D.nc / D.c - 1) * 1e4; D = D.dropna(); D = D[D.imb != 0]
tr = D[D.index < "2022-01-01"]; te = D[D.index >= "2022-01-01"]; thr = np.median(tr.imb.abs()); print("days", len(tr), len(te))
tt = lambda x: x.mean() / x.std() * np.sqrt(len(x)) if len(x) > 2 else np.nan
def pnl(X, v, hold, filt, cost=1.3):
    s = X[X.imb.abs() >= thr] if filt else X; return np.sign(s.imb) * s[hold.lower() if hold == "NDAY" else "onight"] * (1 if v == "CONT" else -1) - cost - 1.9
cfg = [(v, h, f) for v in ("CONT", "FADE") for h in ("ONIGHT", "NDAY") for f in (0, 1)]
res = {k: pnl(tr, *k) for k in cfg}
for k, r in res.items(): print("TRAIN", k, f"n {len(r)} bp {r.mean():.2f} t {tt(r):.2f}")
best = max(res, key=lambda k: res[k].mean()); print("chosen on train:", best)
for k in cfg: r = pnl(te, *k); print("TEST (all shown)", k, f"n {len(r)} bp {r.mean():.2f} t {tt(r):.2f}", "<== chosen" if k == best else "")
r = pnl(te, *best); rs = pnl(te, *best, cost=2.5); y = r.groupby(r.index.year).mean().round(2)
print(f"\nCHOSEN test: n {len(r)} bp {r.mean():.2f} t {tt(r):.2f} win {(r>0).mean()*100:.0f}% stress {rs.mean():.2f} by year {y.to_dict()} train {res[best].mean():.2f}")
print("PRE-REGISTERED VERDICT:", "PASS" if (r.mean() > 0 and tt(r) >= 2 and (y > 0).sum() >= 3 and rs.mean() > 0 and res[best].mean() > 0) else "FAIL")
