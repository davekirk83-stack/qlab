"""Check 5 on the today-equivalent replays (replay529b: 395 pounds on 1 Jan of every year, IG minimum lots as big against the pot as they are today,
spread + financing charged inside): year by year result, lowest point in the year, floor days, refusals."""
import json, io, sys, collections, pandas as pd, numpy as np
sys.dont_write_bytecode = True
pd.set_option("display.width", 250)
def year_table(f):
    o = json.load(open(f)); d = pd.DataFrame(o["daylog"]); d[0] = pd.to_datetime(d[0]); d = d.set_index(0); pot = d[1].astype(float); cash = d[7].astype(float)
    rows = {}
    for y, g in pot.groupby(pot.index.year):
        start = 395.0; end = g.iloc[-1]; rows[y] = (round(end - start), round(g.min() - start), g.idxmin().strftime("%d%b"))
    led = pd.read_csv(io.StringIO(o["ledger"])); led = led[led.why != "RESET"]
    fl = sorted({k[0] for k in o["offdays"]["floor"]}); ds = sorted({k[0] for k in o["offdays"]["day"]})
    kept = [k for k in o["kept"] if "CLOSED" not in k[2] and "quiet" not in k[2]]
    c = collections.Counter("5x cap" if "exposure cap" in s else "index cap" if "equity-index" in s else "min lot over limit" if (s.startswith("fit:") or "is more than" in s or ("SKIP IBS" in s and "risks" in s)) else "day stop" if "day stop" in s else "floor" if "(floor)" in s else "loss limit" if "LOSS LIMIT" in s else None for _, _, s in kept); c.pop(None, None)
    ll = collections.Counter((k[0][:4], k[2].split()[0]) for k in kept if "LOSS LIMIT" in k[2])
    return rows, led, fl, ds, c, d, o, ll
for per in sys.argv[2:]:
    print(f"\n=========== today-equivalent account, {per}: profit in the year from 395 (lowest point in the year against 395)")
    res = {}
    for r in sys.argv[1].split(","):
        try: res[r] = year_table(f"out/t_{r}_{per}.json")
        except FileNotFoundError: pass
    ys = sorted(next(iter(res.values()))[0])
    print("year   " + "".join(f"{r:>24s}" for r in res))
    for y in ys: print(f"{y}   " + "".join(f"{res[r][0][y][0]:+8d} ({res[r][0][y][1]:+5d} {res[r][0][y][2]})  " for r in res))
    for r in res:
        rows, led, fl, ds, c, d, o, ll = res[r]; v = np.array([rows[y][0] for y in ys]); lo = np.array([rows[y][1] for y in ys]); x = d[2] / d[1]
        print(f"{r}: mean year {v.mean():+.0f} pounds ({100*v.mean()/395:+.1f}%), median {np.median(v):+.0f}, losing years {int((v<0).sum())} of {len(v)}, worst year {v.min():+.0f}, worst low in a year {lo.min():+.0f} (floor is -96 from 395 in the replay: 300); "
              f"floor reached on {len(fl)} days {fl[:1]}; day stop on {len(ds)} days; financing {o['fin_paid']:.0f}; peak exposure {x.max():.2f}x, median {x.median():.2f}x")
        print(f"     refusals: {dict(c)}; trades {len(led)}; by book: {led.groupby('book').pnl_gbp.sum().round(0).to_dict()}; by market: {led.groupby('market').pnl_gbp.sum().round(0).to_dict()}")
        if ll: print("     loss limits tripped (year, book: job runs refused):", dict(ll))
