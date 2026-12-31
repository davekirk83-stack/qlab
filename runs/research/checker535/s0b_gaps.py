from common import *
n = load_nq5(); n["m"] = n.index.hour * 60 + n.index.minute; n["sess"] = (n.index + pd.Timedelta(hours=8)).normalize().tz_localize(None)
rows = []
for day, g in n.groupby("sess"):
    if day.weekday() >= 5: continue
    m = g.m.values; ev = m >= 960
    asia = g[(ev & (m >= 1140)) | (~ev & (m < 180))]; lon = g[~ev & (m >= 180) & (m < 565)]; ny = g[~ev & (m >= 570) & (m < 960)]
    am = asia.m.values; lm = lon.m.values
    rows.append(dict(day=day, y=day.year, na=len(asia), nl=len(lon), nny=len(ny),
        asia_ok=len(asia) >= 80, lon_ok=len(lon) >= 60,
        asia_first=am[0] if len(am) else -1, lon_first=lm[0] if len(lm) else -1,
        asia_r12_ok=len(am) >= 12 and am[0] == 1140 and am[11] == 1195, lon_r3_ok=len(lm) >= 3 and lm[0] == 180 and lm[2] == 190, lon_r12_ok=len(lm) >= 12 and lm[0] == 180 and lm[11] == 235,
        asia_cut_ok=len(am) > 30 and am[30] == 1140 + 150, lon_cut_ok=len(lm) > 30 and lm[30] == 180 + 150))
R = pd.DataFrame(rows)
print(R.groupby("y").agg(days=("day", "count"), asia_used=("asia_ok", "sum"), lon_used=("lon_ok", "sum"), na_med=("na", "median"), nl_med=("nl", "median"), nny=("nny", "median")).to_string())
u = R[R.asia_ok]; print("Asia sessions used", len(u), "| first bar 19:00:", (u.asia_first == 1140).mean().round(3), "| first 12 bars = 19:00-19:55 exactly:", u.asia_r12_ok.mean().round(3), "| bar 30 = 21:30:", u.asia_cut_ok.mean().round(3))
print("  asia first-bar times:", u.asia_first.map(lambda x: f"{x//60:02d}:{x%60:02d}").value_counts().head(6).to_dict())
u = R[R.lon_ok]; print("London sessions used", len(u), "| first bar 03:00:", (u.lon_first == 180).mean().round(3), "| 3 bars exact:", u.lon_r3_ok.mean().round(3), "| 12 bars exact:", u.lon_r12_ok.mean().round(3), "| bar 30 = 05:30:", u.lon_cut_ok.mean().round(3))
print("  days dropped: asia", (~R.asia_ok).sum(), "london", (~R.lon_ok).sum(), "of", len(R))
print(R[~R.lon_ok].groupby("y").size().to_dict()); print(R[~R.lon_ok].head(12)[["day", "na", "nl", "nny"]].to_string())
# is the gap in the source file or by month?
n["ym"] = n.index.strftime("%Y-%m"); x = n[(n.m >= 180) & (n.m < 480)].groupby("ym").size(); d_ = n[(n.m >= 600) & (n.m < 900)].groupby("ym").size(); r = (x / d_); print("months where overnight(03-08) bar count < 70% of day(10-15) bar count:", r[r < .7].round(2).to_dict())
