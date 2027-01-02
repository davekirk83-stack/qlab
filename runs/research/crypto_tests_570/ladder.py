import numpy as np, pandas as pd
out = []; skip = False
for ln in open("src/research/crypto_exit_and_confirm_bid.py").read().split("\n"):
    if ln.startswith("print(") or ln.startswith("for nm"): skip = ln.startswith("for nm") and ln.rstrip().endswith(":"); continue
    if skip and ln.startswith((" ", "\t")): continue
    skip = False; out.append(ln)
exec("\n".join(out))
B = runE(lambda j, l: lad(j, l, "base"))[0]; X = runE(lambda j, l: lad(j, l, "X2"))[0]
assert (B.index == X.index).all(); D = pd.DataFrame({"base": B, "x2": X}); D["diff"] = D.x2 - D.base; mid = pd.Timestamp("2024-01-01", tz="UTC")
def dd(r): cs = r.cumsum(); return (cs - cs.cummax()).min()
for lab, m in (("to 2023", D.index < mid), ("2024-26", D.index >= mid), ("2025-26", D.index >= pd.Timestamp("2025-01-01", tz="UTC")), ("all", D.index == D.index)):
    d = D[m]; ch = d[d["diff"].abs() > 1e-9]
    print(f"{lab:8s} campaigns {len(d):4d} base {d.base.sum():+6.1f} x2 {d.x2.sum():+6.1f} | changed {len(ch):3d}: better {int((ch['diff'] > 0).sum()):3d} (+{ch['diff'][ch['diff'] > 0].sum():.1f}) worse {int((ch['diff'] < 0).sum()):3d} ({ch['diff'][ch['diff'] < 0].sum():.1f}) | worst fall base {dd(d.base):+.1f} x2 {dd(d.x2):+.1f}")
ch = D[(D.index >= mid) & (D["diff"].abs() > 1e-9)].round(2); print("\n2024-26 changed campaigns (% of one ladder budget):"); print(ch.to_string())
D.round(3).to_csv("runs/research/crypto_tests_570/ladder_campaigns.csv")
