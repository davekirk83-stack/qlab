from common import *
from common import _first
import warnings; warnings.filterwarnings("ignore")
out = []
def P(*a):
    s = " ".join(str(x) for x in a); print(s, flush=True); out.append(s)
def p1_table(S, cost=C1, rm=60, fm=15):
    """S: list (day, m, D). One row per session with a first break of the first-rm-minutes range."""
    rows = []
    for day, m, D in S:
        o, h, l, c = D[:4]; ir = int(np.searchsorted(m, rm)); i15 = int(np.searchsorted(m, fm))
        if i15 < 1 or ir <= i15 or ir >= len(c) - 5: continue
        f15 = np.sign(c[i15 - 1] - o[0]); H, L = h[:ir].max(), l[:ir].min(); W = H - L
        if W <= 0: continue
        fh = np.sign(c[ir - 1] - o[0]); x = dict(day=day, y=day.year, f15=f15, fh=fh, Wp=W / o[0])
        # direction-only trades: enter at 09:45 / 10:30 open in the f15 direction, stop W away, to the close; and without a stop
        if f15 != 0:
            e = o[i15]; x["d945"] = fast(D, i15, int(f15), e, e - f15 * W, None, None, cost)[0] * 1e4; x["d945ns"] = (f15 * (c[-1] / e - 1) - 2 * cost) * 1e4
            e = o[ir]; x["d1030"] = fast(D, ir, int(f15), e, e - f15 * W, None, None, cost)[0] * 1e4; x["d1030ns"] = (f15 * (c[-1] / e - 1) - 2 * cost) * 1e4
        if fh != 0: e = o[ir]; x["h1030"] = fast(D, ir, int(fh), e, e - fh * W, None, None, cost)[0] * 1e4
        fb = first_break(h, l, o, ir, len(c), H, L)
        if fb:
            k, s, e = fb; far = L if s == 1 else H; x.update(side=s, k=m[k], bp=fast(D, k, s, e, far, None, None, cost)[0] * 1e4, bp_neu=fast(D, k, s, e, far, None, None, cost, "neutral")[0] * 1e4, entry=e, nostop=(s * (c[-1] / e - 1) - 2 * cost) * 1e4)
        rows.append(x)
    return pd.DataFrame(rows)
def line(lab, df, col="bp"):
    df = df.dropna(subset=[col]); P(f"  {lab:58s} {fmt(summ(df, col))}")
def block(name, S, cost=C1):
    T = p1_table(S, cost); B = T.dropna(subset=["bp"]); w = B[B.f15 == B.side]; a = B[B.f15 == -B.side]
    P(f"\n--- {name}: sessions {len(T)}, years {T.y.min()}-{T.y.max()}"); line("P1 WITH the first 15 minutes", w); line("   against the first 15 minutes", a); line("   all first breaks", B)
    line("   P1 up (15m up, break up)", w[w.side == 1]); line("   P1 down (15m down, break down)", w[w.side == -1])
    P("   P1 by year: " + " | ".join(f"{y} {g.bp.mean():+.1f}" for y, g in w.groupby("y")))
    return T
q = load_alpaca("QQQ"); Q = [(day, m, mkD(o, h, l, c)) for day, m, o, h, l, c, v, ok in days_cash(q) if ok]
TQ = block("QQQ 1m (the proposer's market)", Q); TQ.to_csv(HERE + "p1_qqq_table.csv", index=False)
res = {"QQQ": TQ}
for sym in ("SPY", "IWM"):
    d = load_alpaca(sym); S = [(day, m, mkD(o, h, l, c)) for day, m, o, h, l, c, v, ok in days_cash(d) if ok]; res[sym] = block(f"{sym} 1m Alpaca (unseen)", S)
n5 = load_nq5(); S = [(day, m, mkD(o, h, l, c)) for day, m, o, h, l, c in sessions(n5, 570, 390, 0) if day.weekday() < 5 and len(c) >= 74 and m[0] == 0]
res["NQ5"] = block("Nasdaq futures 5-minute file, NY hours 2020-26 (same index as QQQ, later years only: NOT independent)", S)
def duk(sym, start, length, tz, lab, minb):
    d = load_dukas(sym); S = [(day, m, mkD(o, h, l, c)) for day, m, o, h, l, c in sessions(d, start, length, 0, tz) if day.weekday() < 5 and len(c) >= minb and m[0] == 0]
    res[sym] = block(lab, S); return S
duk("USATECHIDXUSD", 570, 390, None, "Dukascopy Nasdaq CFD 1m, NY hours 2020-26 (same index: NOT independent)", 370)
duk("USA500IDXUSD", 570, 390, None, "Dukascopy S&P 500 CFD 1m, NY hours 2020-26", 370)
duk("USA30IDXUSD", 570, 390, None, "Dukascopy Dow CFD 1m, NY hours 2020-26", 370)
duk("USSC2000IDXUSD", 570, 390, None, "Dukascopy Russell 2000 CFD 1m, NY hours 2020-26", 370)
duk("DEUIDXEUR", 540, 510, "Europe/Berlin", "Dukascopy DAX CFD 1m, 09:00-17:29 Frankfurt, own first hour, 2020-26", 480)
duk("GBRIDXGBP", 480, 510, "Europe/London", "Dukascopy FTSE CFD 1m, 08:00-16:29 London, own first hour", 480)
duk("FRAIDXEUR", 540, 510, "Europe/Paris", "Dukascopy CAC CFD 1m, 09:00-17:29 Paris, own first hour", 480)
# pooled unseen: daily mean across independent-ish markets
P("\n--- POOLED, unseen markets only (one row per market-day; t on the day-average to allow for same-day correlation)")
for lab, syms in (("US non-Nasdaq: SPY, IWM (2016-26)", ["SPY", "IWM"]), ("US CFDs: S&P, Dow, Russell (2020-26)", ["USA500IDXUSD", "USA30IDXUSD", "USSC2000IDXUSD"]), ("Europe: DAX, FTSE, CAC", ["DEUIDXEUR", "GBRIDXGBP", "FRAIDXEUR"])):
    X = pd.concat([res[s].dropna(subset=["bp"]).assign(mk=s) for s in syms]); w = X[X.f15 == X.side]; dm = w.groupby("day").bp.mean().reset_index(); dm["y"] = dm.day.dt.year
    P(f"  {lab:44s} trades {len(w)} mean {w.bp.mean():+.2f}bp | day-average: {fmt(summ(dm))}")
    a = X[X.f15 == -X.side]; dm = a.groupby("day").bp.mean().reset_index(); dm["y"] = dm.day.dt.year; P(f"  {'   against':44s} trades {len(a)} mean {a.bp.mean():+.2f}bp | day-average: {fmt(summ(dm))}")
# ---------- placebo on QQQ
B = TQ.dropna(subset=["bp"]).copy(); B = B[B.f15 != 0]; real = B[B.f15 == B.side].bp.mean(); nreal = (B.f15 == B.side).sum(); rng = np.random.default_rng(535)
P(f"\n--- PLACEBO (QQQ): the first-15-minute direction replaced by a random direction with the same up/down mix")
for lab, within in (("shuffled across all days", False), ("shuffled within each year", True)):
    ms = []; ts_ = []
    for _ in range(500):
        f = B.f15.values.copy()
        if within:
            for y in B.y.unique(): ix = np.where(B.y.values == y)[0]; f[ix] = rng.permutation(f[ix])
        else: f = rng.permutation(f)
        x = B.bp.values[f == B.side.values]; ms.append(x.mean()); ts_.append(tstat(x))
    ms = np.array(ms); P(f"  {lab}: real {real:+.2f}bp (n {nreal}); placebo mean {ms.mean():+.2f}, sd {ms.std():.2f}, 95th pct {np.percentile(ms,95):+.2f}, max {ms.max():+.2f}; share of 500 placebos >= real: {(ms>=real).mean():.3f}; placebo t>=2.0: {(np.array(ts_)>=2.0).mean():.3f}")
# with-minus-against difference, the cleanest test of the 15-minute clue
w = B[B.f15 == B.side].bp; a = B[B.f15 == -B.side].bp; se = (w.var() / len(w) + a.var() / len(a)) ** .5; P(f"  WITH minus AGAINST: {w.mean()-a.mean():+.2f}bp, t {(w.mean()-a.mean())/se:+.2f}")
for nm, T in res.items():
    b = T.dropna(subset=["bp"]); b = b[b.f15 != 0]; w = b[b.f15 == b.side].bp; a = b[b.f15 == -b.side].bp; se = (w.var() / len(w) + a.var() / len(a)) ** .5; P(f"     {nm:16s} with-minus-against {w.mean()-a.mean():+6.2f}bp t {(w.mean()-a.mean())/se:+.2f}")
# ---------- is P1 just 'trade with the first 15 minutes'?
P("\n--- IS P1 JUST 'TRADE WITH THE FIRST 15 MINUTES'? (QQQ, after cost, stop = first-hour range width from entry unless stated)")
T = TQ[TQ.f15 != 0].copy(); isP1 = (T.side == T.f15) & T.bp.notna(); isAg = (T.side == -T.f15) & T.bp.notna(); nob = T.bp.isna()
line("enter 09:45 with the 15m direction, ALL days", T, "d945"); line("   same, no stop", T, "d945ns")
line("enter 10:30 with the 15m direction, ALL days", T, "d1030"); line("   same, no stop", T, "d1030ns")
line("enter 10:30 with the FIRST HOUR's direction, ALL days", TQ[TQ.fh != 0], "h1030")
line("P1 days only: P1 itself (enter on the break)", T[isP1], "bp"); line("P1 days only: enter 09:45 with 15m direction", T[isP1], "d945"); line("P1 days only: enter 10:30 with 15m direction", T[isP1], "d1030")
line("days the break went AGAINST: enter 10:30 with 15m dir", T[isAg], "d1030"); line("days with no break: enter 10:30 with 15m dir", T[nob], "d1030")
x = T[isP1]; P(f"  P1 days: correlation of P1 result with the 10:30-entry result {x.bp.corr(x.d1030):.2f}, with the 09:45-entry result {x.bp.corr(x.d945):.2f}; P1 minus 10:30-entry {(x.bp-x.d1030).mean():+.2f}bp (t {tstat(x.bp-x.d1030):+.2f})")
# first hour direction vs 15m
Bq = TQ.dropna(subset=["bp"]); line("break WITH the first HOUR's direction (open to 10:29)", Bq[Bq.fh == Bq.side]); line("break AGAINST the first hour's direction", Bq[Bq.fh == -Bq.side])
line("break with first hour AND with first 15m", Bq[(Bq.fh == Bq.side) & (Bq.f15 == Bq.side)]); line("break with first hour, against first 15m", Bq[(Bq.fh == Bq.side) & (Bq.f15 == -Bq.side)]); line("break against first hour, with first 15m", Bq[(Bq.fh == -Bq.side) & (Bq.f15 == Bq.side)])
# neighbours of the 15-minute choice: 5, 10, 15, 20, 30, 45 minutes
P("\n--- neighbours: 'first N minutes' instead of 15 (QQQ) and first-hour range replaced by 30/45/90 minutes")
for fm in (5, 10, 15, 20, 30, 45):
    t_ = p1_table(Q, C1, 60, fm).dropna(subset=["bp"]); line(f"first {fm} minutes WITH the first-hour break", t_[t_.f15 == t_.side])
for rm in (30, 45, 90):
    t_ = p1_table(Q, C1, rm, 15).dropna(subset=["bp"]); line(f"first 15 minutes WITH the first-{rm}-minute break", t_[t_.f15 == t_.side])
w = Bq[Bq.f15 == Bq.side]; line("P1 neutral fill rule", w, "bp_neu"); line("P1 with no stop at all", w, "nostop")
line("P1 excluding 2022", w[w.y != 2022]); line("P1 excluding 2018 and 2022", w[~w.y.isin([2018, 2022])])
line("P1 break before 11:00", w[w.k < 90]); line("P1 break 11:00-13:00", w[(w.k >= 90) & (w.k < 210)]); line("P1 break after 13:00", w[w.k >= 210])
bs = np.array([w.bp.sample(len(w), replace=True, random_state=i).mean() for i in range(2000)]); P(f"  P1 bootstrap 95% interval for the mean: {np.percentile(bs,2.5):+.2f} to {np.percentile(bs,97.5):+.2f}bp; trimmed mean without best/worst 1%: {w.bp[(w.bp>w.bp.quantile(.01))&(w.bp<w.bp.quantile(.99))].mean():+.2f}")
open(HERE + "out_s4.txt", "w").write("\n".join(out))
