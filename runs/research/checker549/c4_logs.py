import subprocess, re, collections
def sh(*a): return subprocess.run(a, capture_output=True, text=True).stdout
seen = collections.OrderedDict(); nver = 0
for d in ("runs/ig_daily_live", "runs/ig_daily"):
    for f in ("last_eu_open.log", "last_us_open.log", "last_eu_close.log", "last_us_close.log"):
        for ln in sh("git", "log", "--format=%H %ci", "--since=2026-11-21", "--", f"{d}/{f}").splitlines():
            h, ts = ln.split(" ", 1); txt = sh("git", "show", f"{h}:{d}/{f}"); nver += 1
            for l in txt.splitlines():
                if re.search(r"gamma|is more than|RSI4|TPS", l, re.I) and re.search(r"gamma|is more than", l, re.I):
                    seen.setdefault((d, f, ts[:16], l.strip()[:230]), 1)
print("log versions read", nver)
for k in sorted(seen, key=lambda k: k[2]): print(k[2], k[0].split("/")[-1], k[1], "|", k[3])
