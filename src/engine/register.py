"""Doc 292: the trial register (DK 29 Nov 21:18 "Definitely we should keep the register"). Every idea and variant tested is
appended here with its result, including rejections, so nothing is forgotten or quietly retested and the number of tries is honest.
File: runs/register/trials.csv (append-only; never edit rows, add a new row that supersedes an old one)."""
import os, csv, datetime as dt
F = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "runs", "register", "trials.csv")
COLS = ["date", "idea", "variant", "market", "data", "period", "costs", "trades", "annual", "sharpe", "t_month", "verdict", "reason", "doc", "script"]
def log(**kw):
    os.makedirs(os.path.dirname(F), exist_ok=True); new = not os.path.exists(F)
    with open(F, "a", newline="") as f:
        w = csv.DictWriter(f, fieldnames=COLS)
        if new: w.writeheader()
        w.writerow({c: kw.get(c, dt.date.today().isoformat() if c == "date" else "") for c in COLS})
def tries(idea):
    if not os.path.exists(F): return 0
    import pandas as pd; R = pd.read_csv(F); return int((R.idea == idea).sum())
