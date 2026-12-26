import json, io, sys, numpy as np, pandas as pd
sys.dont_write_bytecode = True
R = "/home/claude/qlab/"; O = R + "runs/research/checker477/"; out = []
def P(*a):
    s = " ".join(str(x) for x in a); print(s); out.append(s)
def load(f):
    j = json.load(open(f)); L = pd.read_csv(io.StringIO(j["ledger"])); L["closed"] = pd.to_datetime(L.closed); L["entered"] = pd.to_datetime(L.entered); return j, L
def summ(tag, f):
    j, L = load(f); dl = pd.DataFrame(j["daylog"], columns=["d", "pot", "notional", "npos", "nidx"]); dl["d"] = pd.to_datetime(dl.d); pot = dl.set_index("d").pot
    yrs = (pot.index[-1] - pot.index[0]).days / 365.25; tot = L.pnl_gbp.sum(); endpot = pot.iloc[-1]
    P(f"\n{tag}: ledger rows {len(L)}, closed profit £{tot:.0f}, end pot £{endpot:.0f} (open positions at end {len(j['open_at_end'])}), {100 * ((endpot / 1000) ** (1 / yrs) - 1):.1f}% a year, worst daily fall {100 * pot.pct_change().min():.1f}%, stops hit {j['stops_hit']}")
    P("   by year", L.groupby(L.closed.dt.year).pnl_gbp.sum().round(0).astype(int).to_dict()); P("   by book", L.groupby("book").pnl_gbp.sum().round(0).astype(int).to_dict()); P("   by market", L.groupby("market").pnl_gbp.sum().round(0).astype(int).to_dict())
    return j, L, pot
jr, Lr, pr = summ("REAL DEALING TIMES (my rerun)", O + "rt.json")
t = Lr.pivot_table(index="book", columns="market", values="pnl_gbp", aggfunc="sum").round(0); n = Lr.pivot_table(index="book", columns="market", values="pnl_gbp", aggfunc="size")
P("\nbook x market, £ (real times):\n" + t.fillna(0).astype(int).to_string()); P("trades:\n" + n.fillna(0).astype(int).to_string())
# t-stat per cell
g = Lr.groupby(["book", "market"]).pnl_gbp.agg(["size", "sum", "mean", "std"]); g["t"] = g["mean"] / (g["std"] / np.sqrt(g["size"])); g["win%"] = Lr.groupby(["book", "market"]).pnl_gbp.apply(lambda z: 100 * (z > 0).mean())
P("\ncells with negative total (real times):\n" + g[g["sum"] < 0].round(2).to_string())
# per-year for negative cells
for (b, m_), r in g[g["sum"] < 0].iterrows():
    x = Lr[(Lr.book == b) & (Lr.market == m_)]; P(f"   {b} {m_} by year:", x.groupby(x.closed.dt.year).pnl_gbp.sum().round(1).to_dict())
# stops
st = Lr[Lr.why.astype(str).str.startswith("IG stop")]; P(f"\n(3) stops: {len(st)} rows closed by 'IG stop', £{st.pnl_gbp.sum():.0f}; of which gap {int(st.why.str.contains('gap').sum())}; stopped on the day of entry {int((st.entered == st.closed).sum())} (£{st[st.entered == st.closed].pnl_gbp.sum():.0f}); by book {st.groupby('book').size().to_dict()}")
# fallbacks
F = pd.read_csv(O + "fallbacks.csv", parse_dates=["date"]); fs = set(zip(F.market, F.date))
tch = Lr.apply(lambda r: (r.market, r.entered) in fs or (r.market, r.closed) in fs, axis=1)
P(f"\n(4) ledger rows entered or closed on a fallback market-day: {int(tch.sum())} of {len(Lr)}, £{Lr[tch].pnl_gbp.sum():.0f}; the rest £{Lr[~tch].pnl_gbp.sum():.0f}")
Lr["fallback"] = tch; Lr.to_csv(O + "ledger_rt.csv", index=False)
# GOLD re-bridge at 13:30
LOCALG = pd.read_csv(R + "data_daily/GOLD.csv", index_col=0); LOCALG.index = pd.to_datetime(LOCALG.index, utc=True).tz_convert(None).normalize(); hg = LOCALG[~LOCALG.index.duplicated(keep="last")]
hg.columns = [c.lower() for c in hg.columns]; T = pd.read_csv(O + "gold_times.csv", index_col=0, parse_dates=True)
J = pd.read_csv(R + "runs/research/checker467/jobpx.csv.gz", parse_dates=["date"]); J = J[J.market == "GOLD"].set_index("date"); prevc = J.p_cash_close.shift(1)
x = pd.DataFrame({"off": hg.close, "offo": hg.open}); x["prev"] = x.off.shift(1); x = x.join(J[["p_open_job", "p_close_job", "p_cash_close"]]).join(prevc.rename("prevc")).join(T[["13:30"]].rename(columns={"13:30": "x1330"}))
x["rt_o"] = x.prev * x.p_open_job / x.prevc; x["rt_c"] = x.off * x.p_close_job / x.p_cash_close
x["x1330p"] = x.x1330.shift(1)   # previous OFFICIAL day's 13:30 (rows are official days)
x["tr_o"] = x.prev * x.p_open_job / x.x1330p; x["tr_c"] = x.off * x.p_close_job / x.x1330
G = Lr[Lr.market == "GOLD"].copy(); res = []
def fix(d, px):
    if d not in x.index: return px, "?"
    r = x.loc[d]
    for nm, a, b in (("open", r.rt_o, r.tr_o), ("close", r.rt_c, r.tr_c)):
        if np.isfinite(a) and abs(px / a - 1) < 2e-5: return (b if np.isfinite(b) else px), nm
    for nm, a in (("off-open", r.offo), ("off-close", r.off)):
        if np.isfinite(a) and abs(px / a - 1) < 2e-5: return px, nm
    return px, "other"
for r in G.itertuples():
    e2, pe = fix(r.entered, r.entry); x2, px_ = fix(r.closed, r.exit); sz = r.pnl_gbp / (r.exit - r.entry) if r.exit != r.entry else np.nan
    res.append((pe, px_, r.pnl_gbp, (x2 - e2) * sz if np.isfinite(sz) else r.pnl_gbp))
Gx = pd.DataFrame(res, columns=["pe", "px", "pnl", "pnl_true"], index=G.index); G = G.join(Gx)
P("\n(1b) GOLD, real-time replay as run v the same trades re-priced with the bridge the official close really belongs to (13:30 New York settlement):")
P("   entry phase x exit phase:", G.groupby(["pe", "px"]).size().to_dict())
P(f"   gold profit as run £{G.pnl.sum():.0f}; re-priced £{G.pnl_true.sum():.0f}; by book as run {G.groupby('book').pnl.sum().round(0).to_dict()} re-priced {G.groupby('book').pnl_true.sum().round(0).to_dict()}")
d = np.log(x.x1330 / x.p_cash_close).dropna(); d = d[d.index >= "2020-01-06"]; P(f"   XAU 13:30 -> 16:00 move: mean {-1e4 * d.mean():+.1f} bp, sd {1e4 * d.std():.0f} bp")
open(O + "b2_out.txt", "w").write("\n".join(out) + "\n")
