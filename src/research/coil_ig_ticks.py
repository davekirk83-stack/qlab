"""Doc 474 (26 Dec 2026) - Coil: can IG's own tick counts stand in for exchange volume?  (follows doc 473: with TRUE CME volume, coil signals on a
bar whose volume was below ~1.4x its 20-bar average lost money and the rest made +4.0 a trade; Dukascopy tick volume failed as a stand-in, r 0.52.)
The IG stream's 5-minute bar logs (runs/ig_demo/bars_*.csv, runs/ig_live/bars_*.csv: ts, o, h, l, c, ticks, delta, spread) already hold a tick count per bar.
FIXED BEFORE THE RUN.
A. Agreement: on bars present in both the IG logs and the true-flow file (to 20 Nov 2026), surge = this bar / mean of the previous 20 bars, counted only where
   those 21 bars are consecutive five-minute bars. Report correlation and rank correlation of IG tick surge with true CME volume surge, on all bars and on
   wide bars (range >= 1.25 x the average true range of the previous 20 - the kind coil signals come from), and how often the two agree on which side of 1.386
   (the true-volume cut of doc 473) a wide bar falls. Demo and live logs pooled (demo first, live fills gaps).
B. Outcome on IG's own record: every coil signal logged on demo and live (coil_signals.csv) with its bar's IG tick surge; closed coil trades (coil_trades.csv)
   split at the median surge of taken signals: points a trade below v above. Small sample; shown, not judged.
MARK: A is useful if rank correlation on wide bars is at least 0.75 and side-agreement at least 80%. If met, the IG-tick gate is registered for a silent
(log-only) run on the demo coil book; if not, IG ticks join Dukascopy as a failed stand-in and the gate waits for real volume."""
import glob, numpy as np, pandas as pd
out = []
def P(*a):
    s = " ".join(str(x) for x in a); print(s); out.append(s)
def bars(d):
    fs = sorted(glob.glob(f"runs/{d}/bars_*.csv")); x = pd.concat([pd.read_csv(f, header=None, names=["ts", "o", "h", "l", "c", "ticks", "delta", "spread"]) for f in fs])
    x["ts"] = pd.to_datetime(x.ts, utc=True, errors="coerce"); return x.dropna(subset=["ts"]).drop_duplicates("ts").set_index("ts").sort_index()
def surge(v):
    s = v / v.rolling(20).mean().shift(1); t = pd.Series(v.index, index=v.index); ok = (t - t.shift(20)) == pd.Timedelta(minutes=100); return s.where(ok)
D, Lv = bars("ig_demo"), bars("ig_live"); B = pd.concat([D, Lv[~Lv.index.isin(D.index)]]).sort_index(); B = B[pd.to_numeric(B.ticks, errors="coerce") > 0]; B["ticks"] = B.ticks.astype(float)
P(f"IG bar logs: demo {len(D)} bars {D.index[0].date()} to {D.index[-1].date()}; live {len(Lv)} bars {Lv.index[0].date()} to {Lv.index[-1].date()}; pooled {len(B)}")
T = pd.concat([pd.read_csv(f, index_col=0, parse_dates=True) for f in ("data_nq_cache/nq_true_delta_5m_2026q1.csv.gz", "data_nq_cache/nq_true_delta_5m.csv.gz")]); T.index = pd.to_datetime(T.index, utc=True); T = T[~T.index.duplicated()].sort_index()
B["igs"] = surge(B.ticks); T["ts_"] = surge(T.vol.astype(float)); pc = T.close.shift(1); tr = np.maximum(T.high - T.low, np.maximum((T.high - pc).abs(), (T.low - pc).abs())); T["wide"] = tr >= 1.25 * tr.rolling(20).mean().shift(1)
J = B.join(T[["ts_", "wide", "vol"]], how="inner").dropna(subset=["igs", "ts_"])
P(f"\nA. bars in both with 21 consecutive bars on each side: {len(J)} ({J.index[0].date()} to {J.index[-1].date()})")
for nm, g in (("all bars", J), ("wide bars", J[J.wide])):
    ag = ((g.igs >= 1.386) == (g.ts_ >= 1.386)).mean(); P(f"   {nm:10s} n {len(g):5d}: correlation {np.corrcoef(g.igs, g.ts_)[0, 1]:.2f}, rank {g.igs.corr(g.ts_, method='spearman'):.2f}, raw ticks v raw volume rank {g.ticks.corr(g.vol, method='spearman'):.2f}, same side of 1.386: {100 * ag:.0f}%"
      f" (true below the cut {100 * (g.ts_ < 1.386).mean():.0f}%, IG below {100 * (g.igs < 1.386).mean():.0f}%)")
w = J[J.wide]; okA = w.igs.corr(w.ts_, method="spearman") >= 0.75 and ((w.igs >= 1.386) == (w.ts_ >= 1.386)).mean() >= 0.80
q = w.igs.quantile((w.ts_ < 1.386).mean()); P(f"   IG surge level that cuts off the same share of wide bars as 1.386 does on true volume: {q:.2f}; agreement at that level {100 * ((w.igs >= q) == (w.ts_ >= 1.386)).mean():.0f}%")
P(f"   MARK (rank >= 0.75 and agreement >= 80% on wide bars): {'MET' if okA else 'NOT MET'}")
P("\nB. IG's own coil record (small):")
for d in ("ig_demo", "ig_live"):
    try:
        S = pd.read_csv(f"runs/{d}/coil_signals.csv"); tc = [c for c in S.columns if "ts" in c.lower() or "time" in c.lower()][0]; S["ts"] = pd.to_datetime(S[tc], utc=True, errors="coerce"); S["igs"] = B.igs.reindex(pd.DatetimeIndex(S.ts)).values
        wc = [c for c in S.columns if c.lower() in ("why", "result", "status", "outcome")]; P(f"   {d}: {len(S)} signals logged, columns {list(S.columns)[:12]}; surge known for {int(S.igs.notna().sum())}; median surge {S.igs.median():.2f}; below {q:.2f}: {100 * (S.igs < q).mean():.0f}%")
        if wc: P("      by outcome: " + "; ".join(f"{k[:28]} n {len(g)} median surge {g.igs.median():.2f}" for k, g in S.groupby(S[wc[0]].astype(str).str[:28]) if len(g) >= 5))
        Tr = pd.read_csv(f"runs/{d}/coil_trades.csv"); P(f"      trades file columns: {list(Tr.columns)}; rows {len(Tr)}")
    except Exception as e: P(f"   {d}: could not read ({e})")
open("runs/research/coil_ig_ticks.txt", "w").write("\n".join(out) + "\n")
