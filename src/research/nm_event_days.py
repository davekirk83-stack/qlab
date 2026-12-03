"""Doc 317 - NOISE MOMENTUM ON DATA-RELEASE DAYS (DK 3 Dec 17:51 "Yes"). Daily return series of the live NM rule, US Tech 100 proxy, 2016-Nov 2026
(runs/research/nm_carry_never.csv = NoiseMomo exactly as the IG runner trades it, brake on, IG costs). Groups: CPI release days (data_cpi_dates.txt, 8:30 NY),
FOMC statement days (src/fomc.py, 14:00 NY), all other days.
PRE-REGISTERED: TRAIN 2016-2022 -> for each of CPI, FOMC: SKIP the group if its train mean daily return < the other-days mean AND its train t-stat of the difference <= -1.0
(otherwise leave it). VERDICT on TEST 2023-Nov 2026 with the skip set decided on train: PASS if skipping raises TEST Sharpe by >= 0.10 AND the skipped days' TEST mean is below the
kept days' mean. If the train rule skips nothing, the answer is 'no event rule' and the test is just reported. Anything else = FAIL / no change."""
import sys, numpy as np, pandas as pd
sys.path.insert(0, "src"); import fomc
r = pd.read_csv("runs/research/nm_carry_never.csv", index_col=0).iloc[:, 0]; r.index = pd.to_datetime(r.index).tz_localize(None).normalize()
cpi = pd.to_datetime(open("data_cpi_dates.txt").read().split()); fo = pd.DatetimeIndex(fomc.FOMC).tz_localize(None) if fomc.FOMC.tz else pd.DatetimeIndex(fomc.FOMC)
grp = {"CPI": r.index.isin(cpi), "FOMC": r.index.isin(fo)}
sh = lambda x: x.mean() / x.std() * np.sqrt(252) if len(x) > 20 else np.nan
tr = r.index < "2023-01-01"; te = ~tr
for name, m in grp.items():
    for lab, sel in (("TRAIN", tr), ("TEST", te)):
        a = r[m & sel]; b = r[~m & sel]; t = (a.mean() - b.mean()) / np.sqrt(a.var() / max(len(a), 1) + b.var() / len(b))
        print(f"{name} {lab}: event days n {len(a)} mean {a.mean()*1e4:.1f}bp vs others {b.mean()*1e4:.1f}bp diff-t {t:.2f}")
skip = np.zeros(len(r), bool); chosen = []
for name, m in grp.items():
    a = r[m & tr]; b = r[~m & tr]; t = (a.mean() - b.mean()) / np.sqrt(a.var() / len(a) + b.var() / len(b))
    if a.mean() < b.mean() and t <= -1.0: skip |= m; chosen.append(name)
print("skip set from train:", chosen)
base = r[te]; kept = r[te & ~skip]; sk = r[te & skip]
print(f"TEST Sharpe all days {sh(base):.2f}  skipping {chosen}: {sh(kept):.2f}  (skipped days n {len(sk)} mean {sk.mean()*1e4 if len(sk) else float('nan'):.1f}bp vs kept {kept.mean()*1e4:.1f}bp)")
ok = bool(chosen) and sh(kept) - sh(base) >= 0.10 and sk.mean() < kept.mean()
print("PRE-REGISTERED VERDICT:", "PASS" if ok else ("NO EVENT RULE (train skips nothing)" if not chosen else "FAIL"))
