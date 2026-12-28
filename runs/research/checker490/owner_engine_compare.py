"""Run AFTER own numbers: the owner's engine (src/liq_book.py + the doc-490 trade functions), with its filter on/off and lagged,
only to explain the differences against core.py/analyse.py."""
import sys, io, contextlib, re, numpy as np, pandas as pd
sys.path.insert(0, "src")
src = open("src/research/liq_books_review.py").read()
head = src.split('print("A ladder book, weights")')[0]
with contextlib.redirect_stdout(io.StringIO()):
    exec(head)
single_src = "def single" + src.split("def single")[1].split("def runC")[0]
exec(single_src)
import toxicity_test as TX
TOX0 = LB.TOXACC.copy()
print("engine bars", N, U[0], U[-1], "| share of bars flagged", TOX0.mean().round(3))
def stats(nm, R):
    hf = len(R) // 2; y = R.groupby(R.index.year).sum()
    print(f"{nm:40s} n{len(R):5d} mean {R.mean():+.3f} tot {R.sum():+7.1f} halves {R.iloc[:hf].mean():+.2f}/{R.iloc[hf:].mean():+.2f} fall {dd(R):+6.1f} | " + " ".join(f"{k%100}:{v:+.0f}" for k, v in y.items()))
def books(tag):
    global E
    E = LB.events(cpi=True)
    a = runA((.1, .2, .3, .4)).r; stats("LADDER " + tag, a)
    rows = [(U[int(j)], single(int(j), lvl)) for j, lvl, _, _ in E.values if BULL[int(j)]]
    s = pd.Series([x for _, x in rows], index=pd.DatetimeIndex([t for t, _ in rows])); stats("SINGLE gated " + tag, s)
    return E
Ef = books("filter as coded (j-1)")
LB.TOXACC = np.zeros(N, bool); En = books("NO filter")
for lag in (1, 3):   # events() reads TOXACC[j-1]; rolling by `lag` makes it j-1-lag
    LB.TOXACC = np.roll(TOX0, lag); books(f"filter at j-{1+lag}")
LB.TOXACC = np.roll(TOX0, -1); books("filter at j (cheat)")
print("taps no filter", len(En), "with", len(Ef))
