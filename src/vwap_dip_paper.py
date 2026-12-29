"""Doc 523 - PAPER ledger (no orders; Binance public 15-minute bars): crypto dip under the day's average price on a day already up 2%.
Rule frozen 29 Dec 2026 in src/research/vwap_dip_spot.py (day up 2%, bid 2.5 bar-ranges under the day's VWAP, sell at VWAP / day end / close-stop).
Logged beside it: the deeper bid (3.0 bar-ranges), which checker 523 found the only neighbour positive in all of 2024-26. Counted from 30 Dec 2026.
Independent check: made money on unseen years but faded (2024 +1.04% a trade, 2025 +0.14%, 2026 -0.03%); a few market-wide days carry it.
STILL TO ADD: what Revolut X itself did on each signal (its 1-minute low against the bid, spread) - the Binance fill is the model, not the venue.
Judged at 50 signals. Writes runs/vwap_dip_paper/ledger.csv and latest.md."""
import os, sys, json, time, urllib.request, pandas as pd, numpy as np, warnings; warnings.filterwarnings("ignore")
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, os.path.join(ROOT, "src", "research")); os.chdir(ROOT)
from vwap_dip_spot import sim, COINS
START = pd.Timestamp(os.environ.get("VDP_START", "2026-12-30"), tz="UTC")
def bars(c):
    out = []; st = int((START - pd.Timedelta(days=3)).timestamp() * 1000)
    while True:
        r = None
        for a in range(4):
            try: r = json.load(urllib.request.urlopen(f"https://data-api.binance.vision/api/v3/klines?symbol={c}USDT&interval=15m&startTime={st}&limit=1000", timeout=30)); break
            except Exception: time.sleep(2 + a)
        if not r: break
        out += r; st = r[-1][0] + 900000
        if len(r) < 1000: break
    d = pd.DataFrame(out).iloc[:, :6]; d.columns = ["t", "o", "h", "l", "c", "v"]; d.index = pd.to_datetime(d.t, unit="ms", utc=True); d = d[["o", "h", "l", "c", "v"]].astype(float)
    return d[d.index + pd.Timedelta(minutes=15) <= pd.Timestamp.now(tz="UTC")]
rows = []; asof = None
for c in COINS:
    try: d = bars(c)
    except Exception as e: print("skipped", c, str(e)[:60]); continue
    if len(d) < 200: continue
    asof = d.index[-1] if asof is None else max(asof, d.index[-1])
    for depth, lab in ((2.5, "book"), (3.0, "deeper")):
        T = sim(d, 0.02, depth, 12); T = T[T.t >= START]; rows.append(T.assign(coin=c, line=lab))
L = pd.concat(rows, ignore_index=True) if rows else pd.DataFrame(columns=["t", "r", "why", "bar", "dayup", "bars", "coin", "line"])
if len(L): L["cluster"] = L.groupby(["line", "t"]).coin.transform("count")
os.makedirs("runs/vwap_dip_paper", exist_ok=True); L.to_csv("runs/vwap_dip_paper/ledger.csv", index=False, float_format="%.5g")
def summ(g): return "0 trades" if not len(g) else f"{len(g)} trades, {(g.r > 0).mean():.0%} won, {g.r.mean():+.2f}% each, total {g.r.sum():+.1f}% of a position (at a tenth of the pot each: {g.r.sum() / 10:+.2f}% of the pot)"
B = L[L.line == "book"] if len(L) else L; D2 = L[L.line == "deeper"] if len(L) else L
o = [f"# Crypto dip-on-an-up-day paper book (Binance 15-minute bars to {asof:%Y-%m-%d %H:%M} UTC)" if asof is not None else "# Crypto dip-on-an-up-day paper book (no data)", "",
     "Paper only, no orders. Coin up 2%+ on the day; resting bid about 1% under the day's average price; sold back at the average (doc 523; independent check: made money, faded since 2024, unproven).",
     f"Counted from {START:%d %b %Y}. About 11 trades a month expected, in bursts on market-wide days. Judged at 50 signals. Revolut X's own fills are still to be logged beside these.", "",
     f"**Book (bid 2.5 bar-ranges under):** {summ(B)}", f"**Deeper bid (3.0):** {summ(D2)}", "", "| Coin | Filled (UTC) | Day was up | Coins dipping together | Result | Exit | Held |", "|---|---|---|---|---|---|---|"]
for r in (B.sort_values("t").itertuples() if len(B) else []): o.append(f"| {r.coin} | {r.t:%d %b %H:%M} | {r.dayup:+.1f}% | {int(r.cluster)} | {r.r:+.2f}% | {r.why} | {int(r.bars) * 15} min |")
open("runs/vwap_dip_paper/latest.md", "w").write("\n".join(o) + "\n"); print("\n".join(o))
