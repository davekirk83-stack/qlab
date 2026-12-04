"""Doc 322 - HOW the leaderboard winners execute (DK 4 Dec 09:22 "See how those top traders execute"). From the cached fills (data_hl/), for every position episode
with >= 3 opening fills and peak notional >= $20k: how the position is built (number of clips, clip size pattern, price and time spacing, with or against the move,
how much is on before the worst point) and how it is taken off (number of clips, profit at first exit, share closed in profit, time)."""
import glob, numpy as np, pandas as pd
R = []
for f in sorted(glob.glob("data_hl/fills_*.csv.gz")):
    a = f.split("fills_")[1][:10]
    try: d = pd.read_csv(f)
    except Exception: continue
    if len(d) < 50: continue
    d = d.sort_values(["coin", "time", "tid"]); d["q"] = np.where(d.side == "B", 1, -1) * d.sz
    for coin, g in d.groupby("coin"):
        pos = float(g.startPosition.iloc[0]); ep = None
        for r in g.itertuples():
            new = pos + r.q
            if ep is None and abs(pos) < 1e-9 and abs(new) > 1e-9: ep = dict(side=np.sign(new), opens=[], closes=[])
            if ep is not None:
                (ep["opens"] if np.sign(r.q) == ep["side"] else ep["closes"]).append((r.time, r.px, abs(r.q), bool(r.crossed), r.closedPnl - r.fee))
                if abs(new) < 1e-9 or np.sign(new) != ep["side"]:
                    O = np.array([(t, p, q) for t, p, q, _, _ in ep["opens"]], float); C = np.array([(t, p, q) for t, p, q, _, _ in ep["closes"]], float); s = ep["side"]
                    if len(O) >= 3 and len(C) >= 1 and (O[:, 1] * O[:, 2]).sum() >= 20000:
                        tot = O[:, 2].sum(); avg = (O[:, 1] * O[:, 2]).sum() / tot; hold = max(C[-1, 0] - O[0, 0], 1)
                        rel = s * (O[:, 1] / O[0, 1] - 1) * 1e4                      # each clip's price vs the first clip, + = better for us is NEGATIVE (bought lower / sold higher => rel<0)
                        w = O[:, 2] / tot; third = max(len(O) // 3, 1)
                        t_first_close = C[0, 0]; built_before_first_close = O[O[:, 0] <= t_first_close, 2].sum() / tot
                        cprof = s * (C[:, 1] / avg - 1) * 1e4
                        R.append(dict(addr=a, coin=coin, side=s, notional=avg * tot, n_open=len(O), n_close=len(C), net=sum(x[4] for x in ep["opens"] + ep["closes"]),
                            build_h=(O[-1, 0] - O[0, 0]) / 3.6e6, hold_h=hold / 3.6e6, build_share_of_hold=(O[-1, 0] - O[0, 0]) / hold,
                            first_clip_pct=w[0] * 100, biggest_clip_pct=w.max() * 100, last_third_vs_first_third=w[-third:].mean() / w[:third].mean(),
                            entry_span_bp=rel.min() if abs(rel.min()) > abs(rel.max()) else rel.max(), avg_vs_first_bp=s * (avg / O[0, 1] - 1) * 1e4,
                            adds_against_pct=np.mean(rel[1:] < 0) * 100, med_gap_min=np.median(np.diff(O[:, 0])) / 6e4, med_step_bp=np.median(np.abs(np.diff(O[:, 1]) / O[:-1, 1])) * 1e4,
                            open_maker_pct=np.mean([not x[3] for x in ep["opens"]]) * 100, close_maker_pct=np.mean([not x[3] for x in ep["closes"]]) * 100,
                            built_before_first_close=built_before_first_close * 100, first_exit_bp=cprof[0], exit_span_bp=cprof.max() - cprof.min(),
                            closed_in_profit_pct=(C[cprof > 0, 2].sum() / C[:, 2].sum()) * 100, exit_h=(C[-1, 0] - C[0, 0]) / 3.6e6, reload=int((O[:, 0] > t_first_close).any())))
                    ep = None if abs(new) < 1e-9 else dict(side=np.sign(new), opens=[(r.time, r.px, abs(new), bool(r.crossed), 0.0)], closes=[])
            pos = new
X = pd.DataFrame(R); X.to_csv("data_hl/execution_episodes.csv", index=False); pd.set_option("display.width", 250)
cols = [c for c in X.columns if c not in ("addr", "coin", "side")]
print("episodes", len(X), "traders", X.addr.nunique(), "| winners", (X.net > 0).sum())
T = X.groupby("addr")[cols].median(); T["episodes"] = X.groupby("addr").size(); T["net_total"] = X.groupby("addr").net.sum()
print("\nPER TRADER (medians of their episodes), sorted by net:"); print(T.sort_values("net_total", ascending=False).round(1).drop(columns=["net", "notional"]).to_string())
print("\nMEDIAN ACROSS TRADERS:"); print(T.median().round(1).to_string())
W = X[X.net > 0]; L = X[X.net <= 0]
print("\nWINNING vs LOSING episodes (medians):"); print(pd.DataFrame({"win": W[cols].median(), "loss": L[cols].median()}).round(1).to_string())
I = X[X.coin.isin(["xyz:XYZ100", "xyz:SP500"])]
print("\nINDEX PERPS (Nasdaq, S&P) episodes:", len(I)); print(I[cols].median().round(1).to_string())
