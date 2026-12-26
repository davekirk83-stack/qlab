"""Checker 473: own recomputation of the add-rule numbers from the demo replay JSON ledgers. Reads only; writes nothing."""
import json, io, sys, re, collections
import pandas as pd, numpy as np
ROOT = "/home/claude/qlab"
LOCAL = {"US500": None}
src = open(ROOT + "/src/ig_daily_books.py").read()
LOCAL = eval(re.search(r"^LOCAL\s*=\s*(\{.*?\})", src, re.M | re.S).group(1))
def local(n):
    d = pd.read_csv(f"{ROOT}/data_daily/{LOCAL[n]}.csv", index_col=0); d.index = pd.to_datetime(d.index, utc=True).tz_convert(None).normalize()
    return d[~d.index.duplicated(keep="last")][["open", "high", "low", "close"]].astype(float)
J = {f: json.load(open(f"/home/claude/demo_{f}.json")) for f in ("on", "off")}
L = {f: pd.read_csv(io.StringIO(J[f]["ledger"]), parse_dates=["closed", "entered"]) for f in J}
print("ledger rows on/off", len(L["on"]), len(L["off"]), "| total pnl on £%.2f off £%.2f diff £%.2f" % (L["on"].pnl_gbp.sum(), L["off"].pnl_gbp.sum(), L["on"].pnl_gbp.sum() - L["off"].pnl_gbp.sum()))
on = L["on"]
# ---- identification 1 (requester's heuristic): same book/market/entered, entry lower than the group's highest entry
cand = on[on.book.isin(["RSI4L", "IBS"])].copy()
cand["pmax"] = cand.groupby(["book", "market", "entered"]).entry.transform("max")
heur = cand[cand.entry < cand.pmax - 1e-9].copy()
print("heuristic add rows:", heur.groupby("book").size().to_dict())
# ---- identification 2 (independent): the ADD lines the runner itself logged, matched on book, market, fill price and parent entry (1 dp)
logadds = []
for ln in open("/home/claude/demo_on.log"):
    m = re.search(r"ADD (IBS|RSI4L) (\w+): day \d(?: close)?,? ([\d.]+) below entry ([\d.]+)", ln)
    if m: logadds.append((m.group(1), m.group(2), float(m.group(3)), float(m.group(4))))
print("ADD lines in the runner log:", collections.Counter(a[0] for a in logadds))
# for RSI4L the logged number is b.close/k (== the open mid); for IBS it is the mid
hk = collections.Counter((r.book, r.market, round(r.entry, 1), round(r.pmax, 1)) for r in heur.itertuples())
lk = collections.Counter((a[0], a[1], round(a[2], 1), round(a[3], 1)) for a in logadds)
still_open = [p for p in J["on"]["open_at_end"] if p.get("is_add")]
print("log adds not matched by a heuristic ledger row:", sum((lk - hk).values()), list((lk - hk).items())[:5], "| heuristic rows with no log line:", sum((hk - lk).values()), list((hk - lk).items())[:5], "| adds still open at the end:", len(still_open))
# groups with >1 heuristic row per (book, market, entered): would mean an add was added to / duplicated
g = heur.groupby(["book", "market", "entered"]).size(); print("positions with more than one add row:", int((g > 1).sum()))
# any group where sizes look wrong: add size v parent remaining size
heur["ret"] = 100 * (heur.exit - heur.entry) / heur.entry
H = {n: local(n) for n in set(heur.market)}
def addday(r):
    idx = H[r.market].index; i = idx.searchsorted(r.entered)
    return idx[i + (4 if r.book == "RSI4L" else 2)]
heur["added"] = [addday(r) for r in heur.itertuples()]
# check against the orders list: a BUY with a stop LEVEL on that market that day in the right phase
O = pd.DataFrame(J["on"]["orders"], columns=["date", "phase", "market", "dir", "size", "sd", "sl"]); O["date"] = pd.to_datetime(O.date)
miss = 0
for r in heur.itertuples():
    o = O[(O.date == r.added) & (O.market == r.market) & (O.phase == ("open" if r.book == "RSI4L" else "close")) & (O["dir"] == "BUY") & O.sl.notna() & (abs(O["size"] - r.size) < 1e-9)]
    miss += len(o) == 0
print("add rows with no matching order on the expected add day (T+4 open RSI4L / T+2 close IBS):", miss)
def stats(x, lab):
    print(f"{lab}: n {len(x)}, mean {x.ret.mean():+.3f}%, median {x.ret.median():+.2f}%, won {100 * (x.ret > 0).mean():.0f}%, worst {x.ret.min():+.2f}%, best {x.ret.max():+.2f}%, IG-stopped {int(x.why.str.startswith('IG stop').sum())}, sum £{x.pnl_gbp.sum():+.2f}, t {x.ret.mean() / (x.ret.std() / np.sqrt(len(x))):.1f}, nights {((x.closed - x.added).dt.days).mean():.1f}")
for b in ("IBS", "RSI4L"):
    x = heur[heur.book == b]; stats(x, b + " adds")
    for mk, y in x.groupby("market"): print(f"     {mk}: n {len(y)} mean {y.ret.mean():+.2f}%")
    print("     by year:", {int(k): (len(v), round(v.ret.mean(), 2)) for k, v in x.groupby(x.closed.dt.year)})
    print("     exits:", x.why.str.replace(r"\d+ days", "N days", regex=True).value_counts().to_dict())
    print("     2019 only / 2020-26:", f"{x[x.added < '2020'].ret.mean():+.2f} (n {len(x[x.added < '2020'])}) / {x[x.added >= '2020'].ret.mean():+.2f} (n {len(x[x.added >= '2020'])})")
allm = heur.groupby(heur.closed.dt.to_period("M")).agg(ret=("ret", "sum"), gbp=("pnl_gbp", "sum"), n=("ret", "size"))
print("worst month, both sleeves (sum of % / £):", allm.ret.idxmin(), round(allm.ret.min(), 2), "%, n", int(allm.n[allm.ret.idxmin()]), "| by £:", allm.gbp.idxmin(), round(allm.gbp.min(), 2))
for b in ("IBS", "RSI4L"):
    a = heur[heur.book == b]; am = a.groupby(a.closed.dt.to_period("M")).ret.sum(); cs = a.sort_values("closed").ret.cumsum(); print(f"  {b}: worst month {am.idxmin()} {am.min():+.2f}%, sleeve sum {a.ret.sum():+.1f}%, worst drawdown of running sum {(cs - cs.cummax()).min():+.2f}%")
cs = heur.sort_values("closed").ret.cumsum(); print("  both: worst drawdown of the running sum %.2f%%" % (cs - cs.cummax()).min())
days = pd.bdate_range("2019-01-02", "2026-12-24"); n = pd.Series(0, index=days)
for r in heur.itertuples(): n.loc[r.added: r.closed - pd.Timedelta(days=1)] += 1     # held overnight from the add day to the day before the exit
print("adds open at once (nights): max", int(n.max()), "first on", n.idxmax().date(), "| share of days with any add open %.1f%%" % (100 * (n > 0).mean()), "| distribution", n.value_counts().sort_index().to_dict())
big = n[n == n.max()].index; print("  dates at the max:", [str(d.date()) for d in big[:8]])
for d0 in big[:1]:
    print(heur[(heur.added <= d0) & (heur.closed > d0)][["book", "market", "entered", "added", "closed", "entry", "exit", "ret", "pnl_gbp", "why"]].to_string())
# compare with the requester's csv
c = pd.read_csv(ROOT + "/runs/research/add_rule/adds_demo_replay_2019_2026.csv"); print("requester csv rows", len(c), c.groupby("book").ret.agg(["size", "mean", "min"]).round(3).to_dict("index"))
# ---- RSI4L: the 'below entry' test. In job_open k = b.close / mid, so b.close / k IS the open mid. Count how often 'yesterday's close < entry' (the registered wording) differs.
r4 = on[(on.book == "RSI4L")].copy(); r4["pmax"] = r4.groupby(["market", "entered"]).entry.transform("max"); par = r4[abs(r4.entry - r4.pmax) < 1e-9]
Hall = {n: local(n) for n in set(par.market)}
a = b_ = c_ = d_ = 0; rows = []
for r in par.itertuples():
    h = Hall[r.market]; idx = h.index; i = idx.searchsorted(r.entered)
    if i + 4 >= len(idx) or idx[i] != r.entered: continue
    t4 = idx[i + 4]
    if r.closed <= t4 and not (r.closed == t4 and str(r.why).startswith("IG stop") and False): 
        if r.closed < t4 or not str(r.why).startswith("IG stop"): continue       # gone before / at the T+4 open
        if h.open[t4] <= 0: continue
    c3, o4 = h.close.iloc[i + 3], h.open.iloc[i + 4]
    cl, op = c3 < r.entry, o4 < r.entry
    a += cl and op; b_ += cl and not op; c_ += (not cl) and op; d_ += (not cl) and (not op)
    if cl != op: rows.append((r.market, str(r.entered.date()), round(r.entry, 1), round(c3, 1), round(o4, 1), "close below, open above -> rule says add, code does not" if cl else "close above, open below -> code adds, rule says no"))
print(f"RSI4L parents alive at the T+4 open: day-3 close below entry & open below {a}; close below but open NOT below (rule adds, code skips) {b_}; close NOT below but open below (code adds, rule would not) {c_}; neither {d_}")
for x in rows[:12]: print("    ", x)
# ---- IBS: registered rule says the add follows the half-out if it has not happened yet; code holds the add whole. Value the difference.
ib = on[on.book == "IBS"].copy(); ib["pmax"] = ib.groupby(["market", "entered"]).entry.transform("max")
ia = heur[heur.book == "IBS"]; alt = []; nlate = 0
for r in ia.itertuples():
    sib = ib[(ib.market == r.market) & (ib.entered == r.entered) & (abs(ib.entry - ib.pmax) < 1e-9)]
    ho = sib[sib.why.str.startswith("half out") & (sib.closed > r.added)]
    if len(ho): nlate += 1; alt.append(0.5 * r.ret + 0.5 * 100 * (ho.exit.iloc[0] - r.entry) / r.entry)
    else: alt.append(r.ret)
alt = np.array(alt); print(f"IBS adds whose parent was halved AFTER the add went on: {nlate} of {len(ia)}; add mean as coded {ia.ret.mean():+.3f}%, if the add were halved with the parent (registered wording) {alt.mean():+.3f}%, won {100 * (alt > 0).mean():.0f}%, worst {alt.min():+.2f}%")
# IBS adds placed on a parent already halved / halved the same day: add size v parent rows
# ---- exposure: largest notional / equity in the on-run cannot be rebuilt from the ledger alone; report the largest add stake against the parent stake instead
chk = heur.merge(cand[abs(cand.entry - cand.pmax) < 1e-9].groupby(["book", "market", "entered"])["size"].agg(psum="sum", pmin="min", pn="size").reset_index(), on=["book", "market", "entered"])
print("add size v parent rows: equal to a parent row size in", int(((abs(chk["size"] - chk.pmin) < 1e-9) | (abs(chk["size"] - chk.psum) < 1e-9)).sum()), "of", len(chk), "| add bigger than the parent's whole stake:", int((chk["size"] > chk.psum + 1e-9).sum()))
# spread cost per add: one full spread per round trip (half in, half out against mid)
SP = {"US500": 0.4, "NQ": 1.0, "WALLST": 2.4, "DAX": 1.4, "FTSE": 1.0, "GOLD": 0.3}
heur["sp"] = [100 * SP.get(r.market, np.nan) / r.entry for r in heur.itertuples()]
print("spread cost per add (pct of price, one full IG in-hours spread", SP, "):", heur.groupby("market").sp.mean().round(4).to_dict(), "| by book:", heur.groupby("book").sp.mean().round(4).to_dict())
print("markets of adds:", heur.groupby(["book", "market"]).size().to_dict())
bad = chk[~((abs(chk["size"] - chk.pmin) < 1e-9) | (abs(chk["size"] - chk.psum) < 1e-9))]; print(bad[["book", "market", "entered", "size", "psum", "pmin", "pn"]].to_string())
# value of the open-v-close mismatch on RSI4L
mm = {(x[0], x[1]): x[5][:11] for x in rows}
hx = heur[heur.book == "RSI4L"].assign(tag=[mm.get((r.market, str(r.entered.date())), "agree") for r in heur[heur.book == "RSI4L"].itertuples()])
print("RSI4L adds by agreement with the registered close test:", hx.groupby("tag").ret.agg(["size", "mean"]).round(2).to_dict("index"))
miss9 = []
for x in rows:
    if x[5].startswith("close below"):
        pr = par[(par.market == x[0]) & (par.entered == x[1])].iloc[0]; h = Hall[x[0]]; i = h.index.searchsorted(pr.entered); o4 = h.open.iloc[i + 4]; miss9.append(100 * (pr.exit - o4) / o4)
print("the adds the registered rule would have taken and the code skipped: n", len(miss9), "mean %+.2f%%" % np.mean(miss9), [round(v, 2) for v in miss9])
heur.to_csv(ROOT + "/runs/research/checker473/adds_checker473.csv", index=False)
