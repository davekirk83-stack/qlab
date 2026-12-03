"""Doc 314 - NEW BOOK (DK 3 Dec 17:20 "Yes, create something"): EARLY-SESSION ORDER-FLOW DAY BOOK on QQQ, true buy/sell volume (data_alpaca/flow, 1-min, 2016-Nov 2026).
Per day: window 09:30-10:00 ET: imbalance = (buy - sell)/(buy + sell); ret0 = close(09:59 bar)/open(09:30) - 1. Trade only when sign(imbalance) == sign(ret0) (flow confirms price).
Enter at the 10:00 bar's open in that direction ("CONT") or opposite ("FADE"), exit at the 15:55 bar's close. Cost 1.3bp round trip (stress 2.5).
Selection ONLY on TRAIN 2016-2021: size filter = |imbalance| above the TRAIN median or tercile {0, 50, 67 pct}, variant {CONT, FADE}: 6 configs; pick best train net bp.
VERDICT on TEST 2022-Nov 2026, the one pick run once.
PASS (fixed now): TEST mean net bp > 0 with t >= 2.0 AND positive in >= 3 of 5 calendar years AND positive at stress cost AND train and test same sign. Else FAIL."""
import warnings; warnings.filterwarnings("ignore")
import glob, numpy as np, pandas as pd
fs = sorted(glob.glob("data_alpaca/flow/QQQ_20*.csv.gz"))
m = pd.concat([pd.read_csv(f, parse_dates=["ts"]) for f in fs]).drop_duplicates("ts").set_index("ts").sort_index(); m.index = pd.to_datetime(m.index, utc=True).tz_convert("America/New_York")
m["day"] = m.index.date; mm = m.index.hour * 60 + m.index.minute; m["mm"] = mm
rows = []
for day, g in m.groupby("day"):
    a = g[(g.mm >= 570) & (g.mm < 600)]; b = g[g.mm >= 600]
    if len(a) < 25 or len(b) < 300 or g.mm.max() < 954: continue
    e = b.iloc[0].open; x = g[g.mm <= 954].iloc[-1].close; imb = (a.buy.sum() - a.sell.sum()) / max(a.buy.sum() + a.sell.sum(), 1); r0 = a.iloc[-1].close / a.iloc[0].open - 1
    rows.append((pd.Timestamp(day), imb, r0, (x / e - 1) * 1e4))
D = pd.DataFrame(rows, columns=["day", "imb", "r0", "oc"]).set_index("day"); D = D[np.sign(D.imb) == np.sign(D.r0)]; D = D[D.imb != 0]
tr = D[D.index < "2022-01-01"]; te = D[D.index >= "2022-01-01"]; print("days train/test", len(tr), len(te))
tt = lambda x: x.mean() / x.std() * np.sqrt(len(x)) if len(x) > 2 else np.nan
def pnl(X, p, v, cost=1.3):
    thr = np.percentile(tr.imb.abs(), p); s = X[X.imb.abs() >= thr]; return np.sign(s.imb) * s.oc * (1 if v == "CONT" else -1) - cost
res = {(p, v): pnl(tr, p, v) for p in (0, 50, 67) for v in ("CONT", "FADE")}
for k, r in res.items(): print("TRAIN", k, f"n {len(r)} bp {r.mean():.2f} t {tt(r):.2f}")
best = max(res, key=lambda k: res[k].mean()); print("chosen on train:", best)
for p in (0, 50, 67):
    for v in ("CONT", "FADE"): r = pnl(te, p, v); print("TEST (all shown)", (p, v), f"n {len(r)} bp {r.mean():.2f} t {tt(r):.2f}", "<== chosen" if (p, v) == best else "")
r = pnl(te, *best); rs = pnl(te, *best, cost=2.5); y = r.groupby(r.index.year).mean().round(2)
print(f"\nCHOSEN test: n {len(r)} bp/trade {r.mean():.2f} t {tt(r):.2f} win {(r > 0).mean()*100:.0f}% | stress {rs.mean():.2f} | by year {y.to_dict()} | train bp {res[best].mean():.2f}")
ok = r.mean() > 0 and tt(r) >= 2 and (y > 0).sum() >= 3 and rs.mean() > 0 and res[best].mean() > 0
print("PRE-REGISTERED VERDICT:", "PASS" if ok else "FAIL")
