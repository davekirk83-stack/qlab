"""Doc 516 - PAPER ledger for the currency carry book on IG-dealable pairs (no orders anywhere; public BIS / FRED data only).
Independent check 516: "goes to paper, unproven". Expect +2 to +4% a year with falls of 10-13%, not the +5.4% / -6% of the judged years.
RULE (frozen 29 Dec 2026, src/research/carry_ig_build.py): each month-end rank 20 currencies by policy-rate gap to the dollar; long the top 2 (gap above 3
points), short the bottom 2, equal weight, 1 unit each side; held only when VIX at that month-end is below its 12-month average AND the always-held book's
running total is above its 10-month average. Costs as case A (1.3% / 0.8% a year financing on every leg, half IG spread on weight changed).
LOGGED BESIDE IT (checker's list): the always-held book; the switched book without Turkey. Counted from January 2027.
STILL TO ADD BY HAND each month: IG's actual overnight financing per leg (the number that decides it)."""
import os, sys, io, urllib.request, pandas as pd, numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "research")); ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); os.chdir(ROOT)
try:
    v = pd.read_csv(io.StringIO(urllib.request.urlopen("https://fred.stlouisfed.org/graph/fredgraph.csv?id=VIXCLS", timeout=30).read().decode()), index_col=0, parse_dates=True)
    if len(v) > 5000: v.to_csv("data_macro/VIXCLS.csv")
except Exception as e: print("VIX refresh failed, using the stored file:", str(e)[:80])
import carry_ig_build as B
F = B.json.load(open("runs/research/maps/carry_ig_frozen.json")); N, mg, tk = F["N"], F["mingap"], F["turkey"]
z, con = B.book(N, mg, tk); zs, on = B.switched(z); z2, _ = B.book(N, mg, False); z2s, _ = B.switched(z2)
last_fx = B.fx.dropna(how="all").index[-1]; full = B.ret.index[B.ret.index <= last_fx + pd.Timedelta(days=3)]          # months whose month-end has passed
L = pd.DataFrame(dict(book=zs, always_held=z, no_turkey=z2s, switch_on=on)).loc[lambda d: (d.index >= "2027-01-01") & d.index.isin(full)]
os.makedirs("runs/carry_paper", exist_ok=True); L.to_csv("runs/carry_paper/ledger.csv", float_format="%.5f")
t = B.ret.index[-1]; g = B.gap[B.cols].iloc[-1].dropna(); hi = [k for k in g.nlargest(N).index if g[k] > mg]; lo = list(g.nsmallest(N).index)
idx = z[z.index.isin(full)].fillna(0).cumsum(); vv = B.v.dropna(); calm_now = bool(vv.iloc[-1] < vv.rolling(12).mean().iloc[-1]); own_now = bool(idx.iloc[-1] > idx.rolling(10).mean().iloc[-1])
o = [f"# Currency carry paper book (data to {last_fx:%d %b %Y})", "", "Paper only, no orders. Long the two highest-yielding currencies IG deals, short the two lowest, held only in calm, rising conditions (doc 516; independent check: goes to paper, unproven).",
     "Counted from January 2027. Fair expectation: +2 to +4% a year, falls of 10-13%. One unit long and one unit short per unit of capital.", "",
     f"**Book on the latest rates:** long {', '.join(f'{B.ALL[k]} ({g[k] * 100:+.1f})' for k in hi) or 'nothing'}; short {', '.join(f'{B.ALL[k]} ({g[k] * 100:+.1f})' for k in lo)}.",
     f"**Switch on the latest data:** {'ON' if calm_now and own_now else 'OFF'} (VIX {'below' if calm_now else 'above'} its 12-month average; always-held book {'above' if own_now else 'below'} its 10-month average). The state at the true month-end is the one that counts.", "",
     f"**Since January 2027:** {len(L)} months; book {L.book.sum() * 100:+.1f}%, always-held {L.always_held.sum() * 100:+.1f}%, without Turkey {L.no_turkey.sum() * 100:+.1f}%." if len(L) else "**Since January 2027:** no completed month yet.", "",
     "| Month | Switch | Book | Always held | Without Turkey |", "|---|---|---|---|---|"] + [f"| {i:%b %Y} | {'on' if r.switch_on else 'off'} | {r.book * 100:+.1f}% | {r.always_held * 100:+.1f}% | {r.no_turkey * 100:+.1f}% |" for i, r in L.iterrows()]
open("runs/carry_paper/latest.md", "w").write("\n".join(o) + "\n"); print("\n".join(o))
