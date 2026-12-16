"""Rebuild the complete live trade records from git history (doc 381, 16 Dec 2026).
A queued live session used to start from stale files and overwrite newer ones, so rows could vanish from runs/ig_live/*.csv and
book_eq.json's log. This walks every committed version of those files and writes the union to runs/ig_live_recon/ (a folder no
session writes to). Usage: python src/research/live_recon.py"""
import subprocess, json, csv, io, os
def sh(*a): return subprocess.run(a, capture_output=True, text=True).stdout
OUT = "runs/ig_live_recon"; os.makedirs(OUT, exist_ok=True)
FILES = ["coil_trades.csv", "score_trades.csv", "noise_trades.csv", "spike_trades.csv", "trades.csv", "wvb_trades.csv", "range_trades.csv"]
rep = []
for f in FILES + ["book_eq.json"]:
    path = f"runs/ig_live/{f}"; hs = sh("git", "log", "--format=%H", "--", path).split()
    if not hs: continue
    if f.endswith(".csv"):
        head, rows = None, {}
        for h in reversed(hs):
            txt = sh("git", "show", f"{h}:{path}")
            if not txt.strip(): continue
            L = txt.strip("\n").split("\n"); head = head or L[0]
            for r in L[1:]:
                if r and r != L[0]: rows.setdefault(r.split(",")[0] + "|" + r, r)
        allr = sorted(rows.values()); cur = set(open(path).read().strip("\n").split("\n")[1:]) if os.path.exists(path) else set()
        open(f"{OUT}/{f}", "w").write(head + "\n" + "\n".join(allr) + "\n")
        miss = [r for r in allr if r not in cur]; rep.append((f, len(allr), len(cur), miss))
    else:
        logs = {}
        for h in reversed(hs):
            try: s = json.loads(sh("git", "show", f"{h}:{path}"))
            except Exception: continue
            for r in s.get("log", []): logs.setdefault((r[0], r[1], r[2]), r)
        allr = [logs[k] for k in sorted(logs)]; cur = {(r[0], r[1], r[2]) for r in json.load(open(path)).get("log", [])}
        json.dump(allr, open(f"{OUT}/book_log.json", "w"), indent=0)
        miss = [list(k) for k in sorted(logs) if k not in cur]; rep.append((f, len(allr), len(cur), miss))
for f, n, c, miss in rep:
    print(f"{f}: {n} rows in history, {c} in the current file, {len(miss)} missing from the current file")
    for m in miss: print("   MISSING", str(m)[:170])
