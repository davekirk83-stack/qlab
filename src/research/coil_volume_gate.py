"""Doc 473 (26 Dec 2026) - Coil: a volume-surge gate that needs no paid data.
coil_flow_log.py (true CME flow, Apr-Nov 2026): the one flow reading that met its mark was ACTIVITY, not direction - trades whose signal bar's
volume was in the lowest third against the previous 20 bars (below about 1.4x) lost 4.0 points a trade after IG cost (H1 -6.7, H2 -1.3);
the rest made +4.0 (H1 +4.1, H2 +3.9). His blueprint names "activity surge" as a trigger input. March (83 trades) did not agree.
Volume, unlike aggressor side, has a free stand-in: the Dukascopy 1-minute series carries tick volume back to 2020 (and IG's stream gives tick counts).
FIXED BEFORE THE RUN.
BOOK: the live price-only coil rule exactly (coil_vol_stop.py control C0: stop 50 / arm 47 / trail 27.5, both gates, 5 a day, cool-off 5 bars).
vs = signal-bar volume / mean volume of the previous 20 five-minute bars (Dukascopy tick volume).
STEP 0 (is the stand-in any good): on the true-flow trades of coil_flow_log (runs/research/coil_flow_log_trades.csv), correlation of Dukascopy vs with
  true vs, and the thirds table again with Dukascopy vs. If the low third is not the worst in H1 and H2, say so - the long test below is then a weak one.
STEP 1: CUT = the lower-third point of vs on the control's 2024 trades (nothing later is looked at to set it).
GATE: take a signal only if vs >= CUT. Full re-simulation (a skipped signal frees the slot for a later one, as it would live).
JUDGED ON: 2025 (Jan-Nov) and the test year Dec 2025 - end of data; 2024 shown, it set the cut.
PASS (gate goes on the DEMO coil book; live changes only on DK's word): after IG cost the gated book makes more money in 2025 AND in the test year,
and its worst stretch over 2024-26 is no deeper than the control's. Money first. Not final until independently rebuilt."""
import sys, numpy as np, pandas as pd
sys.path.insert(0, "src/research"); import coil_vol_stop as VS, nq_complete as NC, glob
CE = VS.CE; out = []
def P(*a):
    s = " ".join(str(x) for x in a); print(s); out.append(s)
if __name__ == "__main__":
    fs = sorted(set(glob.glob("data_dukas/USATECHIDXUSD_*1m.csv.gz")) | set(glob.glob("data_dukas/USATECHIDXUSD_1m.csv.gz")))
    mv = pd.concat([pd.read_csv(f, usecols=["ts", "vol"], parse_dates=["ts"]) for f in fs]).drop_duplicates("ts").set_index("ts").sort_index(); mv.index = pd.to_datetime(mv.index, utc=True)
    v5 = mv.vol.resample("5min", label="left", closed="left").sum()
    m1 = NC.minutes(); b = NC.bars5(m1, "2023-12-15"); v = v5.reindex(b.index).fillna(0.0); vs = (v / v.rolling(20).mean().shift(1)).values
    # ---- step 0
    L = pd.read_csv("runs/research/coil_flow_log_trades.csv", parse_dates=["t"]); sb = pd.DatetimeIndex((L.t - pd.Timedelta(minutes=5)).dt.floor("5min"))
    L["dvs"] = pd.Series(vs, index=b.index).reindex(sb).values; ok = L.dvs.notna() & L.vsurge.notna(); h1 = L.t < "2026-08-01"
    P(f"STEP 0: Dukascopy volume surge v true CME volume surge on {int(ok.sum())} trades: correlation {np.corrcoef(L.dvs[ok], L.vsurge[ok])[0, 1]:.2f}, rank {L.dvs[ok].corr(L.vsurge[ok], method='spearman'):.2f}")
    q1, q2 = L.dvs.quantile([1 / 3, 2 / 3]); L["b"] = np.where(L.dvs <= q1, 0, np.where(L.dvs <= q2, 1, 2)); st = lambda g: f"{g.ig.mean():+5.1f} ({100 * (g.pts > 0).mean():.0f}%, n {len(g)})"
    for k, nm in enumerate(("low", "mid", "high")): P(f"   Dukascopy vs {nm:4s}: all {st(L[L.b == k])} | H1 {st(L[h1 & (L.b == k)])} | H2 {st(L[~h1 & (L.b == k)])}" + (f"   cuts {q1:.2f} / {q2:.2f}" if k == 0 else ""))
    # ---- step 1
    F = CE.features(b, -1.0); K = F[F.core != 0]; s = np.zeros(len(F), int); mk = (K.pHTF & K.pR).values; s[F.index.get_indexer(K.index[mk])] = K.core[mk].values
    f50 = lambda a: 50.0; f47 = lambda a: 47.0; f27 = lambda a: 27.5; END = str((b.index[-1] + pd.Timedelta(days=1)).date())
    def run(sig):
        T = VS.simulate(F, sig, m1, f50, f47, f27); T = T[T.t >= "2024-01-01"].reset_index(drop=True); T["ig"] = T.pts - np.where(T.cash, 1.2, 2.2); return T
    C = run(s); sbc = pd.DatetimeIndex((C.t - pd.Timedelta(minutes=5)).dt.floor("5min")); C["vs"] = pd.Series(vs, index=b.index).reindex(sbc).values
    CUT = float(C.vs[C.t < "2025-01-01"].quantile(1 / 3)); P(f"\nSTEP 1: CUT (lower third of the control's 2024 trades) = {CUT:.3f}")
    G = run(np.where(vs >= CUT, s, 0))
    def row(T, a, z):
        m = (T.t >= a) & (T.t < z); x = T[m]; eq = x.ig.cumsum(); return f"n {len(x):4d} won {100 * (x.pts > 0).mean():.0f}%  {x.ig.sum():+7.0f} pts ({x.ig.mean():+.2f} a trade)  worst stretch {(eq - eq.cummax()).min():+6.0f}"
    PER = (("2024 (set the cut)", "2024-01-01", "2025-01-01"), ("2025 Jan-Nov", "2025-01-01", "2025-12-01"), ("test year Dec 2025-", "2025-12-01", END), ("ALL 2024-26", "2024-01-01", END))
    for nm, a, z in PER: P(f"{nm:20s} control {row(C, a, z)} | gated {row(G, a, z)}")
    tot = lambda T, a, z: T.ig[(T.t >= a) & (T.t < z)].sum(); dd = lambda T: (T.ig.cumsum() - T.ig.cumsum().cummax()).min()
    ok = tot(G, "2025-01-01", "2025-12-01") > tot(C, "2025-01-01", "2025-12-01") and tot(G, "2025-12-01", END) > tot(C, "2025-12-01", END) and dd(G) >= dd(C)
    P(f"control's own trades by vs third (cuts from 2024): " + " | ".join(f"{nm} " + ", ".join(f"{lab} {C.ig[(C.t >= a) & (C.t < z) & m_].mean():+.1f} (n {int(((C.t >= a) & (C.t < z) & m_).sum())})" for lab, m_ in (("below cut", C.vs < CUT), ("above", C.vs >= CUT))) for nm, a, z in PER[:3]))
    P(f"by year after IG: control {C.ig.groupby(C.t.dt.year).sum().round(0).astype(int).to_dict()} | gated {G.ig.groupby(G.t.dt.year).sum().round(0).astype(int).to_dict()}")
    P(f"PASS: {ok}"); G.to_csv("runs/research/coil_volume_gate_trades.csv", index=False)
    open("runs/research/coil_volume_gate.txt", "w").write("\n".join(out) + "\n")
