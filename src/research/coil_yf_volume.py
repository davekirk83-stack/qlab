"""Doc 474 (26 Dec 2026) - Coil volume gate, first test on data it has never seen, with FREE real volume.
Doc 473: on true CME volume (Apr-20 Nov 2026) coil signals whose bar volume was below 1.386x its 20-bar average lost; the rest made +4.0 a trade. Found in-sample.
Dukascopy tick volume and IG tick counts both failed as stand-ins. Yahoo's NQ=F five-minute bars carry CME volume for about the last 60 days
(data_nq_cache/nq_yf_5m.csv.gz, 15 Oct-24 Dec 2026; delayed quotes, so research only).
FIXED BEFORE THE RUN. The cut stays 1.386 - nothing is refitted.
A. Is Yahoo's volume the real thing? On bars shared with the true-flow file (15 Oct-20 Nov): rank correlation of volume surge (bar / mean of previous 20
   consecutive bars) and same-side-of-1.386 agreement, all bars and wide bars. MARK: rank >= 0.90 and agreement >= 90% on wide bars.
B. The unseen test: the coil book's REAL trades on IG (runs/ig_demo and runs/ig_live coil_trades.csv; a signal bar traded on both counts once, live's fill used),
   each tagged with Yahoo's volume surge on its signal bar. Points a trade (as booked by IG, after spread) below v at-or-above 1.386:
   (i) trades with signal bars after 20 Nov 2026 - unseen by doc 473; (ii) all real trades, for the record.
   READING: supports the gate if at-or-above beats below in (i). It is a few dozen trades: evidence, not proof. Nothing changes on any book from this run.
C. Also shown: every logged coil signal on demo after 20 Nov that the price rule rejected or skipped, by the same split (how many the gate would pass)."""
import numpy as np, pandas as pd
out = []
def P(*a):
    s = " ".join(str(x) for x in a); print(s); out.append(s)
def surge(v):
    s = v / v.rolling(20).mean().shift(1); t = pd.Series(v.index, index=v.index); return s.where((t - t.shift(20)) == pd.Timedelta(minutes=100))
CUT = 1.386
Y = pd.read_csv("data_nq_cache/nq_yf_5m.csv.gz", index_col=0, parse_dates=True); Y.index = pd.to_datetime(Y.index, utc=True); Y = Y[~Y.index.duplicated()].sort_index(); Y = Y[Y.vol > 0]; Y["ys"] = surge(Y.vol.astype(float))
T = pd.read_csv("data_nq_cache/nq_true_delta_5m.csv.gz", index_col=0, parse_dates=True); T.index = pd.to_datetime(T.index, utc=True); T["ts_"] = surge(T.vol.astype(float))
pc = T.close.shift(1); tr = np.maximum(T.high - T.low, np.maximum((T.high - pc).abs(), (T.low - pc).abs())); T["wide"] = tr >= 1.25 * tr.rolling(20).mean().shift(1)
J = Y.join(T[["ts_", "wide", "vol"]], how="inner", rsuffix="_t").dropna(subset=["ys", "ts_"])
P(f"Yahoo NQ=F 5-minute bars: {len(Y)} from {Y.index[0]} to {Y.index[-1]}")
P(f"A. shared bars {len(J)} ({J.index[0].date()} to {J.index[-1].date()}); Yahoo volume / true volume median {np.median(J.vol / J.vol_t):.2f}")
for nm, g in (("all bars", J), ("wide bars", J[J.wide])):
    P(f"   {nm:10s} n {len(g):5d}: surge rank correlation {g.ys.corr(g.ts_, method='spearman'):.3f}, same side of {CUT}: {100 * ((g.ys >= CUT) == (g.ts_ >= CUT)).mean():.0f}%")
w = J[J.wide]; okA = w.ys.corr(w.ts_, method="spearman") >= 0.90 and ((w.ys >= CUT) == (w.ts_ >= CUT)).mean() >= 0.90; P(f"   MARK: {'MET' if okA else 'NOT MET'}")
R = []
for d in ("ig_live", "ig_demo"):
    t = pd.read_csv(f"runs/{d}/coil_trades.csv", on_bad_lines="skip"); t["src"] = d; R.append(t)
R = pd.concat(R); R["sb"] = pd.to_datetime(R.signal_bar, utc=True, errors="coerce"); R["pts"] = pd.to_numeric(R.pts, errors="coerce"); R = R.dropna(subset=["sb", "pts"])
n_all = len(R); R = R.drop_duplicates("sb", keep="first").sort_values("sb"); R["ys"] = Y.ys.reindex(pd.DatetimeIndex(R.sb)).values
P(f"\nB. real IG coil trades: {n_all} rows, {len(R)} distinct signal bars ({R.sb.min().date()} to {R.sb.max().date()}); Yahoo surge known for {int(R.ys.notna().sum())}")
st = lambda g: f"n {len(g):3d}  {g.pts.mean():+6.1f} a trade  won {100 * (g.pts > 0).mean():.0f}%  total {g.pts.sum():+.0f}" if len(g) else "n 0"
K = R.dropna(subset=["ys"])
for nm, g in (("(i) signal bars after 20 Nov (unseen)", K[K.sb > "2026-11-20 23:59"]), ("(ii) all real trades", K)):
    P(f"   {nm}: all {st(g)}"); P(f"        below {CUT}: {st(g[g.ys < CUT])}"); P(f"        at or above: {st(g[g.ys >= CUT])}")
    for s_, h in g.groupby("src"): P(f"        {s_}: below {st(h[h.ys < CUT])} | at or above {st(h[h.ys >= CUT])}")
u = K[K.sb > "2026-11-20 23:59"]; gap = u[u.ys >= CUT].pts.mean() - u[u.ys < CUT].pts.mean(); P(f"   READING: gap (at-or-above minus below) on the unseen trades {gap:+.1f} points a trade -> {'supports the gate' if gap > 0 else 'does not support the gate'}")
P(f"   by thirds of surge on the unseen trades: " + " | ".join(f"{a:.2f}-{b:.2f}: {st(u[(u.ys >= a) & (u.ys < b)])}" for a, b in zip([0] + list(u.ys.quantile([1/3, 2/3])), list(u.ys.quantile([1/3, 2/3])) + [99])))
try:
    S = pd.read_csv("runs/ig_demo/coil_signals.csv", on_bad_lines="skip"); S["sb"] = pd.to_datetime(S.bar, utc=True, errors="coerce"); S = S[S.sb > "2026-11-20 23:59"]; S["ys"] = Y.ys.reindex(pd.DatetimeIndex(S.sb)).values
    P(f"\nC. demo signals logged after 20 Nov: {len(S)}; surge known {int(S.ys.notna().sum())}; at or above {CUT}: {100 * (S.ys.dropna() >= CUT).mean():.0f}%; by outcome: " + "; ".join(f"{k} n {len(g)} pass {100 * (g.ys.dropna() >= CUT).mean():.0f}%" for k, g in S.groupby(S.what.astype(str).str[:24]) if len(g) >= 8))
except Exception as e: P("C. signals file unreadable:", e)
# doc 476 (checker 475's terms): the standing unseen ledger. Cut 1.386 and 20-bar look-back fixed; first look at 200 read trades (keep if the gap is +15 or more, drop below +5); believed at about 750.
R["ys_prev"] = Y.ys.reindex(pd.DatetimeIndex(R.sb) - pd.Timedelta(minutes=5)).values; R["read"] = R.ys.notna(); R["side_of_cut"] = np.where(R.ys.isna(), "no reading", np.where(R.ys >= CUT, "at or above", "below"))
R[["sb", "src", "side", "pts", "how", "ys", "ys_prev", "side_of_cut"]].rename(columns={"sb": "signal_bar", "ys": "yahoo_volume_surge", "ys_prev": "surge_bar_before"}).to_csv("runs/research/coil_volume_ledger.csv", index=False)
P(f"\nLEDGER: {int(R.read.sum())} read trades of the 200 needed for a first look (750 to be believed); gap so far {gap:+.1f} points a trade")
open("runs/research/coil_yf_volume.txt", "w").write("\n".join(out) + "\n")
