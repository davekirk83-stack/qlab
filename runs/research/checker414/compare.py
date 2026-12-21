import json, sys, collections
S = "/tmp/claude-0/-home-claude/6103913e-5d93-5930-ba67-b97312457994/scratchpad/"
for mode in ("live", "livebig"):
    a = open(S + f"before-{mode}.json").read(); b = open(S + f"after-{mode}.json").read()
    ja = json.loads(a); print(mode, "files byte-identical:", a == b, "| orders", sum(r[0] == "ORDER" for r in ja["rec"]), "closes", sum(r[0] == "CLOSE" for r in ja["rec"]), "log lines", len(ja["log"]),
          "| REGIME days", sum("REGIME" in x for x in ja["log"]), "| SANTA opens", sum("OPEN SANTA" in x for x in ja["log"]), "| ledger books", dict(collections.Counter(l.split(",")[1] for l in ja["ledger"].splitlines()[1:])))
a = json.load(open(S + "before-demo.json")); b = json.load(open(S + "after-demo.json"))
la = collections.Counter(a["log"]); lb = collections.Counter(b["log"])
print("demo: log lines only AFTER:", sum((lb - la).values()), " only BEFORE:", sum((la - lb).values()))
r4 = [x for x in b["log"] if "RSI4D" in x]
print("RSI4D lines:", len(r4)); c = collections.Counter((x.split()[0], x.split()[1] if x.split()[0] != "OPEN" else "") for x in r4); print(c)
for x in r4[:60]: print("  ", x)
print("ledger RSI4D:"); [print("  ", l) for l in b["ledger"].splitlines() if ",RSI4D," in l]
