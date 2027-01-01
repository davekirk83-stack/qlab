"""Doc 543: PAPER ledger, no orders. Gold: fade a big 5-minute jump in Asian hours (22:00-07:00 UTC).
Rule as judged (runs/research/gold_asia_fade/RULES.md): jump = 5-minute change >= 8 x the average absolute 5-minute change of the previous 5 days;
one per 4 hours; enter against it at the next 5-minute close (history used 1 minute later); out at the pre-jump price or after 4 hours; no stop; 1.5bp a side.
History: 2020-22 +14bp a trade, judged 2023-26 +4.2bp (t 0.7), 34 trades a year. Judge the ledger at 40 trades. Yahoo GC=F 5-minute bars (from 1 Jan 2027)."""
import os, numpy as np, pandas as pd
OUT = "runs/gold_asia_fade_paper/"; START = pd.Timestamp(os.environ.get("GAF_START", "2027-01-01"), tz="UTC"); K = 8; COST = 1.5
def trades(px):
    t = px.index; v = px.values; n = len(v); r5 = np.full(n, np.nan); ok = np.r_[False, (t[1:] - t[:-1]) == pd.Timedelta(minutes=5)]; r5[ok] = v[ok] / v[np.where(ok)[0] - 1] - 1
    scale = pd.Series(np.abs(r5)).rolling(1440, min_periods=600).mean().shift(1).values; R = []; last = pd.Timestamp("2000-01-01", tz="UTC")
    for i in np.where((np.abs(r5) / scale >= K) & ((t.hour >= 22) | (t.hour < 7)) & (t >= START))[0]:
        if t[i] - last < pd.Timedelta(hours=4): continue
        last = t[i]; side = -int(np.sign(r5[i])); e = v[i]; pre = v[i - 1]; w = px[(t > t[i]) & (t <= t[i] + pd.Timedelta(hours=4))]
        row = dict(jump_utc=t[i].strftime("%Y-%m-%dT%H:%MZ"), side="long" if side == 1 else "short", jump_bp=round(abs(r5[i]) * 1e4, 1), entry=round(e, 1), target=round(pre, 1))
        if t[-1] < t[i] + pd.Timedelta(hours=4): R.append({**row, "status": "open"}); continue
        if not len(w): continue
        hit = w[w >= pre] if side == 1 else w[w <= pre]; ex = pre if len(hit) else float(w.iloc[-1])
        R.append({**row, "exit": round(ex, 1), "hit_target": bool(len(hit)), "net_bp": round(side * (ex / e - 1) * 1e4 - 2 * COST, 1), "status": "closed"})
    return pd.DataFrame(R)
def main():
    import yfinance as yf
    os.makedirs(OUT, exist_ok=True); px = yf.download("GC=F", period="60d", interval="5m", progress=False, auto_adjust=False)["Close"].squeeze().dropna(); px.index = px.index.tz_convert("UTC") if px.index.tz is not None else px.index.tz_localize("UTC")
    new = trades(px); old = pd.read_csv(OUT + "ledger.csv") if os.path.exists(OUT + "ledger.csv") else pd.DataFrame()
    if len(old): old = old[(old.status == "closed") & ~old.jump_utc.isin(new.jump_utc if len(new) else [])]
    L = pd.concat([old, new]).sort_values("jump_utc") if len(old) or len(new) else new; L.to_csv(OUT + "ledger.csv", index=False); c = L[L.status == "closed"] if len(L) else L
    open(OUT + "latest.md", "w").write("# Gold: fade the big Asian-hours jumps - paper only (doc 543)\n\n" + (f"Closed trades {len(c)}: average {c.net_bp.mean():+.1f}bp after cost, total {c.net_bp.sum():+.0f}bp, won {(c.net_bp > 0).mean():.0%}, worst {c.net_bp.min():+.0f}bp.\n\n" if len(c) else "No closed trades yet.\n\n") + "Judged at 40 trades. History: +4.2bp a trade 2023-26 (+14bp 2020-22).\n\n" + (L.to_string(index=False) if len(L) else ""))
if __name__ == "__main__": main()
