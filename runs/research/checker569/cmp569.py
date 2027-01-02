import json, io, sys, pandas as pd, collections
CK = "/home/claude/qlab/runs/research/checker569/"
def L(v, mode="demo"):
    j = json.load(open(CK + f"rp_{v}_{mode}.json")); return j, pd.read_csv(io.StringIO(j["ledger"]))
jo, o = L("orig")
for v in sys.argv[1:]:
    j, t = L(v); b = t[t.book == "BRF"]; rest = t[t.book != "BRF"]
    print(f"== {v}: BRF trades {len(b)}  sum GBP {b.pnl_gbp.sum():+.2f}  win {100 * (b.pnl_gbp > 0).mean() if len(b) else 0:.0f}%  by market {b.market.value_counts().to_dict()}  by year {b.groupby(b.closed.str[:4]).size().to_dict()}  exits {b.why.str.replace(r'[0-9.£+-]+', '', regex=True).value_counts().to_dict()}")
    key = ["book", "market", "entered", "closed"]
    A = o.groupby(key).size(); B = rest.groupby(key).size(); only_o = A.index.difference(B.index); only_n = B.index.difference(A.index)
    print(f"   other books: orig {len(o)} trades GBP {o.pnl_gbp.sum():+.2f} | this version {len(rest)} trades GBP {rest.pnl_gbp.sum():+.2f} | trades only in orig {len(only_o)}, only in this version {len(only_n)}")
    if len(only_o): print("   lost by book:", collections.Counter(x[0] for x in only_o), " gained by book:", collections.Counter(x[0] for x in only_n))
    m = o.merge(rest, on=key, suffixes=("_o", "_n")); print(f"   matched trades with a different size: {int((m.size_o != m.size_n).sum())}, different exit level: {int(((m.exit_o - m.exit_n).abs() > 1e-6).sum())}")
    brf_skip = [x for x in j["log"] if x.startswith("SKIP BRF")]; print("   BRF refused:", collections.Counter(x.split(":")[1].strip()[:28] for x in brf_skip).most_common(4))
    oth = collections.Counter(); 
    print("   max shorts at once:", j["max_short"][0], j["max_short"][1], collections.Counter(b_ for b_, _ in j["max_short"][2]), "| max exposure x", j["max_expo"], "| exposure-cap skips", sum("exposure cap" in x for x in j["log"]), "v orig", sum("exposure cap" in x for x in jo["log"]))
