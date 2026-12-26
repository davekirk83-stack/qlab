"""Checker 467: independent check of doc 466/467 (daily books record, time stop, add-to-losers lead). Own code; does not import src/research/daily_time_stop.py.
Inputs: runs/research/daily_books_ledger_2010_2026.csv (the claim's ledger), this folder's ledger_base_repro.csv.gz (my re-run of the checker428 harness),
ledger_stops.csv.gz (my replay with the runner's stops enforced, replay_stops.py), jobpx.csv.gz (prices at the real job times from 1-minute data, jobpx.py).
Output: analysis_out.txt in this folder."""
import os, sys, json, importlib.util, tempfile, io
sys.dont_write_bytecode = True
import numpy as np, pandas as pd
ROOT = "/home/claude/qlab"; HERE = ROOT + "/runs/research/checker467"; os.chdir(ROOT)
os.environ["IG_MODE"] = "demo"; os.environ["QLAB_ROOT"] = ROOT; os.environ["IG_OUT"] = tempfile.mkdtemp(prefix="c467a_")
spec = importlib.util.spec_from_file_location("m", ROOT + "/src/ig_daily_books.py"); m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
H = {n: m.local(n) for n in m.MKT}
OUT = []
def P(*a):
    s = " ".join(str(x) for x in a); print(s, flush=True); OUT.append(s)
ff = pd.read_csv("data_risk/FEDFUNDS.csv"); ff.columns = ["d", "ff"]; ff["d"] = pd.to_datetime(ff.d); ff = ff.set_index("d").ff
OPEN_BOOKS = ("RSI4", "RSI4L", "TPS"); DIP = ("IBS", "RSI4L", "RSI4", "TPS")
SPREAD_LO = {"US500": 0.4, "NQ": 1.0, "WALLST": 2.4, "DAX": 1.4, "FTSE": 1.0, "GOLD": 0.3}
SPREAD_HI = {"US500": 0.6, "NQ": 2.0, "WALLST": 2.4, "DAX": 2.0, "FTSE": 1.0, "GOLD": 0.5}

def load(path):
    T = pd.read_csv(path, parse_dates=["closed", "entered"])
    T["pct_led"] = 100 * T.pnl_gbp / (T["size"] * T.entry); T["pct"] = 100 * (T.exit / T.entry - 1)
    T["nights"] = (T.closed - T.entered).dt.days; T["rate"] = [(float(ff.asof(d)) + 2.5) / 365 for d in T.entered]
    T["fin"] = T.rate * T.nights; T["net"] = T.pct - T.fin
    T["sp_lo"] = 100 * T.market.map(SPREAD_LO) / T.entry; T["sp_hi"] = 100 * T.market.map(SPREAD_HI) / T.entry
    T["i0"] = [H[k].index.get_loc(d) if d in H[k].index else -1 for k, d in zip(T.market, T.entered)]
    T["i1"] = [H[k].index.get_loc(d) if d in H[k].index else -1 for k, d in zip(T.market, T.closed)]
    T["emon"] = T.entered.dt.to_period("M").astype(str); T["y"] = T.closed.dt.year
    return T
def tstat(x):
    x = np.asarray(x, float); return x.mean() / x.std(ddof=1) * len(x) ** .5 if len(x) > 2 and x.std() > 0 else np.nan
def tclust(x, g):
    """cluster-robust t of the mean: clusters g (e.g. entry month, across all markets and books)."""
    x = np.asarray(x, float); mu = x.mean(); e = pd.Series(x - mu).groupby(np.asarray(g)).sum().values; G = len(e)
    if G < 3: return np.nan
    return mu / (np.sqrt((e ** 2).sum() * G / (G - 1)) / len(x))
def maxdd(x):
    c = np.cumsum(np.asarray(x, float)); return float((c - np.maximum.accumulate(np.maximum(c, 0))).min()) if len(c) else 0.0

T = load("runs/research/daily_books_ledger_2010_2026.csv")
P("=" * 20, "0. REPRODUCTION OF THE LEDGER")
try:
    Bz = load(HERE + "/ledger_base_repro.csv.gz"); k = ["closed", "book", "market", "entered", "entry", "exit", "size", "pnl_gbp", "days", "why"]
    same = len(Bz) == len(T) and (Bz[k].astype(str).values == T[k].astype(str).values).all()
    P(f"my re-run of the checker428 harness (after, livebig, 2010-01-04..2026-12-24): {len(Bz)} rows v saved ledger {len(T)} rows; identical row for row: {same}")
except Exception as e: P("base re-run not available:", e)

P("\n" + "=" * 20, "1. THE % PER TRADE DEFINITION, DOUBLE COUNTING, DIRECTION")
P(f"rows {len(T)}; pnl/(size*entry) v exit/entry-1: max abs difference {abs(T.pct_led - T.pct).max():.3f}% points, mean difference {(T.pct_led - T.pct).mean():+.4f} (difference = pnl rounded to 1p on small stakes)")
P(f"exact duplicate rows: {T.duplicated(['closed', 'book', 'market', 'entered', 'entry', 'exit', 'size']).sum()}; entry or exit date not a bar in that market's data: {((T.i0 < 0) | (T.i1 < 0)).sum()}")
# fills against the data
T["px_e"] = [H[k].open.iloc[i] if b in OPEN_BOOKS else H[k].close.iloc[i] for k, i, b in zip(T.market, T.i0, T.book)]
T["px_x"] = [H[k].open.iloc[i] if b in OPEN_BOOKS else H[k].close.iloc[i] for k, i, b in zip(T.market, T.i1, T.book)]
P(f"entry price = that day's OPEN in the data for RSI4/RSI4L/TPS and that day's CLOSE for IBS/CON/TT/TOM/SANTA: worst mismatch {100 * abs(T.entry / T.px_e - 1).max():.4f}%; exits likewise: {100 * abs(T.exit / T.px_x - 1).max():.4f}%  -> fills are at the bar price itself, NO spread in the ledger")
ib = T[T.book == "IBS"]; ep = ib.groupby(["market", "entered"]);
P(f"IBS: {len(ib)} ledger rows = {ep.ngroups} real trades; {int((ib.why.str.startswith('half')).sum())} rows are the first half of a trade sold at the first up close (the second half is a separate row).")
ibe = ep.apply(lambda g: pd.Series({"net": np.average(g.net, weights=g["size"]), "pct": np.average(g.pct, weights=g["size"]), "closed": g.closed.max(), "emon": g.emon.iloc[0]}), include_groups=False).reset_index()
P(f"   per row: gross {ib.pct.mean():+.3f}% net {ib.net.mean():+.3f}% t {tstat(ib.net):+.1f} (n {len(ib)});  per real trade (halves weighted by size): gross {ibe.pct.mean():+.3f}% net {ibe.net.mean():+.3f}% t {tstat(ibe.net):+.1f} (n {len(ibe)})")
tp = T[T.book == "TPS"]; te = tp.groupby(["market", "closed"])
tpe = te.apply(lambda g: pd.Series({"legs": len(g), "pct_w": np.average(g.pct, weights=g["size"]), "net_w": np.average(g.net, weights=g["size"]), "net_eq": g.net.mean(), "emon": g.emon.iloc[0], "units": g["size"].sum() / g["size"].min()}), include_groups=False).reset_index()
P(f"TPS: {len(tp)} rows are ladder LEGS in {len(tpe)} episodes (legs per episode: {tpe.legs.value_counts().sort_index().to_dict()}). per leg: net {tp.net.mean():+.3f}% t {tstat(tp.net):+.1f};")
P(f"   per episode, legs weighted by stake (what the money did per pound of ladder): net {tpe.net_w.mean():+.3f}% t {tstat(tpe.net_w):+.1f} (n {len(tpe)}); stake-weighted over all legs: {np.average(tp.net, weights=tp['size'] * tp.entry):+.3f}%")
r4 = T[T.book == "RSI4"].merge(T[T.book == "RSI4L"][["market", "entered"]].drop_duplicates(), on=["market", "entered"], how="left", indicator=True)
P(f"RSI4 trades entered the same day in the same market as an RSI4L trade: {(r4._merge == 'both').sum()} of {len(r4)} (RSI4 < 25 is a subset of RSI4L < 35: mostly the same position twice)")

P("\n" + "=" * 20, "A. RECORD BY BOOK (gross = exit/entry-1, no spread; net = after financing (FEDFUNDS at entry + 2.5)/365 per night)")
P("book    n     gross   net    t(net) t clustered by entry month | spread low / high (% of price, per round trip) | net after spread low / high | 2010-18 / 2019-26 after low spread")
for b, g in T.groupby("book"):
    a, c = g[g.entered < "2019"], g[g.entered >= "2019"]
    P(f"{b:6s} {len(g):5d} {g.pct.mean():+.3f} {g.net.mean():+.3f} {tstat(g.net):+5.1f} {tclust(g.net, g.emon):+5.1f} | {g.sp_lo.mean():.3f} / {g.sp_hi.mean():.3f} | {(g.net - g.sp_lo).mean():+.3f} (t cl {tclust(g.net - g.sp_lo, g.emon):+.1f}) / {(g.net - g.sp_hi).mean():+.3f} | {(a.net - a.sp_lo).mean():+.3f} / {(c.net - c.sp_lo).mean():+.3f}")
yr = T.groupby("y").net.sum(); yr2 = (T.net - T.sp_lo).groupby(T.y).sum(); yr3 = (T.net - T.sp_hi).groupby(T.y).sum()
P(f"all books, net % summed by year (no spread): {yr.round(0).to_dict()} -> positive {int((yr > 0).sum())} of {len(yr)}")
P(f"   after low spread: positive {int((yr2 > 0).sum())} of {len(yr2)}, negative years {yr2[yr2 < 0].round(0).to_dict()}; after high spread: positive {int((yr3 > 0).sum())} of {len(yr3)}, negative {yr3[yr3 < 0].round(0).to_dict()}")
P("spread cost by market, % of price at the entries actually taken (low set): " + "; ".join(f"{k} {g.sp_lo.mean():.3f} (2010-14 {g[g.y < 2015].sp_lo.mean():.3f}, 2022-26 {g[g.y >= 2022].sp_lo.mean():.3f})" for k, g in T.groupby("market")))

P("\n" + "=" * 20, "2. WHAT PRICE THE REPLAY FILLS AT v WHAT LIVE GETS")
for n in m.MKT:
    d = H[n][H[n].index >= "2010"]; st = (d.open - d.close.shift()).abs() < 1e-6 * d.close; gap = 100 * (d.open / d.close.shift() - 1)
    P(f"{n:6s} data 'open' identical to the previous close on {100 * st.mean():.0f}% of days (2010-14 {100 * st[:'2014'].mean():.0f}%, 2020-26 {100 * st['2020':].mean():.0f}%); median |overnight gap| {gap.abs().median():.2f}%")
try:
    J = pd.read_csv(HERE + "/jobpx.csv.gz", parse_dates=["date"]).set_index(["market", "date"])
    def jp(mk, d, col):
        try: return float(J.at[(mk, d), col])
        except KeyError: return np.nan
    T["je"] = [jp(k, d, "p_open_job" if b in OPEN_BOOKS else "p_close_job") for k, d, b in zip(T.market, T.entered, T.book)]
    T["jx"] = [jp(k, d, "p_open_job" if b in OPEN_BOOKS else "p_close_job") for k, d, b in zip(T.market, T.closed, T.book)]
    T["real"] = 100 * (T.jx / T.je - 1); R = T.dropna(subset=["real"]); R = R[R.entered >= "2020-01-02"]
    P("Re-priced at the times the runner really trades (1-minute index data 2020-01..2026-11: 08:05 London / 09:35 New York for the open jobs, 16:10 London / 15:40 New York for the close jobs); same trades, same dates, gross:")
    P("book    n    ledger   real-time  difference (t of the difference)   by market: difference")
    for b, g in R.groupby("book"):
        dlt = g.real - g.pct
        P(f"{b:6s} {len(g):4d} {g.pct.mean():+.3f}  {g.real.mean():+.3f}   {dlt.mean():+.3f} (t {tstat(dlt):+.1f})   " + "; ".join(f"{k} n{len(x)} {(x.real - x.pct).mean():+.2f}" for k, x in g.groupby("market")))
    T["adj"] = T.book.map(R.groupby("book").apply(lambda g: (g.real - g.pct).mean(), include_groups=False)); T["adj_m"] = [R[(R.book == b) & (R.market == k)].pipe(lambda x: (x.real - x.pct).mean() if len(x) >= 10 else np.nan) for b, k in zip(T.book, T.market)]
except Exception as e: P("job-time prices not available:", repr(e)); J = None

P("\n" + "=" * 20, "3. STOPS: the checker428 harness never triggers the runner's protective stops. My replay with them enforced (replay_stops.py):")
try:
    S = load(HERE + "/ledger_stops.csv.gz"); S["stopped"] = S.why.str.startswith("IG stop")
    P("book    n(no stops) net    worst  | n(stops) net    t     t cl   worst  stopped  avg of stopped | 2010-18 / 2019-26 net with stops | drawdown (sum of net %) no stops / stops")
    for b in sorted(T.book.unique()):
        g, h = T[T.book == b].sort_values("closed"), S[S.book == b].sort_values("closed"); a, c = h[h.entered < "2019"], h[h.entered >= "2019"]
        P(f"{b:6s} {len(g):5d} {g.net.mean():+.3f} {g.net.min():+6.1f} | {len(h):5d} {h.net.mean():+.3f} {tstat(h.net):+5.1f} {tclust(h.net, h.emon):+5.1f} {h.net.min():+6.1f} {int(h.stopped.sum()):4d} {h[h.stopped].net.mean() if h.stopped.any() else 0:+.2f} | {a.net.mean():+.3f} / {c.net.mean():+.3f} | {maxdd(g.net):+.0f} / {maxdd(h.net):+.0f}   sum {g.net.sum():+.0f} / {h.net.sum():+.0f}")
    ys = S.groupby("y").net.sum(); ys2 = (S.net - S.sp_lo).groupby(S.y).sum()
    P(f"with stops, all books net % by year: {ys.round(0).to_dict()} -> positive {int((ys > 0).sum())} of {len(ys)}; after low spread positive {int((ys2 > 0).sum())} of {len(ys2)}, negative {ys2[ys2 < 0].round(0).to_dict()}")
except Exception as e: P("stops replay not available:", repr(e)); S = None

# ------------------------------------------------------------------ B and C
def remaining(L, ks=range(1, 10)):
    rows = []
    for r in L[L.book.isin(DIP)].itertuples():
        h = H[r.market]; op = r.book in OPEN_BOOKS
        for k in ks:
            ik = r.i0 + k
            if not ik < r.i1: continue          # still open strictly after the close of day k: the exit (open or close of day i1) comes later
            dk = h.index[ik]; pk = float(h.close.iloc[ik]); nights = (r.closed - dk).days
            known = op and r.i1 == ik + 1         # open books: the exit at the next open was already decided by this very close
            o1 = float(h.open.iloc[ik + 1]); n1 = (r.closed - h.index[ik + 1]).days
            rows.append(dict(book=r.book, market=r.market, entered=r.entered, closed=r.closed, k=k, dk=dk, rem=100 * (r.exit / pk - 1) - r.rate * nights, sofar=100 * (pk / r.entry - 1),
                             known=known, rem_o=(100 * (r.exit / o1 - 1) - r.rate * n1) if r.i1 > ik + 1 or not op else np.nan, sofar_o=100 * (o1 / r.entry - 1),
                             size=r.size, why=r.why, fin_k=r.rate * nights, emon=r.emon, sp=100 * {**SPREAD_LO}[r.market] / pk, net=r.net, wk=str(r.market) + dk.strftime("%G-%V")))
    return pd.DataFrame(rows)
D = remaining(T)
P("\n" + "=" * 20, "B. STILL OPEN AFTER THE CLOSE OF DAY k (entry day = day 0): return from that close to the actual exit, net of financing, no spread")
P("day counting checked: RSI4/RSI4L/TPS enter at the OPEN of day 0, so day k's close is the (k+1)th close held; IBS enters AT the close of day 0, so day k's close is k closes later. 'Still open' = exit bar strictly later than day k.")
P("book   k    n    remaining  t    t cl(month) | 2010-18 (n)   2019-26 (n) | losing then: n  rem   | in profit: n  rem  | loss-profit diff (Welch t) | exit already decided at that close: n (their rem)")
for b in DIP:
    for k in (2, 3, 4, 5, 7):
        x = D[(D.book == b) & (D.k == k)]
        if len(x) < 30: continue
        a, c = x[x.entered < "2019"], x[x.entered >= "2019"]; lo, hi = x[x.sofar < 0], x[x.sofar >= 0]
        w = (lo.rem.mean() - hi.rem.mean()) / np.sqrt(lo.rem.var() / len(lo) + hi.rem.var() / max(len(hi), 1)) if len(hi) > 2 else np.nan
        P(f"{b:6s} {k}  {len(x):4d}  {x.rem.mean():+.2f}  {tstat(x.rem):+5.1f} {tclust(x.rem, x.emon):+5.1f} | {a.rem.mean():+.2f} ({len(a)})  {c.rem.mean():+.2f} ({len(c)}) | {len(lo):4d} {lo.rem.mean():+.2f} | {len(hi):4d} {hi.rem.mean():+.2f} | {lo.rem.mean() - hi.rem.mean():+.2f} ({w:+.1f}) | {int(x.known.sum())} ({x[x.known].rem.mean() if x.known.any() else 0:+.2f})")

def addrows(D, b, k, col="rem", state="sofar"):
    x = D[(D.book == b) & (D.k == k) & (D[state] < 0)].dropna(subset=[col]).copy(); x["r"] = x[col]; return x
def episodes(x):
    """one observation per real position: IBS halves merged (weighted by stake), TPS legs of one ladder merged (weighted by stake) when their add falls on the same day."""
    if not len(x): return x
    key = ["market", "entered"] if x.book.iloc[0] == "IBS" else ["market", "closed"]
    x = x.assign(w=x["size"], rw=x.r * x["size"], c2=x.closed, e2=x.entered)
    e = x.groupby(key).agg(rw=("rw", "sum"), w=("w", "sum"), emon=("emon", "first"), wk=("wk", "first"), dk=("dk", "min"), c2=("c2", "max"), e2=("e2", "min"), n_rows=("r", "size")).reset_index(drop=True)
    e["r"] = e.rw / e.w; return e.rename(columns={"c2": "closed", "e2": "entered"})
CELLS = [("RSI4L", 3), ("RSI4L", 4), ("IBS", 2), ("IBS", 3), ("TPS", 3)]
P("\n" + "=" * 20, "C. ADD ONE UNIT AT THE CLOSE OF DAY k IF THE TRADE SHOWS A LOSS; result = remaining return to the trade's own exit, net of financing")
P("cell        n    each   t     won  2010-18 2019-26 | t clustered: entry month / market-week | per real position: n  each  t  | after the add's own spread (low) | worst")
for b, k in CELLS:
    x = addrows(D, b, k); a, c = x[x.entered < "2019"], x[x.entered >= "2019"]; e = episodes(x)
    P(f"{b:5s} day {k} {len(x):4d} {x.r.mean():+.2f} {tstat(x.r):+5.1f} {100 * (x.r > 0).mean():3.0f}% {a.r.mean():+.2f}  {c.r.mean():+.2f}  | {tclust(x.r, x.emon):+.1f} / {tclust(x.r, x.wk):+.1f} | {len(e):4d} {e.r.mean():+.2f} {tstat(e.r):+.1f} (cl month {tclust(e.r, e.emon):+.1f}) | {(x.r - x.sp).mean():+.2f} | {x.r.min():+.1f}")
P("\nAll (book, k) cells k=1..7 with at least 20 adds in each half (this is the family the lead was picked from):")
tot = pos = 0; line = []
for b in DIP:
    for k in range(1, 8):
        x = addrows(D, b, k); a, c = x[x.entered < "2019"], x[x.entered >= "2019"]
        if len(a) < 20 or len(c) < 20: continue
        tot += 1; ok = a.r.mean() > 0 and c.r.mean() > 0; pos += ok; line.append(f"{b} d{k} n{len(x)} {a.r.mean():+.2f}/{c.r.mean():+.2f}{'' if ok else ' X'}")
P("; ".join(line)); P(f"positive in BOTH halves: {pos} of {tot} cells")
P("\nIs the add better than plain extra size? per unit, net:")
for b, k in CELLS:
    x = addrows(D, b, k); g = T[T.book == b]; alls = D[(D.book == b) & (D.k == k)]
    nx = (x.closed - x.dk).dt.days.mean()
    P(f"{b:5s} day {k}: add {x.r.mean():+.2f}% (sd {x.r.std():.2f}, {nx:.1f} nights, {x.r.mean() / nx:+.3f}%/night) v the book's own trade {g.net.mean():+.2f}% (sd {g.net.std():.2f}, {g.nights.mean():.1f} nights, {g.net.mean() / g.nights.mean():+.3f}%/night) v any trade still open at day {k} {alls.rem.mean():+.2f}% | mean/sd: add {x.r.mean() / x.r.std():+.2f} book {g.net.mean() / g.net.std():+.2f}")
def sleeve(Dx, Lx, label):
    P(f"\nAdd sleeve alone and book + add, {label} (net %, summed in order of exit date; drawdown = worst peak-to-trough of the running sum):")
    for b, k in CELLS:
        x = addrows(Dx, b, k).sort_values("closed"); g = Lx[Lx.book == b].sort_values("closed")
        both = pd.concat([g[["closed", "net"]].rename(columns={"net": "r"}), x[["closed", "r"]]]).sort_values("closed", kind="stable")
        am, ay = x.groupby(x.closed.dt.to_period("M")).r.sum(), x.groupby(x.closed.dt.year).r.sum(); bm, by = both.groupby(both.closed.dt.to_period("M")).r.sum(), both.groupby(both.closed.dt.year).r.sum()
        gm, gy = g.groupby(g.closed.dt.to_period("M")).net.sum(), g.groupby(g.closed.dt.year).net.sum()
        P(f"{b:5s} day {k}: ADD alone sum {x.r.sum():+.0f}, worst month {am.idxmin()} {am.min():+.1f}, worst year {ay.idxmin()} {ay.min():+.1f}, losing years {int((ay < 0).sum())}, drawdown {maxdd(x.r):+.1f} | BOOK alone sum {g.net.sum():+.0f}, worst month {gm.idxmin()} {gm.min():+.1f}, worst year {gy.idxmin()} {gy.min():+.1f}, losing years {int((gy < 0).sum())}, drawdown {maxdd(g.net):+.1f} | BOOK+ADD sum {both.r.sum():+.0f}, worst month {bm.idxmin()} {bm.min():+.1f}, worst year {by.idxmin()} {by.min():+.1f}, losing years {int((by < 0).sum())}, drawdown {maxdd(both.r):+.1f} | sum/drawdown book {g.net.sum() / -maxdd(g.net):.1f} v book+add {both.r.sum() / -maxdd(both.r):.1f} v book at the same total size {g.net.sum() / -maxdd(g.net):.1f} (plain extra size scales profit and drawdown alike)")
sleeve(D, T, "ledger without stops")
def concurrency(xs, label):
    days = pd.bdate_range("2010-01-04", "2026-12-24"); n = pd.Series(0, index=days)
    for r in xs.itertuples(): n.loc[r.dk + pd.Timedelta(days=1): r.closed] += 1
    vc = n.value_counts().sort_index()
    P(f"{label}: adds open at once, share of business days: " + ", ".join(f"{int(i)}: {100 * v / len(n):.1f}%" for i, v in vc.items()) + f" | max {int(n.max())} on {n.idxmax().date()}")
P("\nHow many adds are open at once (business days 2010-2026):")
for b, k in CELLS: concurrency(addrows(D, b, k), f"{b} day {k}")
reg = pd.concat([addrows(D, "RSI4L", 3), addrows(D, "IBS", 2)]); concurrency(reg, "RSI4L day 3 + IBS day 2 together")
concurrency(pd.concat([reg, addrows(D, "TPS", 3)]), "RSI4L day 3 + IBS day 2 + TPS day 3 together")
rm, ry = reg.groupby(reg.closed.dt.to_period("M")).r.sum(), reg.groupby(reg.closed.dt.year).r.sum()
P(f"RSI4L day 3 + IBS day 2 add sleeve: n {len(reg)} mean {reg.r.mean():+.2f} t {tstat(reg.r):+.1f} t clustered by entry month {tclust(reg.r, reg.emon):+.1f}; worst month {rm.idxmin()} {rm.min():+.1f}; worst year {ry.idxmin()} {ry.min():+.1f}; years negative {int((ry < 0).sum())} of {len(ry)}: {ry[ry < 0].round(1).to_dict()}; drawdown {maxdd(reg.sort_values('closed').r):+.1f}")

P("\nExecutable variants of the add (the dip books only run at the OPEN; an add 'at the close of day k' needs a new close-time job):")
P("cell: (a) at the close of day k, excluding adds where the exit at the next open was already decided | (b) at the NEXT OPEN (day k+1) if day k closed at a loss and the trade is not being closed at that open")
for b, k in CELLS:
    x = addrows(D, b, k); xa = x[~x.known]; xo = addrows(D, b, k, col="rem_o"); a, c = xo[xo.entered < "2019"], xo[xo.entered >= "2019"]
    P(f"{b:5s} day {k}: (a) n {len(xa)} {xa.r.mean():+.2f} t {tstat(xa.r):+.1f} | (b) n {len(xo)} {xo.r.mean():+.2f} t {tstat(xo.r):+.1f} t cl {tclust(xo.r, xo.emon):+.1f} halves {a.r.mean():+.2f}/{c.r.mean():+.2f}")
if S is not None:
    Ds = remaining(S); P("\nSame add computed on the ledger WITH STOPS enforced (the add leaves with the trade, including at its stop):")
    for b, k in CELLS:
        x = addrows(Ds, b, k); a, c = x[x.entered < "2019"], x[x.entered >= "2019"]; e = episodes(x); g = S[S.book == b]
        P(f"{b:5s} day {k}: n {len(x)} {x.r.mean():+.2f} t {tstat(x.r):+.1f} t cl month {tclust(x.r, x.emon):+.1f} halves {a.r.mean():+.2f}/{c.r.mean():+.2f} worst {x.r.min():+.1f} | per real position n {len(e)} {e.r.mean():+.2f} t cl {tclust(e.r, e.emon):+.1f} | after add spread {(x.r - x.sp).mean():+.2f} | book's own trade with stops {g.net.mean():+.2f} | stopped later: {int(x.why.str.startswith('IG stop').sum())} adds avg {x[x.why.str.startswith('IG stop')].r.mean() if x.why.str.startswith('IG stop').any() else 0:+.2f}")
    sleeve(Ds, S, "ledger WITH stops")
    tot = pos = 0
    for b in DIP:
        for k in range(1, 8):
            x = addrows(Ds, b, k); a, c = x[x.entered < "2019"], x[x.entered >= "2019"]
            if len(a) < 20 or len(c) < 20: continue
            tot += 1; pos += a.r.mean() > 0 and c.r.mean() > 0
    P(f"with stops: cells positive in both halves {pos} of {tot}")
    P("B with stops (remaining return of trades still open after day k, net): " + "; ".join(f"{b} d{k} {x.rem.mean():+.2f} [{x[x.entered < '2019'].rem.mean():+.2f}/{x[x.entered >= '2019'].rem.mean():+.2f}] loss {x[x.sofar < 0].rem.mean():+.2f} v profit {x[x.sofar >= 0].rem.mean():+.2f}" for b in ("IBS", "RSI4L", "TPS") for k in (2, 3, 4, 5, 7) for x in [Ds[(Ds.book == b) & (Ds.k == k)]] if len(x) >= 30))
if J is not None:
    P("\nThe add at real job-time prices, 2020-01..2026-11 (add at 15:40 New York / 16:10 London on day k if the price then is below the real entry price; out at the time the runner really exits):")
    for b, k in CELLS:
        x = D[(D.book == b) & (D.k == k) & (D.entered >= "2020-01-02")].copy(); op = b in OPEN_BOOKS
        x["je"] = [jp(mk, d, "p_open_job" if op else "p_close_job") for mk, d in zip(x.market, x.entered)]; x["jk"] = [jp(mk, d, "p_close_job") for mk, d in zip(x.market, x.dk)]
        x["jx"] = [jp(mk, d, "p_open_job" if op else "p_close_job") for mk, d in zip(x.market, x.closed)]; x = x.dropna(subset=["je", "jk", "jx"])
        x["rr"] = 100 * (x.jx / x.jk - 1) - x.fin_k
        lo_led, lo_real = x[x.sofar < 0], x[x.jk < x.je]
        P(f"{b:5s} day {k}: ledger prices n {len(lo_led)} {lo_led.rem.mean():+.2f} | real-time prices n {len(lo_real)} {lo_real.rr.mean():+.2f} (t {tstat(lo_real.rr):+.1f}, t cl month {tclust(lo_real.rr, lo_real.emon):+.1f}), both net of financing")

P("\n" + "=" * 20, "6. SANITY")
big = T[T.pct.abs() > 15]; P(f"trades with |%| > 15: {len(big)}")
for r in big.itertuples():
    h = H[r.market]; seg = h.close.iloc[r.i0 - 1: r.i1 + 1]; P(f"   {r.book} {r.market} {r.entered.date()} -> {r.closed.date()} {r.pct:+.1f}% ({r.why}); largest one-day close move inside {100 * seg.pct_change().abs().max():.1f}%; closes {seg.iloc[0]:.0f} -> min {seg.min():.0f} -> {seg.iloc[-1]:.0f}")
for n in m.MKT:
    d = H[n][H[n].index >= "2010"]; r = d.close.pct_change(); bad = r[r.abs() > 0.07]
    P(f"{n:6s} bars {len(d)}; one-day close moves > 7%: {[(str(i.date()), round(100 * v, 1)) for i, v in bad.items()]}; high<low or close outside range: {int(((d.high < d.low) | (d.close > d.high + 1e-6) | (d.close < d.low - 1e-6)).sum())}; calendar gaps > 5 days: {int((pd.Series(d.index).diff().dt.days > 5).sum())}")
P("trades per book and market: " + "; ".join(f"{b}: " + ", ".join(f"{k} {v}" for k, v in g.market.value_counts().items()) for b, g in T.groupby("book")))
P("cells with under 30 trades: " + ", ".join(f"{b}/{k} ({len(g)}, net {g.net.mean():+.2f})" for (b, k), g in T.groupby(["book", "market"]) if len(g) < 30))
open(HERE + "/analysis_out.txt", "w").write("\n".join(OUT) + "\n")
