import subprocess, re
def sh(*a): return subprocess.run(a, capture_output=True, text=True).stdout
for d in ("runs/ig_daily_live", "runs/ig_daily"):
    print(d)
    for ln in reversed(sh("git", "log", "--format=%H %ci", "--", f"{d}/last_us_open.log").splitlines()):
        h, ts = ln.split(" ", 1); txt = sh("git", "show", f"{h}:{d}/last_us_open.log")
        keep = [l[9:150] for l in txt.splitlines() if re.search(r"REGIME|^\S+ US500: final|^\S+ NQ: final|SKIP|OPEN|BUY|RSI4", l) and "BBD" not in l]
        print(" ", ts[:16], " || ".join(keep)[:600])
