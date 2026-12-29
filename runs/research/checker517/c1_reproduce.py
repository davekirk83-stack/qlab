import sys; sys.path.insert(0, "runs/research/checker517"); from lib import *
own = pd.read_csv("runs/research/maps/emac_by_structure.csv"); own["t"] = pd.to_datetime(own.t, utc=True)
allT = []; ST = {}
for k in MK:
    h = bars(k); T = simulate(h, k); st, closed, cur = range_state(four_hour(h)); ST[k] = st; T = tag(T, st); allT.append(T)
    print(k, "trades", len(T), "| closed ranges", len(closed), "| share of 4h bars with a range live %.3f" % st.live.mean())
E = pd.concat(allT, ignore_index=True); E.to_pickle(f"{OUT}/base_trades.pkl")
P1 = E.t < "2023-01-01"
def line(lab, g):
    print(f"{lab:28s} n {len(g):4d} | {g.R.mean():+.3f} ATR | total {g.R.sum():+7.1f} | won {(g.R > 0).mean():.0%} | 2020-22 {g[g.t < '2023-01-01'].R.mean():+.3f} (n{(g.t < '2023-01-01').sum()}) | 2023-26 {g[g.t >= '2023-01-01'].R.mean():+.3f} | " + " ".join(f"{m} {g[g.mkt == m].R.sum():+.0f}" for m in MK))
line("ALL", E); line("RANGE LIVE", E[E.live]); line("NO RANGE", E[~E.live]); line(" narrow <6 ATR", E[E.live & (E.wid < 6)]); line(" wide >=6 ATR", E[E.live & (E.wid >= 6)]); line(" far edge >0.8", E[E.live & (E.pos >= 0.8)])
m = E.merge(own, on=["t", "mkt"], how="outer", suffixes=("", "_o"), indicator=True)
print("\nmatch with owner's csv:", m._merge.value_counts().to_dict())
b = m[m._merge == "both"]; print("max |R diff| %.2e ; side mismatches %d ; live-tag mismatches %d ; max |pos diff| %.2e ; max |wid diff| %.2e" % ((b.R - b.R_o).abs().max(), (b.side != b.side_o).sum(), (b.live != b.live_o.astype(bool)).sum(), (b.pos - b.pos_o).abs().max(), (b.wid - b.wid_o).abs().max()))
print("owner csv: n", len(own), "mean R %.4f" % own.R.mean(), "live n", int(own.live.sum()), "live mean %.4f" % own[own.live].R.mean(), "no-range mean %.4f" % own[~own.live].R.mean())
# 3 periods: the rule was BUILT on Nov 2025-Nov 2026
for lab, a, bb in (("2020-22", "2020", "2023"), ("2023-Oct25", "2023", "2025-11-01"), ("Nov25-Nov26 (built on)", "2025-11-01", "2030")):
    g = E[(E.t >= a) & (E.t < bb)]; print(f"  {lab:24s} live n {g.live.sum():3d} {g[g.live].R.mean():+.3f} | none n {(~g.live).sum():3d} {g[~g.live].R.mean():+.3f}")
# gross (before any cost)
E["Rg"] = E.gross / E.atr; print("GROSS before costs: live %+.3f, none %+.3f ; cost per trade in ATR: live %.3f none %.3f" % (E[E.live].Rg.mean(), E[~E.live].Rg.mean(), (E.Rg - E.R)[E.live].mean(), (E.Rg - E.R)[~E.live].mean()))
