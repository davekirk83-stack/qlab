"""Doc 299 (new idea): US OPEN LEADS THE EUROPEAN CLOSE. Europe trades ~2 hours after the New York open. Signal = US Tech 100's move over
the first W minutes of the NY session (from the 09:30 NY open). Trade = Germany 40 / FTSE 100 / France 40 in the same direction from the end of
that window to the European cash close (Xetra/LSE/Euronext 17:30 CET = 16:30 London), one round trip at IG spread.
Variants: W {15, 30, 60} x threshold {0, 0.25%} = 6 per market (18 screened). Choice on TRAIN 2020-2023; judged 2020-2026 by the pass marks.
Days where the European session closes earlier than usual / US holidays are skipped automatically (no bars)."""
import sys, os, glob, itertools, math, pandas as pd, numpy as np, warnings; warnings.filterwarnings("ignore")
here = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [here, os.path.join(os.path.dirname(here), "research")]
import gates, register, overnight_xasset as OX
def load(instr):
    fs = sorted(glob.glob(f"data_dukas/{instr}_20[0-9][0-9]_1m.csv.gz") + glob.glob(f"data_dukas/{instr}_fill_1m.csv.gz") + glob.glob(f"data_dukas/{instr}_1m.csv.gz"))
    x = pd.concat([pd.read_csv(f, index_col=0) for f in fs]); x.index = pd.to_datetime(x.index, format="ISO8601", utc=True)
    return x[~x.index.duplicated(keep="last")].sort_index().close
def px_at(s, ts):                    # last price at or before ts (within 3 min)
    i = s.index.searchsorted(ts, side="right") - 1
    return s.iloc[i] if i >= 0 and (ts - s.index[i]) <= pd.Timedelta(minutes=3) else np.nan
nq = load("USATECHIDXUSD")
import exchange_calendars as xc
sch = xc.get_calendar("XNYS").schedule.loc["2020-01-02":"2026-11-27"]
EU = {"DEUIDXEUR": "XETR", "GBRIDXGBP": "XLON", "FRAIDXEUR": "XPAR"}
rows = []; daily = {}
for instr, cal in EU.items():
    lab, spr = OX.M[instr][0], OX.M[instr][4]; eu = load(instr); esch = xc.get_calendar(cal).schedule
    recs = []
    for d, r in sch.iterrows():
        if d not in esch.index or r.close - r.open < pd.Timedelta(hours=6): continue
        eclose = esch.loc[d, "close"]
        o = px_at(nq, r.open)
        for W in (15, 30, 60):
            t1 = r.open + pd.Timedelta(minutes=W)
            if t1 >= eclose - pd.Timedelta(minutes=10): continue
            sig = px_at(nq, t1) / o - 1 if o == o else np.nan
            e0, e1 = px_at(eu, t1 + pd.Timedelta(minutes=1)), px_at(eu, eclose - pd.Timedelta(minutes=1))
            recs.append((d, W, sig, e1 / e0 - 1 if e0 == e0 else np.nan))
    R = pd.DataFrame(recs, columns=["d", "W", "sig", "ret"]).dropna()
    res = []
    for W, th in itertools.product((15, 30, 60), (0.0, 0.0025)):
        z = R[R.W == W].set_index("d"); side = np.sign(z.sig) * (z.sig.abs() > th); net = side * z.ret - (side != 0) * spr / 1e4
        net.index = pd.DatetimeIndex(net.index)
        tr = net[net.index < "2024-01-01"]; mo = tr.groupby(tr.index.to_period("M")).sum(); t = mo.mean() / mo.std() * math.sqrt(len(mo))
        res.append((t, W, th, net, int((side != 0).sum())))
        register.log(idea="US open leads Europe close", variant=f"W={W} th={th}", market=lab, data="Dukascopy 1m", period="train 2020-2023", costs=f"IG {spr}bp", t_month=round(t, 2), verdict="TRAIN", doc="299", script="src/engine/us_lead_europe.py")
    for t, W, th, net, n in sorted(res, key=lambda z: -z[0])[:6]: print(lab, "W", W, "th", th, "train t", round(t, 2), "full ann %", round(net.sum() / 6.9 * 100, 2), "hit", round((net > 0).mean(), 2), flush=True)
    t, W, th, net, n = max(res, key=lambda z: z[0]); g = gates.evaluate(net, n, 18); daily[lab] = net
    rows.append(dict(market=lab, best=f"W={W} th={th}", train_t=round(t, 2), annual=g["annual"], sharpe=g["sharpe"], sharpe_in=g["sharpe_in"], sharpe_out=g["sharpe_out"], windows_pos=g["windows_pos"], t_month=g["t_month"], t_needed=g["t_needed"], trades=n, verdict="PASS" if g["passed"] else "FAIL"))
    register.log(idea="US open leads Europe close", variant=f"best: W={W} th={th}", market=lab, period="2020-2026", trades=n, annual=g["annual"], sharpe=g["sharpe"], t_month=g["t_month"], verdict=rows[-1]["verdict"], doc="299", script="src/engine/us_lead_europe.py")
O = pd.DataFrame(rows); pd.set_option("display.width", 250); print(O.to_string(index=False)); O.to_csv("runs/research/us_lead_europe.csv", index=False)
D = pd.DataFrame(daily).fillna(0); D.to_csv("runs/research/us_lead_europe_daily.csv"); b = D.mean(axis=1); g = gates.evaluate(b, int(O.trades.sum()), 18)
print(f"BOOK (3 markets): {g['annual']:+.1%}/yr Sharpe {g['sharpe']:.2f} in {g['sharpe_in']:.2f} out {g['sharpe_out']:.2f} windows {g['windows_pos']:.0%} t {g['t_month']:.2f}/{g['t_needed']:.2f} -> {'PASS' if g['passed'] else 'FAIL'}")
print("by year %:", (b.groupby(b.index.year).sum() * 100).round(1).to_dict()); print(D.corr().round(2).to_string())
