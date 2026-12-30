"""Check 1: rebuild the proposer's table from the six replay outputs."""
import json, io, sys, pandas as pd, numpy as np
P = "/home/claude/qlab/runs/research/checker529/proposal/"
def load(f):
    o = json.load(open(f)); led = pd.read_csv(io.StringIO(o["ledger"])) if o["ledger"] else pd.DataFrame()
    if len(led): led = led[led.why != "RESET"].reset_index(drop=True)
    dl = pd.DataFrame([r[:5] for r in o["daylog"]], columns=["date", "pot", "notional", "npos", "nidx"]); dl["date"] = pd.to_datetime(dl.date)
    return o, led, dl
def stats(o, led, dl):
    pot = dl.set_index("date").pot; start = o["start"]; yrs = (pot.index[-1] - pot.index[0]).days / 365.25
    final = pot.iloc[-1]; cagr = (final / start) ** (1 / yrs) - 1
    ye = pot.groupby(pot.index.year).last(); yp = ye.diff(); yp.iloc[0] = ye.iloc[0] - start
    dd = (pot / pot.cummax().clip(lower=start) - 1); ddg = (pot - pot.cummax().clip(lower=start))
    x = dl.notional.values / dl.pot.values
    return dict(final=round(final, 0), cagr=round(100 * cagr, 1), worst_year=round(yp.min(), 0), wy=int(yp.idxmin()), worst_fall_pct=round(100 * dd.min(), 1), worst_fall_gbp=round(ddg.min(), 0),
                dd_date=str(dd.idxmin().date()), peak_x=round(x.max(), 2), days_over5=int((x > 5).sum()), noff_day=o["noff"]["day"], noff_floor=o["noff"]["floor"],
                trades=len(led), orders=len(o["orders"]), closed_pnl=round(led.pnl_gbp.sum(), 0), open_end=len(o["open_at_end"]), min_pot=round(pot.min(), 0), worst_day_pct=round(100 * pot.pct_change().min(), 1))
if __name__ == "__main__":
    rows = []
    for per in ("2010_18", "2019_26"):
        for r in ("r2", "r3", "r4"):
            o, led, dl = load(f"{P}out_{r}_{per}.json"); d = stats(o, led, dl); d = {"run": f"{per} {r}", **d}; rows.append(d)
    pd.set_option("display.width", 250); print(pd.DataFrame(rows).to_string(index=False))
    o, led, dl = load(P + "out_r4_2019_26.json"); print(dl.head(3).to_string(), dl.tail(2).to_string()); print(led.head(5).to_string()); print(o["orders"][:3]); print(o["open_at_end"][:1])
