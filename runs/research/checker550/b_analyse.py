"""CHECKER 550 part B - read the runner replays (replay550.py outputs) and compare each variant with ORIG.
Whole book: from the daily log (pot marked each close, after spread and financing), the 1 January reset cash taken out. Per book: from the ledger (after spread,
before financing; RESET rows dropped). A 'trade' = one position (book, market, entry date); half-sales are joined to their position."""
import json, io, sys, os, numpy as np, pandas as pd
sys.dont_write_bytecode = True
B = "/home/claude/qlab/runs/research/checker550/out/"
def load(n):
    o = json.load(open(B + n + ".json")); led = pd.read_csv(io.StringIO(o["ledger"])); led = led[led.why != "RESET"].copy()
    led["book"] = led.book.str.rstrip("+"); led["yr"] = pd.to_datetime(led.closed).dt.year
    dl = pd.DataFrame(o["daylog"], columns=["date", "pot", "ntl", "npos", "nidx", "ntl_mk", "risk", "cash"]); dl["date"] = pd.to_datetime(dl.date); dl = dl.set_index("date")
    pnl = dl.pot.diff() - dl.cash; pnl.iloc[0] = dl.pot.iloc[0] - o["start"] - dl.cash.iloc[0]   # first day: cash is the reset top-up (0 at the start)
    return o, led, dl, pnl
def fall(p): cs = p.cumsum(); return float((cs - cs.cummax()).min())
def fall_in_year(p): return min(fall(g) for _, g in p.groupby(p.index.year))
def trades(led): return led.groupby(["book", "market", "entered"]).agg(pnl=("pnl_gbp", "sum"), yr=("yr", "last")).reset_index()
def summ(tag, t, pnl_daily=None, ny=17.0):
    if not len(t): return f"  {tag:18s} no trades"
    by = t.groupby("yr").pnl.sum(); s = f"  {tag:18s} trades {len(t):4d} ({len(t)/ny:4.1f}/yr)  £{t.pnl.sum()/ny:+6.2f} a year  won {100*(t.pnl>0).mean():2.0f}%  avg £{t.pnl.mean():+5.2f}  worst trade £{t.pnl.min():+6.2f}  worst year £{by.min():+6.2f} ({int(by.idxmin())})  years up {int((by>0).sum())}/{len(by)}"
    cs = t.sort_values(["yr"]).pnl  # trade-order fall
    tt = t.copy(); tt["c"] = pd.to_datetime(tt.entered); tt = tt.sort_values("c"); c = tt.pnl.cumsum(); s += f"  worst fall £{float((c - c.cummax()).min()):+6.2f}"
    return s
names = [a for a in sys.argv[1:]] or ["ORIG", "S10P", "S15", "N15", "S10N15", "S15N15", "S05", "N10"]
names = [n for n in names if os.path.exists(B + n + ".json")]
D = {n: load(n) for n in names}; o0, l0, d0, p0 = D[names[0]]; ny = (d0.index[-1] - d0.index[0]).days / 365.25
LAB = {"ORIG": "ORIGINAL (US 500 0.20, US Tech 0.20)", "S10P": "US 500 0.10 (the patched file itself)", "S15": "US 500 0.15", "N15": "US Tech 100 0.15", "S10N15": "US 500 0.10 + US Tech 0.15", "S15N15": "US 500 0.15 + US Tech 0.15", "S05": "US 500 0.05", "N10": "US Tech 100 0.10", "S25": "US 500 0.25"}
print(f"runs: {d0.index[0].date()} - {d0.index[-1].date()} ({ny:.1f} years); account set back to 395 each 1 January; IG minimum lot scaled to today's size against the pot; spread (wide) and financing charged; gamma rule as live")
for n in names:
    o, led, dl, pnl = D[n]; t = trades(led); by = pnl.groupby(pnl.index.year).sum()
    print(f"\n=== {n}: {LAB.get(n, n)}   (orders {len(o['orders'])}, stops hit {o['stops_hit']}, failures {o['fails']}, day-stop job runs {o['noff']['day']}, floor {o['noff']['floor']}, financing paid £{o['fin_paid']})")
    print(f"  WHOLE LIVE DAILY BOOK: £{pnl.sum()/ny:+7.2f} a year ({100*pnl.sum()/ny/395:+.1f}% of 395)  trades {len(t)} ({len(t)/ny:.0f}/yr) won {100*(t.pnl>0).mean():.0f}%  worst year £{by.min():+.2f} ({int(by.idxmin())})  years up {int((by>0).sum())}/{len(by)}  worst fall inside a year £{fall_in_year(pnl):+.2f}  worst fall, years joined £{fall(pnl):+.2f}  worst day £{pnl.min():+.2f}  peak exposure {float((dl.ntl/dl.pot).max()):.2f}x")
    print(summ("IBS book", t[t.book == "IBS"], ny=ny)); print(summ("  IBS US 500", t[(t.book == "IBS") & (t.market == "US500")], ny=ny)); print(summ("  IBS US Tech 100", t[(t.book == "IBS") & (t.market == "NQ")], ny=ny))
    if n == names[0]:
        for b in sorted(t.book.unique()):
            if b != "IBS": print(summ(b, t[t.book == b], ny=ny))
        continue
    t0 = trades(l0); by0 = p0.groupby(p0.index.year).sum(); df = by - by0
    print(f"  AGAINST ORIGINAL, whole book: £{df.mean():+.2f} a year (t {df.mean()/df.std()*np.sqrt(len(df)):+.1f} on {len(df)} years; better in {int((df>0.005).sum())}, worse in {int((df<-0.005).sum())}, same in {int((df.abs()<=0.005).sum())}); 2010-18 £{df[df.index<=2018].mean():+.2f} a year, 2019-26 £{df[df.index>=2019].mean():+.2f}; financing £{(o['fin_paid']-o0['fin_paid'])/ny:+.2f} a year")
    print("    by year: " + " ".join(f"{y%100:02d}:{v:+.0f}" for y, v in df.items()))
    print(f"    worst year £{by0.min():+.2f} -> £{by.min():+.2f}; worst fall inside a year £{fall_in_year(p0):+.2f} -> £{fall_in_year(pnl):+.2f}; years joined £{fall(p0):+.2f} -> £{fall(pnl):+.2f}")
    k = ["book", "market", "entered"]; m = t0.merge(t, on=k, how="outer", suffixes=("_o", "_n"), indicator=True)
    print("    per book (ledger pounds a year, before financing): book: change [trades then -> now; dropped n £ ; new n £ ; same trades, different result £]")
    for b in sorted(set(t0.book) | set(t.book)):
        a = m[m.book == b]; dr = a[a._merge == "left_only"]; nw = a[a._merge == "right_only"]; bo = a[a._merge == "both"]; ch = (bo.pnl_n - bo.pnl_o)
        tot = (a.pnl_n.fillna(0) - a.pnl_o.fillna(0)).sum()
        if abs(tot) < 0.005 and not len(dr) and not len(nw): print(f"      {b:6s} unchanged ({len(bo)} trades)"); continue
        print(f"      {b:6s} £{tot/ny:+6.2f} a year [{len(dr)+len(bo)} -> {len(nw)+len(bo)}; dropped {len(dr)} worth £{dr.pnl_o.sum():+.2f}; new {len(nw)} worth £{nw.pnl_n.sum():+.2f}; same trades changed by £{ch.sum():+.2f} in {int((ch.abs()>0.005).sum())}]")
        if b != "IBS":
            for mk in sorted(set(a.market)):
                x = a[a.market == mk]; tt = (x.pnl_n.fillna(0) - x.pnl_o.fillna(0)).sum()
                if abs(tt) > 0.005 or (x._merge != "both").any(): print(f"           {mk:7s} £{tt:+.2f} in all; dropped {int((x._merge=='left_only').sum())}, new {int((x._merge=='right_only').sum())}")
