import json, collections, re
S = "/tmp/claude-0/-home-claude/6103913e-5d93-5930-ba67-b97312457994/scratchpad/"
a = json.load(open(S + "before-demo.json")); b = json.load(open(S + "after-demo.json"))
def opens(j): return collections.Counter(re.sub("SHORT ", "", x).split()[1] for x in j["log"] if x.startswith("OPEN"))
def skips(j): return collections.Counter((x.split()[1], "index-risk" if "equity-index" in x else "one-US" if "one US" in x else "exposure" if "exposure" in x else "other") for x in j["log"] if x.startswith("SKIP"))
oa, ob = opens(a), opens(b); print("opens per book before -> after"); [print(f"  {k:6s} {oa.get(k,0):4d} -> {ob.get(k,0):4d}") for k in sorted(set(oa) | set(ob))]
sa, sb = skips(a), skips(b); print("skips (book, reason) before -> after"); [print(f"  {str(k):28s} {sa.get(k,0):4d} -> {sb.get(k,0):4d}") for k in sorted(set(sa) | set(sb)) if sa.get(k,0) != sb.get(k,0)]
