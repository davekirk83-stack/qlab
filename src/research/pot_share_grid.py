"""Doc 470 - DK 26 Dec 09:57: "Set it all up for optimal profit / pot sharing".  RULES FIXED BEFORE THE RUN.
How the live daily books share the pot is set by a few numbers in config/live_pot.json. Today several of them make the books get in each other's way
(doc 469: TPS on an index uses up the 6% equity-index risk cap and pushes out other books' better trades; 200+ trades a decade are skipped because IG's
minimum stake risks a little over 2%). This tests the sharing rules as a set, on the live runner itself.
Tool: src/research/replay_pot.py = the independent checker's replay of the live daily runner with protective stops enforced (checker 467), with the REAL
pot (500 basis, compounding as the config says), IG's real minimum stake (0.01 a point) and the pauses and loss limits as written. 2019-01-02..2026-12-24.
Limits not touched by any candidate (CAP-021): 5x exposure, -4% day stop, account floor, book loss limits, one US index at a time, TPS book stop 5% of pot.
CANDIDATES (each is the full live config with only these changes):
 A  today's live config (TPS on gold, 2 rungs; equity-index risk cap 6%; minimum-stake risk limit 2%)
 B  equity-index risk cap 6% -> 10%
 C  B + TPS also on the US 500 and FTSE (2 rungs)
 D  C + TPS 3 rungs
 E  B + minimum-stake risk limit 2% -> 3% (a trade at IG's minimum stake may risk up to 3% of the pot)
 F  C + minimum-stake risk limit 3%
 G  F + equity-index risk cap 15%
 H  A + minimum-stake risk limit 3% only
MEASURES: total pounds; by half (2019-22, 2023-26); worst calendar year; worst peak-to-trough fall of the running total (closed trades, pounds);
trades; result by book. The replay still fills at daily prices with no spread (checker 467 faults 2-4), so pounds compare candidates, they are not a forecast.
CHOICE RULE: the candidate with the highest total among those where (i) the worst peak-to-trough fall is no more than 1.5 times A's AND no more than
75 pounds (15% of the 500 basis); (ii) the worst calendar year is no worse than -40 pounds; (iii) the total in EACH half is at least A's.
If none qualifies, A stays. The chosen config goes to the independent checker before the live file is changed."""
import json, sys, os, subprocess, io, pandas as pd
base = json.load(open("config/live_pot.json")); OUT = "runs/research/pot_share"
def mk(**kw):
    c = json.loads(json.dumps(base))
    for k, v in kw.items():
        if k == "tps_markets": c["book_markets"]["TPS"] = v
        else: c[k] = v
    return c
C = {"A": mk(), "B": mk(index_risk_cap=0.10), "C": mk(index_risk_cap=0.10, tps_markets=["GOLD", "US500", "FTSE"]), "D": mk(index_risk_cap=0.10, tps_markets=["GOLD", "US500", "FTSE"], tps_rungs=3),
     "E": mk(index_risk_cap=0.10, max_risk_at_min_stake=0.03), "F": mk(index_risk_cap=0.10, tps_markets=["GOLD", "US500", "FTSE"], max_risk_at_min_stake=0.03),
     "G": mk(index_risk_cap=0.15, tps_markets=["GOLD", "US500", "FTSE"], max_risk_at_min_stake=0.03), "H": mk(max_risk_at_min_stake=0.03)}
if sys.argv[1] == "run":
    ks = sys.argv[2].split(","); ps = []
    for k in ks:
        json.dump(C[k], open(f"{OUT}/cfg_{k}.json", "w"), indent=1)
        ps.append(subprocess.Popen([sys.executable, "src/research/replay_pot.py", "1", "2019-01-02", "2026-12-24", f"{OUT}/out_{k}.json", os.path.abspath(f"{OUT}/cfg_{k}.json")], stdout=open(f"{OUT}/log_{k}.txt", "w"), stderr=subprocess.STDOUT))
    [p.wait() for p in ps]
if sys.argv[1] == "report":
    rows = []; R = {}
    for k in C:
        f = f"{OUT}/out_{k}.json"
        if not os.path.exists(f): continue
        T = pd.read_csv(io.StringIO(json.load(open(f))["ledger"]), parse_dates=["closed", "entered"]).sort_values("closed"); eq = T.pnl_gbp.cumsum(); dd = (eq - eq.cummax()).min(); y = T.groupby(T.closed.dt.year).pnl_gbp.sum()
        R[k] = dict(total=T.pnl_gbp.sum(), h1=T[T.closed < "2023"].pnl_gbp.sum(), h2=T[T.closed >= "2023"].pnl_gbp.sum(), wy=y.min(), dd=dd, n=len(T), by=T.groupby("book").pnl_gbp.sum().round(0).to_dict(), yrs=y.round(0).to_dict())
    a = R["A"]
    for k, r in R.items():
        ok = r["dd"] >= 1.5 * a["dd"] and r["dd"] >= -75 and r["wy"] >= -40 and r["h1"] >= a["h1"] and r["h2"] >= a["h2"]
        rows.append(f"{k}: total {r['total']:7.1f} | 2019-22 {r['h1']:6.1f} 2023-26 {r['h2']:6.1f} | worst year {r['wy']:6.1f} | worst fall {r['dd']:6.1f} | trades {r['n']} | {'qualifies' if ok else 'out'} | by book {r['by']} | by year {r['yrs']}")
    q = [k for k, r in R.items() if r["dd"] >= 1.5 * a["dd"] and r["dd"] >= -75 and r["wy"] >= -40 and r["h1"] >= a["h1"] and r["h2"] >= a["h2"]]; best = max(q, key=lambda k: R[k]["total"])
    rows.append(f"CHOSEN: {best}"); print("\n".join(rows)); open(f"{OUT}/result.txt", "w").write(__doc__ + "\n" + "\n".join(rows) + "\n")
