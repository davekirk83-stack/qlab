"""Doc 473 (26 Dec 2026): re-cost the compounding live-rules replay (runs/research/checker470/replay_fix.py outputs, today's live config)
with the two costs the replay leaves out: IG's spread and overnight financing on long bets.
First-order: each ledger row's own cost is subtracted from its own result; the stakes are those the replay dealt (so the pot compounding
is very slightly overstated - the costs would have made later stakes a touch smaller).
spread: one full IG spread per round trip (half in, half out), points x stake. LO = IG's in-hours minimum, HI = a wider everyday figure.
financing: (US policy rate that month + 2.5%) / 365 per calendar night, on entry price x stake (FRED FEDFUNDS, data_daily/FEDFUNDS.csv).
usage: python3 src/research/recost_record.py"""
import json, io, pandas as pd, numpy as np
R = "runs/research/pot_size/"
LO = {"US500": 0.4, "NQ": 1.0, "WALLST": 2.4, "DAX": 1.4, "FTSE": 1.0, "GOLD": 0.3}
HI = {"US500": 0.6, "NQ": 2.0, "WALLST": 4.0, "DAX": 2.0, "FTSE": 2.0, "GOLD": 0.6}
ff = pd.read_csv("data_daily/FEDFUNDS.csv", comment="#"); ff["d"] = pd.to_datetime(ff.month); ff = ff.set_index("d").rate
out = []
def P(*a):
    s = " ".join(str(x) for x in a); print(s); out.append(s)
def load(f):
    j = json.load(open(R + f)); T = pd.read_csv(io.StringIO(j["ledger"])); T["closed"] = pd.to_datetime(T.closed); T["entered"] = pd.to_datetime(T.entered)
    d = T.exit - T.entry; T["size"] = np.where(d.abs() > T.entry * 0.0005, (T.pnl_gbp / d).abs(), T["size"])   # the stake the money was counted at (pnl / move); the dealt size where the move is too small to tell
    T["nights"] = (T.closed - T.entered).dt.days.clip(lower=0); T["rate"] = [(float(ff.asof(d)) + 2.5) / 100 / 365 for d in T.entered]
    T["fin"] = T.rate * T.nights * T.entry * T["size"]; T["sp_lo"] = T.market.map(LO) * T["size"]; T["sp_hi"] = T.market.map(HI) * T["size"]
    T["y"] = T.closed.dt.year; return T
P("Live daily books, today's rules, pot compounding (replay_fix), re-costed with spread and overnight financing")
P("pot   period    gross £  financing  spread lo/hi   NET lo £   NET hi £   net %/yr lo-hi   losing years net(hi)  costs as share of gross")
for per, tag, yrs in (("2010-18", "oos_today", 9), ("2019-26", "today", 8)):
    for pot in (400, 1000, 2000):
        T = load(f"out_{tag}_{pot}.json"); g = T.pnl_gbp.sum(); f = T.fin.sum(); lo = T.sp_lo.sum(); hi = T.sp_hi.sum()
        nlo, nhi = g - f - lo, g - f - hi; cagr = lambda n: 100 * ((1 + n / pot) ** (1 / yrs) - 1)
        yr = T.assign(n=T.pnl_gbp - T.fin - T.sp_hi).groupby("y").n.sum()
        P(f"{pot:5d} {per}  {g:8.0f}  {f:8.0f}   {lo:5.0f}/{hi:5.0f}   {nlo:8.0f}   {nhi:8.0f}   {cagr(nlo):5.1f}-{cagr(nhi):4.1f} (gross {cagr(g):.1f})   {int((yr < 0).sum())} of {len(yr)}   {100 * (f + lo) / g:.0f}-{100 * (f + hi) / g:.0f}%")
P("\nBy book, £1,000 pot, both periods together (net of financing and the wider spread):")
T = pd.concat([load("out_oos_today_1000.json"), load("out_today_1000.json")]); T["net"] = T.pnl_gbp - T.fin - T.sp_hi
b = T.groupby("book").agg(rows=("net", "size"), gross=("pnl_gbp", "sum"), fin=("fin", "sum"), spread=("sp_hi", "sum"), net=("net", "sum")).round(0)
b["kept"] = (100 * b.net / b.gross).round(0); P(b.sort_values("net", ascending=False).to_string())
P("\nNet by year, £1,000 start in each period:"); P(T.groupby("y").net.sum().round(0).to_dict())
open("runs/research/recost_record.txt", "w").write("\n".join(out) + "\n")
