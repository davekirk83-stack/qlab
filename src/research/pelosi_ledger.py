"""Doc 335 Next - PAPER ledger (no money) for copying Nancy Pelosi's disclosed buys, hold version: each buy filing is entered at the close of the first
trading day after the filing and held 12 months, marked against the Nasdaq-100 tracker (QQQ) over the same dates. Built from the copy test's own per-signal
output (data_congress/pelosi_copy_results.csv: re-run src/research/pelosi_copy.py first after pulling a fresh feed and prices). Open = still inside 12 months.
Run: python src/research/pelosi_ledger.py  ->  runs/paper/pelosi_ledger.csv and a printed summary."""
import pandas as pd
R = pd.read_csv("data_congress/pelosi_copy_results.csv", parse_dates=["filed", "t0"]); R = R[(R["mode"] == "disclosure") & R.h12.notna()].drop_duplicates(["sym", "t0"])
L = pd.DataFrame(dict(share=R.sym, filed=R.filed.dt.date, entered=R.t0.dt.date, includes_options=R.opt, status=R.h12_open.map({True: "open", False: "closed after 12 months"}),
                      copy_pct=R.h12.round(1), tracker_pct=R.h12_qqq.round(1), excess_pct=(R.h12 - R.h12_qqq).round(1))).sort_values("entered")
L.to_csv("runs/paper/pelosi_ledger.csv", index=False); o = L[L.status == "open"]; c = L[L.status != "open"]
print(f"closed: {len(c)} positions, mean copy {c.copy_pct.mean():+.1f}% vs tracker {c.tracker_pct.mean():+.1f}% (excess {c.excess_pct.mean():+.1f}%), {int((c.excess_pct > 0).sum())} beat the tracker")
print(f"OPEN: {len(o)} positions, mean so far {o.copy_pct.mean():+.1f}% vs tracker {o.tracker_pct.mean():+.1f}% (excess {o.excess_pct.mean():+.1f}%)"); print(o.to_string(index=False))
