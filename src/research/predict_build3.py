"""Doc 413 - prediction system build 3, base layer (DK 21 Dec: "I want to create a system for predicting moves on any commodity or stock or crypto";
18:30 "I think you're doing the arbitrary killing exercise again" / "And not working hard enough").
Build 3 starts from what the independent rebuild (doc 407a) showed DOES work - simple fixed signals - and asks, class by class, which of them predict the
next 5 trading days. NO fitting: every threshold below is a textbook value fixed in advance, so there is nothing to overfit and no sorting with hindsight.
SIGNALS (known at the close):
 DIP      RSI(2) below 10                      RUN      RSI(2) above 90
 DIP_UP   RSI(2) below 10, close above 200-day DIP_DN   RSI(2) below 10, close below 200-day
 HIGH50   close is the highest of 50 days      LOW50    close is the lowest of 50 days
 RSI14_70 RSI(14) above 70                     RSI14_30 RSI(14) below 30
SCORE (two measures; "edge" = within the same date against the other markets of the class, i.e. which market; "timing" = signal days against all days,
 i.e. when; a signal is WORKING if either passes the same mark) per class and signal, unseen by construction (no fitting): average move over the next 5 days after the signal, entered at the NEXT day's close
(one-day delay, so no same-day timing advantage), against the average 5-day move on all days; t on the per-date difference (date-clustered);
years in which the signal beat the all-days average; last 5 years alone.
A signal is WORKING in a class when: edge over all-days has t above 3, right in at least two-thirds of years, and positive in the last 5 years.
(8 signals x 4 classes = 32 cells; t above 3 is the allowance for that.) Working signals feed the daily scan (runs/predict/scan_latest.md).
Costs are not in the scorecard (this is the prediction layer); a book built on a signal is costed separately. Not final until independently rebuilt."""
import sys, os, numpy as np, pandas as pd
sys.path.insert(0, "src/research"); import predict_system as P
U = P.universe(); U = U[0] if isinstance(U, tuple) else U
# 22 Dec, after the independent check (doc 413):
#  - commodities are scored on exchange-traded funds only (no futures roll in the price; the futures result was a roll artefact). WOOD left out (timber shares).
#  - shares are scored only on days the share was an S&P 500 member (data_stocks_sp500_membership.csv), so today's-winners hindsight is removed.
#  - every t is across years (one observation a year); the first versions overstated t by treating overlapping weeks and correlated markets as independent.
import glob as _g
U["commodities"] = {}
for f_ in sorted(_g.glob("data_commod/ETF_*.csv")):
    n_ = f_.split("/")[-1].replace(".csv", "")
    if n_ == "ETF_WOOD": continue
    d_ = pd.read_csv(f_, index_col=0, parse_dates=True).rename(columns=str.lower)[["open", "high", "low", "close"]].apply(pd.to_numeric, errors="coerce").dropna()
    if len(d_) > 600: U["commodities"][n_] = d_[d_.close > 0]
MEM = pd.read_csv("data_stocks_sp500_membership.csv", parse_dates=["start_date", "end_date"])
def member_mask(n, index):
    m = MEM[MEM.ticker == n]; ok = np.zeros(len(index), bool)
    for _, r in m.iterrows(): ok |= (index >= r.start_date) & ((index <= r.end_date) if pd.notna(r.end_date) else True)
    return ok
os.makedirs("runs/predict", exist_ok=True)
def sig(d):
    c = d.close; x = c.diff()
    def rsi(n): u = x.clip(lower=0).ewm(alpha=1 / n, adjust=False).mean(); dn = (-x.clip(upper=0)).ewm(alpha=1 / n, adjust=False).mean(); return 100 - 100 / (1 + u / dn.replace(0, np.nan))
    r2, r14 = rsi(2), rsi(14); ma = c.rolling(200).mean()
    S = pd.DataFrame({"DIP": r2 < 10, "RUN": r2 > 90, "DIP_UP": (r2 < 10) & (c > ma), "DIP_DN": (r2 < 10) & (c < ma), "HIGH50": c >= c.rolling(50).max(), "LOW50": c <= c.rolling(50).min(),
                      "RSI14_70": r14 > 70, "RSI14_30": r14 < 30}, index=d.index)
    S[ma.isna()] = False; S["fwd"] = c.shift(-6) / c.shift(-1) - 1; return S
res = []; today = []; work = {}
for cls, mk in U.items():
    Z = pd.concat([(sig(d).assign(mkt=n)[member_mask(n, d.index)] if cls == "shares" else sig(d).assign(mkt=n)) for n, d in mk.items() if len(d) > 300]); Z.index.name = "date"; Z = Z.reset_index()
    last = Z.groupby("mkt").tail(1); last = last[last.date >= last.date.max() - pd.Timedelta(days=5)]; Zf = Z.dropna(subset=["fwd"]); Zf = Zf[Zf.date >= Zf.date.min() + pd.Timedelta(days=300)]
    base_d = Zf.groupby("date").fwd.mean(); allm = Zf.fwd.mean()
    for s in ["DIP", "RUN", "DIP_UP", "DIP_DN", "HIGH50", "LOW50", "RSI14_70", "RSI14_30"]:
        x = Zf[Zf[s]]
        if len(x) < 100: continue
        dd = x.groupby("date").fwd.mean() - base_d.reindex(x.date.unique()).values if False else (x.groupby("date").fwd.mean() - base_d).dropna()
        yr = dd.groupby(dd.index.year).mean(); t = yr.mean() / (yr.std() / len(yr) ** .5);   # t across YEARS (each year one observation): the plainest honest unit
        l5 = dd[dd.index.year >= dd.index.year.max() - 4].mean()
        # TIMING measure (added after the first run showed the within-date measure cannot see signals that fire on every market at once, e.g. index dips):
        # signal-day average against the all-days average, in monthly blocks (5-day windows overlap, so months are the independent unit)
        sd = x.groupby("date").fwd.mean() - allm; mb = sd.groupby(sd.index.to_period("M")).mean(); tt = 0.0
        ya = x.groupby(x.date.dt.year).fwd.mean() - Zf.groupby(Zf.date.dt.year).fwd.mean(); ya = ya.dropna(); tl5 = ya[ya.index >= ya.index.max() - 4].mean(); te = x.fwd.mean() - allm; tt = ya.mean() / (ya.std() / len(ya) ** .5)   # t across years of the yearly gap (signal days minus all days in that year)
        tok = bool(abs(tt) > 3 and (np.sign(ya) == np.sign(te)).mean() >= 2 / 3 and np.sign(tl5) == np.sign(te))
        up = (x.fwd > 0).mean(); ok = bool(abs(t) > 3 and max((yr > 0).mean(), (yr < 0).mean()) >= 2 / 3 and np.sign(l5) == np.sign(dd.mean()))
        res.append(dict(cls=cls, signal=s, n=len(x), after=100 * x.fwd.mean(), alldays=100 * allm, edge=100 * dd.mean(), t=t, yrs=f"{int((np.sign(yr)==np.sign(dd.mean())).sum())}/{len(yr)}", last5=100 * l5, up=100 * up, working=ok, timing_edge=100 * te, timing_t=tt, timing_yrs=f"{int((np.sign(ya)==np.sign(te)).sum())}/{len(ya)}", timing_last5=100 * tl5, timing_working=tok))
        if ok or tok: work[(cls, s)] = 100 * (te if tok else dd.mean())
    # Independent check (doc 413, 21 Dec): only these survive its fault tests and are shown; the rest stay on the scorecard, not in the scan.
    SHOW = {("indices", "RSI14_30"): "oversold - bounce more likely (low confidence)", ("indices", "LOW50"): "oversold - bounce more likely (low confidence)",
            ("shares", "RUN"): "overbought - do not chase (lags other shares; too small to trade)", ("shares", "HIGH50"): "overbought - do not chase (lags other shares; too small to trade)"}
    work = {k: v for k, v in work.items() if k in SHOW}
    for (c_, s), e in work.items():
        if c_ == cls:
            for _, r in last[last[s]].iterrows(): today.append(dict(cls=cls, mkt=r.mkt, date=str(r.date.date()), signal=s, edge_5d=round(e, 2), calls=SHOW[(cls, s)]))
R = pd.DataFrame(res); pd.set_option("display.width", 250); print(R.round(2).to_string(index=False)); R.round(3).to_csv("runs/predict/build3_scorecard.csv", index=False)
T = pd.DataFrame(today)
with open("runs/predict/scan_latest.md", "w") as f:
    f.write("# Prediction scan (build 3 base layer; signals that pass their class's scorecard) - calls for the next 5 trading days\n\nEdge = average 5-day move after the signal minus the average 5-day move on all days, history. Not costed. No orders.\n\n")
    f.write(T.sort_values(["cls", "edge_5d"], ascending=[True, False]).to_markdown(index=False) if len(T) else "No working signal is on today.\n")
print(len(T), "calls today"); print(T.groupby(["cls", "signal", "date"]).size() if len(T) else "")
