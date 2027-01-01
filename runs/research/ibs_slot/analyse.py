import json, io, sys, os, numpy as np, pandas as pd
B = "runs/research/ibs_slot/out/"
def load(n):
    o = json.load(open(B + n + ".json")); led = pd.read_csv(io.StringIO(o["ledger"])); led = led[led.why != "RESET"].copy(); led["book"] = led.book.str.rstrip("+"); led["yr"] = pd.to_datetime(led.closed).dt.year
    dl = pd.DataFrame(o["daylog"], columns=["date", "pot", "ntl", "npos", "nidx", "ntl_mk", "risk", "cash"]); dl["date"] = pd.to_datetime(dl.date); dl = dl.set_index("date")
    pnl = dl.pot.diff() - dl.cash; pnl.iloc[0] = dl.pot.iloc[0] - o["start"] - dl.cash.iloc[0]; return o, led, dl, pnl
def fall(p): cs = p.cumsum(); return float((cs - cs.cummax()).min())
names = [n for n in ("ORIG", "DROP", "PRIO", "S15", "S15PRIO") if os.path.exists(B + n + ".json")]; D = {n: load(n) for n in names}; p0 = D["ORIG"][3]; y0 = p0.groupby(p0.index.year).sum(); ny = len(y0); rows = []
for n in names:
    o, led, dl, pnl = D[n]; by = pnl.groupby(pnl.index.year).sum(); d = by - y0; r12 = pnl.rolling(252).sum().min(); ibs = led[led.book == "IBS"].groupby("market").pnl_gbp.agg(["count", "sum"]); bk = (led.groupby("book").pnl_gbp.sum() / ny).round(2).to_dict()
    tr = led.groupby(["book", "market", "entered"]).pnl_gbp.sum()
    print(f"\n=== {n}: whole book £{by.mean():+.2f} a year | v now {d.mean():+.2f} (t {d.mean()/(d.std()/ny**.5) if d.std()>0 else 0:+.1f}; better {int((d>0.005).sum())} / worse {int((d<-0.005).sum())}) | 2010-18 {d[d.index<=2018].mean():+.2f} / 2019-26 {d[d.index>2018].mean():+.2f} | worst year {by.min():+.2f} ({by.idxmin()}) | worst fall in a year {min(fall(g) for _, g in pnl.groupby(pnl.index.year)):+.2f} | worst 12 months {r12:+.2f} | peak exposure {(dl.ntl/dl.pot).max():.2f}x | trades {len(tr)} won {(tr>0).mean():.0%}")
    print("   IBS by market (rows, £ total):", {k: (int(v['count']), round(v['sum'], 1)) for k, v in ibs.iterrows()}, "| books £ a year:", bk)
    print("   by year v now:", " ".join(f"{y%100:02d}:{v:+.0f}" for y, v in d.items()))
