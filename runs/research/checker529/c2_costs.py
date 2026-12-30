"""Check 1b/2: (a) my logged no-cost replays against the proposer's files, row for row; (b) the same table after spread (IG 'hi' points) and
financing (policy rate + 2.5%) charged INSIDE the replay; (c) first-order dealing-time loss from c2_tod (2020-26 only)."""
import json, io, sys, pandas as pd, numpy as np
sys.dont_write_bytecode = True
from c1_table import load, stats
pd.set_option("display.width", 250)
rows = []
for per in sys.argv[1:]:
    for r in ("r2", "r3", "r4"):
        try:
            a = json.load(open(f"out/g_{r}_{per}.json")); b = json.load(open(f"proposal/out_{r}_{per}.json"))
            same = a["ledger"] == b["ledger"] and [tuple(x) for x in a["orders"]] == [tuple(x) for x in b["orders"]] and [tuple(x[:5]) for x in a["daylog"]] == [tuple(x) for x in b["daylog"]]
        except FileNotFoundError: same = None
        for tag in ("g", "c"):
            try: o, led, dl = load(f"out/{tag}_{r}_{per}.json")
            except FileNotFoundError: continue
            d = stats(o, led, dl); d = {"run": f"{per} {r} {'after costs' if tag == 'c' else 'no costs'}", **d, "fin_paid": o.get("fin_paid"), "same_as_proposer": same if tag == "g" else ""}
            d["offdays"] = len({k[0] for k in o["offdays"]["day"]}); rows.append(d)
T = pd.DataFrame(rows); print(T.drop(columns=["wy", "open_end", "orders", "noff_floor"]).to_string(index=False))
