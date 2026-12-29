"""Check 1b: can Score's EXIT fills be assessed? Rebuild the stop the engine had on IG from its own rules + the logged 5-min bars, compare with the exit fill."""
import pandas as pd, numpy as np, glob, sys
R = "/home/claude/qlab/runs/"; which = sys.argv[1] if len(sys.argv) > 1 else "ig_live"
COLS = ["ts", "open", "high", "low", "close", "vol", "delta", "spread"]
b = pd.concat([pd.read_csv(f, header=None, names=COLS) for f in sorted(glob.glob(R + which + "/bars_NQ_2026-12-*.csv"))]); b = b[b.ts != "ts"]
b.index = pd.to_datetime(b.ts, utc=True, format="ISO8601"); b = b[COLS[1:]].astype(float); b = b[~b.index.duplicated(keep="last")].sort_index()
t = pd.read_csv(R + which + "/score_trades.csv"); sg = pd.read_csv(R + which + "/score_signals.csv"); sg = sg[sg.what == "taken"].reset_index(drop=True)
sg["bar"] = pd.to_datetime(sg.bar, utc=True); t["opened"] = pd.to_datetime(t.opened, utc=True); t["closed"] = pd.to_datetime(t.closed, utc=True)
rows = []
for _, r in t.iterrows():
    sb = (r.opened.floor("5min") - pd.Timedelta(minutes=5)); m = sg[sg.bar == sb]
    if not len(m) or sb not in b.index: rows.append(dict(opened=r.opened, note="no signal row/bar")); continue
    atr = float(m.atr.iloc[0]); s = int(r.side); px = float(r.entry); close = float(r.signal_close); spr = float(r.spread)
    stopd = max(45.0, 1.5 * atr); ig = round(close - s * stopd, 1); st = px - s * stopd; best = px; be = False
    exit_bar = r.closed.floor("5min") - pd.Timedelta(minutes=5) if (r.closed - r.closed.floor("5min")).total_seconds() < 120 else r.closed.floor("5min")
    T = sb + pd.Timedelta(minutes=5); moved = 0; hit = None
    while T <= exit_bar:
        if T not in b.index: T += pd.Timedelta(minutes=5); continue
        bar = b.loc[T]
        if (s == 1 and bar.low <= ig) or (s == -1 and bar.high >= ig):
            if hit is None: hit = T
        if T == exit_bar: break
        fav = bar.high if s == 1 else bar.low; best = max(best, fav) if s == 1 else min(best, fav); new = st
        if not be and s * (best - px) >= 25.0: be = True; new = px + s * spr
        if be:
            tr = best - s * atr
            if s * (tr - new) > 0: new = tr
        if abs(new - st) >= 0.5 and (new - st) * s > 0:
            if s * (bar.close - new) > 0: st = new; ig = round(new, 1); moved += 1      # IG rejects a stop on the wrong side of the market (engine keeps the old one)
        T += pd.Timedelta(minutes=5)
    eb = b.loc[exit_bar] if exit_bar in b.index else None
    rows.append(dict(opened=r.opened.strftime("%m-%d %H:%M"), side=s, atr=atr, stopd=round(stopd, 1), entry=px, pts=r.pts, exit=r.exit, ig_stop=ig, moved=moved, be=be,
                     exit_slip=round(s * (ig - float(r.exit)), 1), in_bar=bool(eb is not None and eb.low - 3 <= r.exit <= eb.high + 3), first_touch=(hit.strftime("%H:%M") if hit is not None else "none"), exit_bar=exit_bar.strftime("%H:%M"),
                     kind=("initial" if moved == 0 else "BE/trail")))
x = pd.DataFrame(rows); pd.set_option("display.width", 250); print(x.to_string())
ok = x[x.exit_slip.abs() <= 15]
print(f"\n{which}: trades {len(x)}; exit within 15 pts of my rebuilt stop: {len(ok)}; exit slip (side x (stop - exit), + = worse) on those: mean {ok.exit_slip.mean():+.2f} median {ok.exit_slip.median():+.2f} max {ok.exit_slip.max():+.1f} min {ok.exit_slip.min():+.1f}")
for k, g in x.groupby("kind"): 
    gg = g[g.exit_slip.abs() <= 15]; print(f"  {k}: n {len(g)}, matched {len(gg)}, mean slip {gg.exit_slip.mean():+.2f}, pts total {g.pts.sum():+.1f}")
print("stop distance pts: mean", x.stopd.mean().round(1), "max", x.stopd.max(), "| atr mean", x.atr.mean().round(1), "max", x.atr.max(), "| worst loss pts", x.pts.min())
x.to_csv(f"score_exit_rebuild_{which}.csv", index=False)
