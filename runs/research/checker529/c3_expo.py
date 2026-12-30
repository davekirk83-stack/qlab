"""Check 3: exposure. From my logged replays: ratio straight after every accepted order, days over 5x at the close, refusals by the 5x cap."""
import json, sys, collections, pandas as pd, numpy as np
sys.dont_write_bytecode = True
for f in sys.argv[1:]:
    o = json.load(open(f)); d = pd.DataFrame(o["daylog"]); x = d[2] / d[1]
    px = pd.DataFrame(o["postx"], columns=["date", "job", "mkt", "size", "ntl", "pot", "pot_job"]); px["x_now"] = px.ntl / px.pot; px["x_job"] = px.ntl / px.pot_job
    kept = [k for k in o["kept"] if "CLOSED" not in k[2] and "quiet Monday" not in k[2]]
    cat = collections.Counter()
    for dt_, job, s in kept:
        if "exposure cap" in s: cat["5x exposure cap"] += 1
        elif "equity-index risk" in s: cat["index risk cap"] += 1
        elif "one US index" in s: cat["one US index at a time"] += 1
        elif s.startswith("fit:") or "is more than" in s or ("SKIP IBS" in s and "risks" in s): cat["minimum stake over the risk limit"] += 1
        elif "day stop" in s: cat["day stop"] += 1
        elif "floor" in s: cat["floor"] += 1
        elif "trades only" in s: cat["book not allowed on this market"] += 1
        elif "LOSS LIMIT" in s: cat["book loss limit"] += 1
        elif "TPS" in s: cat["TPS stopped/other"] += 1
        else: cat["other: " + s[:40]] += 1
    print(f"\n{f.split('/')[-1]}: peak at the close {x.max():.2f}x on {d[0][x.idxmax()]}; days over 5x at the close {int((x>5).sum())}; orders {len(px)}")
    print(f"   straight after an order: max {px.x_now.max():.2f}x of the pot at that moment (max against the pot the runner used {px.x_job.max():.2f}x); orders that left it over 5x: {int((px.x_now>5).sum())} (over 5x on the runner's own pot: {int((px.x_job>5.0001).sum())})")
    print("   refusals:", dict(cat.most_common()))
    ds = sorted({k[0] for k in o["offdays"]["day"]}); print(f"   day stop: {len(o['offdays']['day'])} job runs on {len(ds)} days; entries it refused: {cat['day stop']}; floor job runs {len(o['offdays']['floor'])}")
    ex = [k for k in kept if "exposure cap" in k[2]]; print("   5x refusals by book/market:", dict(collections.Counter(" ".join(k[2].split(":")[0].split()[1:3]) for k in ex).most_common(12)), "years:", dict(collections.Counter(k[0][:4] for k in ex)))
    dsk = [k for k in kept if "day stop" in k[2]]; print("   day-stop refusals by book:", dict(collections.Counter(k[2].split()[1] for k in dsk)))
    if "-v" in sys.argv[0:1] or f.endswith("g_r4_2019_26.json"):
        for i in d.index[x > 4.9]:
            print("     ", d[0][i], f"pot {d[1][i]:.0f} notional(entry) {d[2][i]:.0f} = {x[i]:.2f}x, positions {d[3][i]}, prev day pot {d[1][i-1]:.0f} notional {d[2][i-1]:.0f} = {d[2][i-1]/d[1][i-1]:.2f}x")
        print(px[px.x_now > 4.8].to_string())
