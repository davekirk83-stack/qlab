"""Doc 418, part 3 (22 Dec 2026): PRE-FOMC DRIFT (Lucca & Moench 2015, published; never run here). Written and committed BEFORE the first run.
Mechanism: dealers/investors pay a premium to hold equity risk through the scheduled announcement uncertainty; US stocks rise in the 24h before the 14:00 NY statement.
RULE: long US500 (and, separately, US Tech 100) at the 14:00 NY bar open on the trading day BEFORE a scheduled FOMC statement day, exit at the 13:59 NY bar close on the statement day
(before the statement; no event risk held). Dates: src/fomc.py (2018-2026-09) + 2026-10-28 (federalreserve.gov calendar read 22 Dec); the unscheduled 2020-03-15 is excluded.
Data: Dukascopy 1-min, 2020-26 only (so about 54 meetings: UNDER 100 trades, cannot pass the evidence mark; money question first). Cost: IG spread (US500 0.4, US Tech 1.0) + 3bp overnight funding.
BENCHMARK: the same 14:00-to-13:59-next-day window on every other trading day (non-FOMC, non-day-before-FOMC). Report mean bp, net bp, hit rate, worst, by year, t of FOMC minus benchmark.
PASS (to paper tracking): net mean > 0 and above benchmark in both halves (2020-22/2023-26). No other settings.
"""
import sys, numpy as np, pandas as pd
sys.path.insert(0, "src"); import fomc
F = set(d.date() for d in pd.DatetimeIndex(fomc.FOMC) if d.date() != pd.Timestamp("2020-03-15").date()) | {pd.Timestamp("2026-10-28").date(), pd.Timestamp("2020-03-18").date()}  # FIX after checker 418a: fomc.py had 03-15 not 03-18
out = []
for nm, f, sp in (("US500", "USA500IDXUSD_1m", 0.4), ("USTECH", "USATECHIDXUSD_1m", 1.0)):
    d = pd.concat([pd.read_csv(f"data_dukas/{x}.csv.gz", usecols=["ts", "open", "close"], parse_dates=["ts"]) for x in (f, f.replace("_1m", "_fill_1m"))]).drop_duplicates("ts").sort_values("ts")  # fill file added (afternoon holes)
    d["ts"] = d.ts.dt.tz_localize("UTC").dt.tz_convert("America/New_York"); d = d.set_index("ts")
    a = d.open[(d.index.hour == 14) & (d.index.minute == 0)]; b = d.close[(d.index.hour == 13) & (d.index.minute == 59)]
    a.index = a.index.normalize().tz_localize(None); b.index = b.index.normalize().tz_localize(None)
    days = sorted(set(a.index) & set(b.index)); rows = []
    for i in range(len(days) - 1):
        s, e = days[i], days[i + 1]
        if e != s + pd.offsets.BDay(1) or e not in b.index: continue   # STRICT next business day only (checker 418a: multi-day windows inflated it)
        r = 1e4 * (b[e] / a[s] - 1) - 1e4 * sp / a[s] - 3.0
        rows.append((s, e, r, e.date() in F))
    T = pd.DataFrame(rows, columns=["s", "e", "net", "fomc"]); T["year"] = T.e.dt.year
    f_ = T[T.fomc]; o = T[~T.fomc]; diff = f_.net.mean() - o.net.mean(); se = np.sqrt(f_.net.var() / len(f_) + o.net.var() / len(o))
    out.append(f"{nm}: FOMC windows n {len(f_)} net {f_.net.mean():+.1f}bp (median {f_.net.median():+.1f}, hit {100*(f_.net>0).mean():.0f}%, worst {f_.net.min():+.0f}) | benchmark n {len(o)} net {o.net.mean():+.1f}bp | diff {diff:+.1f}bp t {diff/se:+.2f}")
    for lab, m1 in (("2020-22", lambda x: x.year <= 2022), ("2023-26", lambda x: x.year >= 2023)):
        ff = f_[m1(f_)]; oo = o[m1(o)]; out.append(f"   {lab}: FOMC n {len(ff)} net {ff.net.mean():+.1f}bp  benchmark {oo.net.mean():+.1f}bp")
    out.append("   by year FOMC: " + " ".join(f"{y}:{g.net.mean():+.0f}({len(g)})" for y, g in f_.groupby("year")))
    f_.assign(t0=f_.s, t1=f_.e, bp=f_.net).to_csv(f"runs/research/pre_fomc_{nm}.csv", index=False)
s = "\n".join(out); print(s); open("runs/research/pre_fomc.txt", "w").write(s)
