"""Checker 553: independent recomputation of the last-5-minutes move for end-of-day noise-momentum positions.
Own method: plain dict lookup of the 1-minute bar by its NY start time (bars are stamped at bar START):
  price at 15:55 NY = close of the bar stamped 15:54; price at 16:00 = close of the bar stamped 15:59.
Also a second definition (open of the bar stamped 15:55) and a bootstrap, as cross-checks."""
import gzip, csv, math, random, datetime as dt
from zoneinfo import ZoneInfo
NY = ZoneInfo("America/New_York"); NDX = 25300.0
want = {(15, 54), (15, 59), (15, 55), (15, 49), (15, 50)}; px = {}; op = {}
with gzip.open("data_alpaca/QQQ_1m.csv.gz", "rt") as f:
    r = csv.reader(f); next(r)
    for row in r:
        hh = int(row[0][11:13])
        if hh not in (19, 20): continue                      # 15:xx NY is 19:xx or 20:xx UTC
        t = dt.datetime.fromisoformat(row[0].replace("Z", "+00:00")).astimezone(NY)
        if (t.hour, t.minute) in want: px[(t.date(), t.hour, t.minute)] = float(row[4]); op[(t.date(), t.hour, t.minute)] = float(row[1])
rows = []
with open("runs/research/nm_exit_fixes_base_trades.csv") as f:
    for tr in csv.DictReader(f):
        if tr["why"] != "end of day": continue
        t = dt.datetime.fromisoformat(tr["exit_t"]).astimezone(NY)
        rows.append((t.date(), t.hour * 60 + t.minute, int(float(tr["side"])), float(tr["exit"])))
print("end-of-day trades:", len(rows), "| exit bar start minute (NY) counts:", {m: sum(1 for x in rows if x[1] == m) for m in sorted({x[1] for x in rows})})
def stats(v):
    n = len(v); m = sum(v) / n; sd = math.sqrt(sum((x - m) ** 2 for x in v) / (n - 1)); return m, m / sd * math.sqrt(n), n
def show(lab, v, yrs):
    m, t, n = stats(v); h1 = [x for x, y in zip(v, yrs) if y < 2021]; h2 = [x for x, y in zip(v, yrs) if y >= 2021]
    random.seed(1); bs = sorted(sum(random.choices(v, k=n)) / n for _ in range(4000))
    print(f"{lab}: mean {m:+.2f}bp = {m/1e4*NDX:+.2f} pts at {NDX:.0f}, t {t:+.2f}, n {n}; 2016-20 {stats(h1)[0]/1e4*NDX:+.2f} pts (n {len(h1)}), 2021-26 {stats(h2)[0]/1e4*NDX:+.2f} pts (n {len(h2)}); "
          f"95% range of the mean {bs[100]/1e4*NDX:+.1f} to {bs[3900]/1e4*NDX:+.1f} pts; share of trades where the last 5 min helped {sum(1 for x in v if x > 0)/n:.0%}; sd per trade {math.sqrt(sum((x-m)**2 for x in v)/(n-1))/1e4*NDX:.0f} pts")
    return m
v = []; yrs = []; v2 = []; v10 = []; y10 = []; miss = 0
for d, m, side, ex in rows:
    if m != 955: continue                                    # full sessions (last 5-min bar starts 15:55)
    a, b = px.get((d, 15, 54)), px.get((d, 15, 59))
    if a is None or b is None: miss += 1; continue
    v.append((b / a - 1) * side * 1e4); yrs.append(d.year)
    o = op.get((d, 15, 55))
    if o: v2.append((b / o - 1) * side * 1e4)
    c = px.get((d, 15, 49))
    if c: v10.append((b / c - 1) * side * 1e4); y10.append(d.year)
print("full-session end-of-day trades:", len(v) + miss, "missing a 15:54 or 15:59 bar:", miss)
show("15:55 -> 16:00 (close of 15:54 bar to close of 15:59 bar), x side", v, yrs)
show("same, from the OPEN of the 15:55 bar", v2, yrs[:len(v2)] if len(v2) == len(v) else [2021] * len(v2))
show("15:50 -> 16:00 (flag = 10)", v10, y10)
