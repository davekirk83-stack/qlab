"""Doc 539 (checker 539): PAPER ledger, no orders. Long US crude for 4 hours on each supply-at-risk event the war watch logs,
entered at the time the watch actually saw it. Rule fixed 1 Jan 2027:
  qualifies : a row the watch wrote (considered log, strike ledger or war ledger) with supply = 1; at most one a day
  confirm   : crude above its price 60 minutes before the watch saw it, and not already up more than 3% on that price
  entry     : first 5-minute bar after seen_utc (Yahoo CL=F); exit 4 hours later or at the last bar before a gap of an hour; stop 1% below entry
  cost      : 2bp a side.  Rows that fail the confirmation are kept with the reason, so the log shows what was passed over.
History says to expect about +25bp a trade if seen within 45 minutes, nothing if later (checker 539). Judge at 15 trades."""
import os, sys, pandas as pd, numpy as np
D = "runs/research/gold_oil_brief/"; OUT = "runs/geo_oil_paper/"; os.makedirs(OUT, exist_ok=True)
def rows():
    r = []
    for f, tcol in (("war_considered.csv", "seen_utc"), ("strike_paper_ledger.csv", "detected_utc"), ("war_ledger.csv", "detected_utc")):
        if not os.path.exists(D + f): continue
        x = pd.read_csv(D + f, on_bad_lines="skip"); tcol = tcol if tcol in x.columns else x.columns[0]
        x = x[x[tcol] != tcol]; x["seen"] = pd.to_datetime(x[tcol], utc=True, errors="coerce"); x["sup"] = pd.to_numeric(x.get("supply"), errors="coerce")
        for _, e in x[(x.sup == 1) & x.seen.notna()].iterrows(): r.append((e.seen, str(e.get("event"))[:140], f))
    r = pd.DataFrame(r, columns=["seen", "event", "src"]).sort_values("seen"); return r.groupby(r.seen.dt.date).head(1) if len(r) else r
def price(px, e):
    s = e.seen; a = px[px.index > s]; b = px[px.index <= s - pd.Timedelta(minutes=60)]
    base = dict(seen_utc=s.strftime("%Y-%m-%dT%H:%MZ"), event=e.event, source=e.src)
    if not len(a) or (a.index[0] - s) > pd.Timedelta(minutes=30) or not len(b): return {**base, "status": "no price at the time (market shut or data missing)"}
    ent = float(a.iloc[0]); pre = float(b.iloc[-1]); run = ent / pre - 1; base.update(entry_utc=a.index[0].strftime("%Y-%m-%dT%H:%MZ"), entry=round(ent, 2), move_before_pct=round(run * 100, 2))
    if run <= 0: return {**base, "status": "passed: crude not above its price an hour before"}
    if run > 0.03: return {**base, "status": "passed: crude already up more than 3%"}
    w = a[a.index <= a.index[0] + pd.Timedelta(hours=4)]; gap = np.where(np.diff(w.index.values).astype("timedelta64[m]").astype(int) > 60)[0]
    if len(gap): w = w.iloc[:gap[0] + 1]
    if px.index[-1] < a.index[0] + pd.Timedelta(hours=4) and not len(gap): return {**base, "status": "open"}
    hit = w[w <= ent * 0.99]; ex = float(hit.iloc[0]) if len(hit) else float(w.iloc[-1])
    return {**base, "exit_utc": (hit.index[0] if len(hit) else w.index[-1]).strftime("%Y-%m-%dT%H:%MZ"), "exit": round(ex, 2), "stopped": bool(len(hit)), "net_bp": round((ex / ent - 1) * 1e4 - 4, 1), "status": "closed"}
def main():
    ev = rows(); old = pd.read_csv(OUT + "ledger.csv") if os.path.exists(OUT + "ledger.csv") else pd.DataFrame()
    done = set(old[old.status != "open"].seen_utc) if len(old) else set(); out = [r for r in old.to_dict("records") if r["seen_utc"] in done] if len(old) else []
    todo = ev[~ev.seen.dt.strftime("%Y-%m-%dT%H:%MZ").isin(done)] if len(ev) else ev
    if len(todo):
        import yfinance as yf
        px = yf.download("CL=F", period="60d", interval="5m", progress=False, auto_adjust=False)["Close"].squeeze().dropna(); px.index = px.index.tz_convert("UTC") if px.index.tz is not None else px.index.tz_localize("UTC")
        out += [price(px, e) for _, e in todo.iterrows()]
    L = pd.DataFrame(out); L.to_csv(OUT + "ledger.csv", index=False); c = L[L.status == "closed"] if len(L) else L
    open(OUT + "latest.md", "w").write(f"# Oil on a geopolitical headline - paper only (doc 539)\n\nEvents the watch logged with oil supply at risk: {len(L)}. Traded on paper and closed: {len(c)}" + (f", average {c.net_bp.mean():+.1f}bp after cost, total {c.net_bp.sum():+.0f}bp, won {(c.net_bp > 0).mean():.0%}, worst {c.net_bp.min():+.0f}bp." if len(c) else ".") + "\n\nJudged at 15 closed trades. History: about +25bp a trade when seen within 45 minutes, nothing later.\n\n" + (L.to_string(index=False) if len(L) else ""))
    print(open(OUT + "latest.md").read()[:1500])
if __name__ == "__main__": main()
