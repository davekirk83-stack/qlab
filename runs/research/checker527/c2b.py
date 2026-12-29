"""Replay the engine's own decide() over the IG mid 5-min bars the live runner logged, and compare with the 10 live trades."""
import sys, types, glob, os, pandas as pd, numpy as np, warnings; warnings.filterwarnings("ignore")
sys.dont_write_bytecode = True
sys.modules["ig_mode"] = types.SimpleNamespace(OUT="/tmp/ck527", LIVE=False); sys.path.insert(0, "src"); import ig_noise_engine as N
cols = "ts,open,high,low,close,vol,delta,spread".split(",")
def bars(folder):
    fs = sorted(glob.glob(f"{folder}/bars_NQ_2026-*.csv")) + sorted(glob.glob(f"{folder}/recovered_bars_NQ_*.csv")) + sorted(glob.glob(f"{folder}/hist_cache/IX_D_NASDAQ_CASH_IP_5Min.csv"))
    out = []
    for f in fs:
        try:
            d = pd.read_csv(f, header=None, names=cols) if "hist_cache" not in f else pd.read_csv(f)
            if "hist_cache" in f: d = d.rename(columns={d.columns[0]: "ts"})[[c for c in cols if c in d.columns or c == "ts"]]
            d["src"] = 0 if "hist_cache" in f else 1; out.append(d)
        except Exception as e: print("skip", f, e)
    d = pd.concat(out); d = d[pd.to_numeric(d.open, errors="coerce").notna()]; d["ts"] = pd.to_datetime(d.ts, utc=True, format="mixed"); d = d.sort_values(["ts", "src"]).drop_duplicates("ts", keep="last").set_index("ts")
    for c in cols[1:]: d[c] = pd.to_numeric(d[c], errors="coerce")
    return d
B = bars("runs/ig_live"); print("IG live bars", B.index[0], B.index[-1], len(B))
ny = (B.index + pd.Timedelta(minutes=5)).tz_convert(N.TZ); cur = 0; pos = None; M = []
for i in range(len(B)):
    t = ny[i]; m = t.hour * 60 + t.minute; day = t.date()
    if t.weekday() >= 5 or day < pd.Timestamp("2026-12-01").date(): continue
    cm = N.close_minute(day)
    if cm is None: continue
    if m == cm and pos:
        M.append(dict(pos, exit_t=B.index[i] + pd.Timedelta(minutes=5), exit_mid=B.close.iloc[i], how="cash close")); pos = None; cur = 0; continue
    if m not in N.DECIDE or m >= cm: continue
    act, info = N.decide(B.iloc[:i + 1], m, day, cur)
    if act in ("EXIT", "REV_BUY", "REV_SELL") and pos: M.append(dict(pos, exit_t=B.index[i] + pd.Timedelta(minutes=5), exit_mid=B.close.iloc[i], how=act)); pos = None; cur = 0
    if act in ("BUY", "SELL", "REV_BUY", "REV_SELL"):
        cur = 1 if act.endswith("BUY") else -1; pos = dict(side=cur, entry_t=B.index[i] + pd.Timedelta(minutes=5), entry_mid=B.close.iloc[i], spread=B.spread.iloc[i])
    if isinstance(info, str) and "brake" in info and m == 600: print(day, info)
M = pd.DataFrame(M); M["pts_mid"] = M.side * (M.exit_mid - M.entry_mid); HS = 1.0   # IG cash-hours spread about 2 pts -> 1 pt each side
M["pts_model"] = M.pts_mid - 2 * HS
L = pd.read_csv("runs/ig_live/noise_trades.csv", parse_dates=["opened", "closed"]); L["k"] = L.opened.dt.floor("5min"); M["k"] = M.entry_t.dt.floor("5min")
J = M.merge(L, on="k", how="outer", suffixes=("_m", "_l")).sort_values("k")
J["slip_in"] = J.side_l * (J.entry - J.entry_mid); J["slip_out"] = -J.side_l * (J.exit - J.exit_mid); J["exit_same"] = (J.closed.dt.floor("5min") == J.exit_t.dt.floor("5min"))
pd.set_option("display.width", 250); pd.set_option("display.max_columns", 30)
print(J[["k", "side_m", "side_l", "entry_mid", "entry", "slip_in", "exit_mid", "exit", "slip_out", "exit_same", "pts_mid", "pts_model", "pts", "spread", "how_m", "how_l"]].round(1).to_string())
both = J.dropna(subset=["side_m", "side_l"])
print(f"\nmodel trades (IG bars, 1-29 Dec): {len(M)}; live trades: {len(L)}; matched on entry time: {len(both)}; model-only {J.side_l.isna().sum()}; live-only {J.side_m.isna().sum()}")
print(f"matched: live pts {both.pts.sum():+.1f}; model at mid {both.pts_mid.sum():+.1f}; model with 2pt round-trip {both.pts_model.sum():+.1f}; entry slip vs decision mid: mean {both.slip_in.mean():+.2f} pts (median {both.slip_in.median():+.2f}); exit slip mean {both.slip_out.mean():+.2f} (median {both.slip_out.median():+.2f}); round trip cost mean {(both.slip_in + both.slip_out).mean():.2f} pts = {(both.slip_in + both.slip_out).mean() / 27000 * 1e4:.2f} bp; assumed 0.87 bp = {0.87e-4 * 27000:.2f} pts")
print("all model trades at mid:", round(M.pts_mid.sum(), 1), "with cost", round(M.pts_model.sum(), 1), "| live all:", round(L.pts.sum(), 1))
print("delay of live entry after bar close (s):", (L.opened - L.k).dt.total_seconds().tolist())
D = bars("runs/ig_demo"); print("demo bars", D.index[0], D.index[-1], len(D))
