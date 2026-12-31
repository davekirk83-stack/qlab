import pandas as pd, sys
g = pd.read_csv("runs/gex/gex_daily.csv"); s = g[g.sym == "_SPX"].reset_index()
def gate(sub, thr, now):
    v = sub[sub.net_gex_bn.abs() >= thr]
    if len(v) and (pd.Timestamp(now) - pd.Timestamp(v.date.iloc[-1])).days <= 5: return bool(v.net_gex_bn.iloc[-1] < 0), v.date.iloc[-1], float(v.net_gex_bn.iloc[-1])
    return False, "stale->SqueezeMetrics(stale)=False", None
print("n SPX rows", len(s)); a = s.net_gex_bn.abs()
print("abs<0.01:", (a < 0.01).sum(), " 0.01-1:", ((a >= 0.01) & (a < 1)).sum(), " 1-5:", ((a >= 1) & (a < 5)).sum(), " >=5:", (a >= 5).sum())
print(sorted(a.round(3).tolist())[:20])
# every weekday 22 Nov - 31 Dec; open job (14:35 UTC) sees rows dated before the day plus the FIRST row of the day; late jobs see all rows of the day
days = pd.bdate_range("2026-11-23", "2026-12-31")
print("date        job    OLD(thr .01)                 NEW(thr 1.0)                 changed")
for d in days:
    ds = str(d.date()); prev = s[s.date < ds]; today = s[s.date == ds]
    for job, sub in (("open", pd.concat([prev, today.iloc[:1]])), ("late", pd.concat([prev, today]))):
        now = d + pd.Timedelta(hours=14.6 if job == "open" else 19)
        o = gate(sub, 0.01, now); n = gate(sub, 1.0, now)
        print(ds, f"{job:5s}", f"{str(o[0]):5s} {o[1]} {o[2]}".ljust(34), f"{str(n[0]):5s} {n[1]} {n[2]}".ljust(34), "<== CHANGED" if o[0] != n[0] else "", "| rows today:", today.net_gex_bn.tolist(), "spot", today.spot.tolist())
# every prefix (row-order replay)
print("\nprefix replay (after each SPX row is appended, now = that row's date 23:00)")
for i in range(len(s)):
    sub = s.iloc[:i+1]; now = pd.Timestamp(s.date[i]) + pd.Timedelta(hours=23); o = gate(sub, 0.01, now); n = gate(sub, 1.0, now)
    if o[0] != n[0]: print(" changed at row", i, s.date[i], s.net_gex_bn[i], "old", o, "new", n)
# longest run of calendar days without a valid reading under each threshold
for thr in (0.01, 1.0, 3.0, 5.0):
    v = s[s.net_gex_bn.abs() >= thr]; dd = pd.to_datetime(v.date.drop_duplicates()); print("thr", thr, "valid rows", len(v), "valid dates", len(dd), "max gap between valid dates (days)", int(dd.diff().dt.days.max()))
