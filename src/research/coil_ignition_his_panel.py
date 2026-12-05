"""Doc 352 part 3 - his CoilIgnition study with the inputs HE ran it with, not the defaults in the source file.
Doc 350 ran the source defaults and got 101 trades in 8 months. His own post of the study running (29 Jul 2026, IMG_4638) shows the input line
(20, 5, 4, 1.25, 0.5, 0.05, 1, 40, 0, 200, 188, 110, No, 40, ...) and his stat sheet for it (IMG_4635): 1-27 Jan 2026, 85 trades (about 4.5 a day),
55.29% won, average winner $1,007 (50 pts), average loser -$872 (44 pts), largest loser -$1,010 (50 pts), net +$14,175 (+709 pts, +8.3 a trade).
In the source's input order that line reads: ATR length 20; contraction lookback 5 bars; max contraction 4.0; min expansion 1.25; min close position 0.5;
min delta share 0.05; size 1; target 40 x ATR (in effect none); time stop 0 (off); hard stop 200 ticks (50 pts - matches his largest loser and the
13 Oct stop); trail arms at 188 ticks (47 pts); trails 110 ticks (27.5 pts); break-even lock No. Inputs after the 14th are not visible: the source
defaults are used (5 trades a day, 5-bar cooloff, trend gate ON with EMA 36/72, range-expansion gate ON at 1.3, efficiency OFF).
FIXED BEFORE THE RUN: exactly those settings, src/research/coil_ignition_exact.py machinery unchanged (signal on bar close, next 1-minute open,
1-minute path, flat 15:55 NY). One config judged. Shown beside it, not picked from: trend gate off; range-expansion gate off; both off.
DATA: true CME order flow, Apr-20 Nov 2026 (and 8-31 Mar 2026 from the Q1 file). CHECK AGAINST HIM: trades a day, win rate, winner, loser and
points a trade beside his January sheet (a different month - profile comparison only).
PASS to carry forward: money after IG cost over Apr-Nov 2026 AND profile within reach of his (3-6 trades a day, 50-60% won). Money first.
Not final until an independent checker has rebuilt it."""
import glob, sys, numpy as np, pandas as pd
sys.path.insert(0, "src/research"); import coil_ignition_exact as CE
CE.P.update(dict(atr=20, coil=5, maxc=4.0, minexp=1.25, cpos=0.5, dsh=0.05, stop=50.0, tact=47.0, toff=27.5, tgt=40.0, tbars=10**6, maxd=5, cool=5))
if __name__ == "__main__":
    fs = sorted(set(glob.glob("data_dukas/USATECHIDXUSD_*1m.csv.gz")) | set(glob.glob("data_dukas/USATECHIDXUSD_1m.csv.gz")))
    m1 = pd.concat([pd.read_csv(f, usecols=["ts", "open", "high", "low", "close"], parse_dates=["ts"]) for f in fs]).drop_duplicates("ts").set_index("ts").sort_index(); m1.index = pd.to_datetime(m1.index, utc=True)
    def load(f):
        t = pd.read_csv(f, index_col=0, parse_dates=True); t["delta"] = t.buy.astype("int64") - t.sell.astype("int64"); t.index = pd.to_datetime(t.index, utc=True); return t
    for nm, f in (("Apr-20 Nov 2026", "data_nq_cache/nq_true_delta_5m.csv.gz"), ("8-31 Mar 2026", "data_nq_cache/nq_true_delta_5m_2026q1.csv.gz")):
        t = load(f); F = CE.features(t, CE.P["dsh"]); K = F[F.core != 0]; days = len(set(F.index.tz_convert(CE.TZ).date[F.index.dayofweek < 5]))
        print(f"\n== {nm}: {days} weekdays, core setups {len(K)} ({len(K)/days:.1f}/day) ==")
        for lab, mask in (("HIS PANEL (trend + range-exp gates on)", K.pHTF & K.pR), ("trend gate off", K.pR), ("range-exp gate off", K.pHTF), ("both gates off", K.pHTF | True)):
            s = np.zeros(len(F), int); s[F.index.get_indexer(K.index[mask.values])] = K.core[mask.values].values; T = CE.simulate(F, s, m1); CE.rep(T, lab, days)
            if lab.startswith("HIS") and len(T):
                ig = T.pts - np.where(T.cash, 1.2, 2.2); eq = ig.cumsum(); print(f"     worst stretch after IG {(eq - eq.cummax()).min():.0f} pts; mean hold {T.mins.mean():.0f} min")
                if nm.startswith("Apr"):
                    T.to_csv("runs/research/coil_ignition_his_panel_true.csv", index=False)
                    print("     his located fills present:", {ts: bool(((T.t - pd.Timestamp(ts, tz='UTC')).abs() <= pd.Timedelta(minutes=1)).any()) for ts in ("2026-10-13 22:25", "2026-10-14 00:10", "2026-10-14 01:25", "2026-10-01 06:40", "2026-10-01 08:10", "2026-11-05 03:55", "2026-08-26 02:25")})
                    x = T[(T.t >= "2026-10-13 22:00") & (T.t <= "2026-10-14 02:10")]; print("     13 Oct evening:", [(str(a)[11:16], int(b), round(c, 1), d) for a, b, c, d in zip(x.t, x.side, x.pts, x.how)])
