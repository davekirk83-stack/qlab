"""Doc 321 - what the Hyperliquid leaderboard's directional winners actually do. Rebuilds every position EPISODE (flat -> flat, per trader and coin) from fills.
Per episode: side, hold, opening fills (adds), closing fills (partials), net pnl (closedPnl - fees), peak notional, maker share, whether adds were at better
or worse prices than the running average entry (pyramiding vs averaging down). Output: data_hl/episodes.csv.gz, data_hl/trader_summary.csv."""
import glob, numpy as np, pandas as pd
E = []
for f in sorted(glob.glob("data_hl/fills_*.csv.gz")):
    a = f.split("fills_")[1][:42]
    try: d = pd.read_csv(f)
    except Exception: continue
    if len(d) < 50: continue
    d = d.sort_values(["coin", "time", "tid"]); d["q"] = np.where(d.side == "B", 1, -1) * d.sz
    for coin, g in d.groupby("coin"):
        pos = float(g.startPosition.iloc[0]); ep = None
        for r in g.itertuples():
            new = pos + r.q
            if ep is None and abs(pos) < 1e-9 and abs(new) > 1e-9:
                ep = dict(addr=a, coin=coin, side=np.sign(new), t0=r.time, n_open=0, n_close=0, pnl=0.0, fee=0.0, peak=0.0, mk=0, n=0, avg=r.px, qty=0.0, add_better=0, add_worse=0, first_px=r.px)
            if ep is not None:
                ep["n"] += 1; ep["mk"] += (not r.crossed); ep["pnl"] += r.closedPnl; ep["fee"] += r.fee
                if np.sign(r.q) == ep["side"]:
                    if ep["n_open"] > 0:
                        better = (r.px < ep["avg"]) if ep["side"] > 0 else (r.px > ep["avg"])      # add at a better price than average = averaging in against the move
                        ep["add_worse" if not better else "add_better"] += 1
                    ep["avg"] = (ep["avg"] * ep["qty"] + r.px * abs(r.q)) / (ep["qty"] + abs(r.q)); ep["qty"] += abs(r.q); ep["n_open"] += 1
                else: ep["n_close"] += 1; ep["qty"] = max(ep["qty"] - abs(r.q), 0)
                ep["peak"] = max(ep["peak"], abs(new) * r.px)
                if abs(new) < 1e-9 or np.sign(new) != ep["side"]:
                    ep["t1"] = r.time; ep["last_px"] = r.px; E.append(ep); ep = None
                    if abs(new) > 1e-9: ep = dict(addr=a, coin=coin, side=np.sign(new), t0=r.time, n_open=1, n_close=0, pnl=0.0, fee=0.0, peak=abs(new) * r.px, mk=0, n=1, avg=r.px, qty=abs(new), add_better=0, add_worse=0, first_px=r.px)
            pos = new
X = pd.DataFrame(E); X["net"] = X.pnl - X.fee; X["hold_h"] = (X.t1 - X.t0) / 3.6e6; X["ret_bp"] = X.net / X.peak.clip(lower=1) * 1e4
X["hour"] = pd.to_datetime(X.t0, unit="ms", utc=True).dt.hour; X.to_csv("data_hl/episodes.csv.gz", index=False)
def summ(g):
    w = g[g.net > 0]; l = g[g.net <= 0]
    return pd.Series(dict(episodes=len(g), net_usd=g.net.sum(), win=len(w) / len(g) * 100, avg_win=w.net.mean(), avg_loss=l.net.mean(), payoff=w.net.mean() / abs(l.net.mean()) if len(l) and len(w) else np.nan,
        med_hold_h=g.hold_h.median(), hold_win_h=w.hold_h.median(), hold_loss_h=l.hold_h.median(), long_pct=(g.side > 0).mean() * 100, maker_pct=g.mk.sum() / g.n.sum() * 100,
        opens_per_ep=g.n_open.mean(), closes_per_ep=g.n_close.mean(), add_against_pct=g.add_better.sum() / max(g.add_better.sum() + g.add_worse.sum(), 1) * 100,
        med_ret_bp=g.ret_bp.median(), top_coin=g.groupby("coin").peak.sum().idxmax(), top_coin_share=g.groupby("coin").peak.sum().max() / g.peak.sum() * 100, coins=g.coin.nunique(),
        top5pct_share=g.net.nlargest(max(len(g) // 20, 1)).sum() / max(g.net.sum(), 1) * 100))
S = X.groupby("addr").apply(summ).reset_index(); S.to_csv("data_hl/trader_summary.csv", index=False)
pd.set_option("display.width", 260); print("traders", len(S), "episodes", len(X)); print(S.round(1).sort_values("net_usd", ascending=False).to_string(index=False))
print("\nMEDIAN TRADER:"); print(S.drop(columns=["addr", "top_coin"]).median().round(1).to_string())
print("\ncoin exposure (share of all peak notional):"); print((X.groupby("coin").peak.sum() / X.peak.sum() * 100).nlargest(15).round(1).to_string())
