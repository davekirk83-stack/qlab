"""Checker 412: the feed's own bid-ask spread by clock time, from a random sample of days of Dukascopy ASK minute candles joined to the BID bars."""
import sys, numpy as np, pandas as pd
sys.path.insert(0, "/home/claude/qlab/runs/research/checker412")
from load import load
a = pd.read_pickle("/tmp/claude-0/-home-claude/6103913e-5d93-5930-ba67-b97312457994/scratchpad/duka/ask_sample.pkl")
a.index = a.index.tz_localize("UTC"); b = load()
j = a.join(b[["open", "close"]], how="inner"); j["sp"] = 1e4 * (j.aopen - j.open) / j.open; j["spp"] = j.aopen - j.open
print("sample days", j.index.normalize().nunique(), "by year", j.groupby(j.index.year).apply(lambda z: z.index.normalize().nunique()).to_dict(), "bars", len(j))
ny = j.index.tz_convert("America/New_York"); ld = j.index.tz_convert("Europe/London")
j["nyt"] = ny.hour + ny.minute / 60; j["ldt"] = ld.hour + ld.minute / 60
def at(col, h, w=2 / 60):
    z = j[(j[col] >= h) & (j[col] < h + w)]; return z.sp.median(), z.sp.mean(), z.spp.median(), len(z)
print("spread at the open of the bar (ask open - bid open), median bp / mean bp / median $ / n bars (2-minute window from the time):")
for lbl, col, h in [("16:30 NY", "nyt", 16.5), ("16:55 NY", "nyt", 16 + 55 / 60), ("16:58 NY", "nyt", 16 + 58 / 60), ("18:00 NY", "nyt", 18), ("18:02 NY", "nyt", 18 + 2 / 60), ("18:05 NY", "nyt", 18 + 5 / 60), ("18:15 NY", "nyt", 18.25), ("18:30 NY", "nyt", 18.5), ("19:00 NY", "nyt", 19), ("20:00 NY", "nyt", 20), ("21:00 NY", "nyt", 21),
                    ("02:00 LDN", "ldt", 2), ("03:00 LDN", "ldt", 3), ("07:00 LDN", "ldt", 7), ("07:58 LDN", "ldt", 7 + 58 / 60), ("08:00 LDN", "ldt", 8), ("12:00 LDN", "ldt", 12), ("08:30 NY", "nyt", 8.5), ("15:00 NY", "nyt", 15)]:
    md, mn, dl, n = at(col, h); print(f"   {lbl:10s} {md:5.2f} / {mn:5.2f} bp   ${dl:.2f}   n {n}")
# per-day spread at key times -> implied bias of a bid-to-bid return
def perday(col, h, before=False):
    z = j[(j[col] >= h - (10 / 60 if before else 0)) & (j[col] < h + (0 if before else 10 / 60))]
    g = z.groupby(z.index.tz_convert("Europe/London").normalize().tz_localize(None) if col == "ldt" else (z.index.tz_convert("America/New_York").normalize().tz_localize(None)))
    return g.sp.last() if before else g.sp.first()
e19 = perday("nyt", 19); e1805 = perday("nyt", 18 + 5 / 60); e20 = perday("nyt", 20); e21 = perday("nyt", 21); e1630 = perday("nyt", 16.5); x8 = perday("ldt", 8, True)
print(f"per-day spread bp, mean: 16:30NY {e1630.mean():.2f} | 18:05NY {e1805.mean():.2f} | 19:00NY {e19.mean():.2f} | 20:00NY {e20.mean():.2f} | 21:00NY {e21.mean():.2f} | just before 08:00LDN {x8.mean():.2f}")
print("bid-to-bid return overstates the mid-to-mid return by (entry spread - exit spread)/2:")
for lbl, s_e, s_x in [("ASIA 19:00NY->08:00LDN", e19.mean(), x8.mean()), ("ASIA 18:05NY->08:00LDN", e1805.mean(), x8.mean()), ("ASIA 20:00NY->08:00LDN", e20.mean(), x8.mean()), ("GAP 16:30->19:00NY", e1630.mean(), e19.mean()), ("19:00->20:00NY", e19.mean(), e20.mean()), ("18:05->19:00NY", e1805.mean(), e19.mean())]:
    print(f"   {lbl:26s} entry {s_e:.2f} exit {s_x:.2f} -> bias {(s_e - s_x) / 2:+.2f}bp")
print("by year, spread at 19:00NY bp / $:", {int(y): (round(v.sp.median(), 2), round(v.spp.median(), 2)) for y, v in j[(j.nyt >= 19) & (j.nyt < 19 + 5 / 60)].groupby(j[(j.nyt >= 19) & (j.nyt < 19 + 5 / 60)].index.year)})
print("by year, spread 12:00 LDN bp / $:", {int(y): (round(v.sp.median(), 2), round(v.spp.median(), 2)) for y, v in j[(j.ldt >= 12) & (j.ldt < 12 + 5 / 60)].groupby(j[(j.ldt >= 12) & (j.ldt < 12 + 5 / 60)].index.year)})
