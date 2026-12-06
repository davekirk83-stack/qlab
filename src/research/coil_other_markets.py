"""Doc 361 - the coil book on other markets. DK 6 Dec 16:53: "Can we apply any of our new techniques to other books? Or new books?"
FIXED BEFORE THE RUN. The gates-off coil book exactly as on demo (doc 358): 5-minute bars; ATR 20; 5-bar coil <= 4 ATR; expansion >= 1.25; close beyond the
coil in the right half of the bar; no gates; one position; 5 a trading day; 5-bar cool-off; no entries 15:55-18:05 NY; flat 15:55 NY - the same clock for
every market (one rule, not tuned per market).
STOPS: his 50 / 47 / 27.5 points are for NQ. For another market they are multiplied by K = (that market's median 5-minute ATR20) / (NQ's), both measured
over 1 Jan 2024 to the end of the market's data, and then FIXED in points for that market (as his are for NQ).
DATA: Dukascopy 1-minute series resampled to 5-minute bars: US Tech 100 (control - must reproduce doc 358), US 500, Wall Street, Germany 40, gold.
PERIOD: 1 Jan 2024 to the end of each file (warm-up from Dec 2023). 2020-23 shown for the record only.
COSTS = IG's spread measured from our own logged bars (median by session, runs/ig_demo + runs/ig_live, Oct-Dec 2026), one spread per round trip:
  cash hours (9:30-16:00 NY) / evening (16:00-24:00 NY) / overnight (0:00-9:30 NY): NQ 1.2/2.2/2.2; US500 0.5/0.7/0.7; WALLST 2.4/5.3/4.0; DAX 3.1/5.5/1.5; GOLD 0.33/0.44/0.35.
PASS for a market to be built as a demo book: money after IG cost over 2024 to the end of its data AND in at least 2 of the 3 calendar years.
Within a minute the adverse extreme is taken first (doc 352a's caveat applies to every market). Money first. Not final until independently rebuilt."""
import sys, glob, numpy as np, pandas as pd
sys.path.insert(0, "src/research"); import coil_ignition_his_panel as HP
CE = HP.CE; TZ = CE.TZ
MK = {"NQ": ("USATECHIDXUSD", (1.2, 2.2, 2.2)), "US500": ("USA500IDXUSD", (0.5, 0.7, 0.7)), "WALLST": ("USA30IDXUSD", (2.4, 5.3, 4.0)), "DAX": ("DEUIDXEUR", (3.1, 5.5, 1.5)), "GOLD": ("XAUUSD", (0.33, 0.44, 0.35))}
def load(sym):
    fs = sorted(glob.glob(f"data_dukas/{sym}_*1m.csv.gz")) + glob.glob(f"data_dukas/{sym}_1m.csv.gz")
    m = pd.concat([pd.read_csv(f, usecols=["ts", "open", "high", "low", "close"], parse_dates=["ts"]) for f in sorted(set(fs))]).drop_duplicates("ts").set_index("ts").sort_index(); m.index = pd.to_datetime(m.index, utc=True); return m
def bars5(m):
    b = m.resample("5min", label="left", closed="left").agg({"open": "first", "high": "max", "low": "min", "close": "last"}).dropna(); b["vol"] = 1.0; b["delta"] = 0.0; return b
if __name__ == "__main__":
    base = dict(CE.P); M1 = {k: load(v[0]) for k, v in MK.items()}; B = {k: bars5(M1[k]) for k in MK}
    def med_atr(b, end):
        x = b[(b.index >= "2024-01-01") & (b.index <= end)]; return float(np.median(CE.wilder_atr(x.high.values, x.low.values, x.close.values, 20)[1]))
    for k in MK:
        b = B[k]; end = b.index[-1]; K = med_atr(b, end) / med_atr(B["NQ"], end); CE.P.update(base); CE.P.update(stop=50.0 * K, tact=47.0 * K, toff=27.5 * K)
        F = CE.features(b[b.index >= "2019-12-15"], -1.0); Kk = F[F.core != 0]; s = np.zeros(len(F), int); s[F.index.get_indexer(Kk.index)] = Kk.core.values; T = CE.simulate(F, s, M1[k])
        ny = T.t.dt.tz_convert(TZ); mn = ny.dt.hour * 60 + ny.dt.minute; c = MK[k][1]; T["cost"] = np.where((mn >= 570) & (mn < 960), c[0], np.where(mn >= 960, c[1], c[2])); T["ig"] = T.pts - T.cost
        A = T[T.t >= "2024-01-01"]; eq = A.ig.cumsum(); w = A.pts[A.pts > 0]; l = A.pts[A.pts <= 0]; px = float(b.close.iloc[-1]); y = A.t.dt.year
        print(f"\n{k}: K {K:.3f} -> stop {50*K:.1f}, arm {47*K:.1f}, trail {27.5*K:.1f} pts; data to {end.date()}")
        print(f"   2024-> : {len(A)} trades, {(A.pts > 0).mean():.1%} won, winner {w.mean():+.2f}, loser {l.mean():+.2f}, gross {A.pts.sum():+.1f}, AFTER IG {A.ig.sum():+.1f} pts ({A.ig.sum()/px*1e4:+.0f} bp of price), worst stretch {(eq - eq.cummax()).min():.1f}, cost share {A.cost.sum()/max(A.pts.sum(),1e-9):.0%} of gross")
        print("   after IG by year:", {int(v): round(float(A.ig[y == v].sum()), 1) for v in sorted(y.unique())}, "| 2020-23 for the record:", round(float(T.ig[T.t < "2024-01-01"].sum()), 1))
        nyA = A.t.dt.tz_convert(TZ); m2 = nyA.dt.hour * 60 + nyA.dt.minute; print("   by session after IG:", {"cash": round(float(A.ig[(m2 >= 570) & (m2 < 960)].sum()), 1), "evening": round(float(A.ig[m2 >= 960].sum()), 1), "overnight": round(float(A.ig[m2 < 570].sum()), 1)})
        A.to_csv(f"runs/research/coil_other_{k}.csv", index=False)
    CE.P.update(base)
